import io
import json
import subprocess
import unittest

from animator import (
    ENTER_ALT_SCREEN,
    EXIT_ALT_SCREEN,
    HIDE_CURSOR,
    KittyFontScaler,
    SHOW_CURSOR,
    TerminalAnimator,
)
from interpreter import (
    BORDER_CHAR,
    GOAL_CHAR,
    Interpreter,
    ROBOT_CHARS,
    RoverMap,
    SemanticChecker,
    SemanticError,
)
from lexer import Lexer, LexicalError
from parser import Parser, RoverSyntaxError


def make_simple_map() -> RoverMap:
    return RoverMap(
        width=4,
        height=4,
        start_x=0,
        start_y=0,
        start_dir="EAST",
        goal_x=3,
        goal_y=0,
        grid=[
            ["_", "_", "_", "_"],
            ["_", "#", "_", "_"],
            ["_", "_", "O", "_"],
            ["_", "_", "_", "_"],
        ],
    )


def run_program(source: str, rover_map: RoverMap = None):
    if rover_map is None:
        rover_map = make_simple_map()
    tokens = Lexer(source).tokenize()
    ast = Parser(tokens).parse()
    SemanticChecker().check(ast)
    return Interpreter(rover_map).run(ast)


class TestMarsRoverValid(unittest.TestCase):
    def test_01_simple_move_to_goal(self):
        res = run_program("MOVE\nMOVE\nMOVE")
        self.assertTrue(res.success)
        self.assertEqual((res.final_x, res.final_y), (3, 0))

    def test_02_move_with_optional_count(self):
        res = run_program("MOVE 3")
        self.assertTrue(res.success)
        self.assertEqual((res.final_x, res.final_y), (3, 0))

    def test_03_turn_left_and_right(self):
        res = run_program("TURN RIGHT\nTURN RIGHT\nTURN LEFT")
        self.assertFalse(res.success)
        self.assertEqual(res.final_dir, "SOUTH")

    def test_04_repeat_loop(self):
        res = run_program("REPEAT 3 { MOVE }")
        self.assertTrue(res.success)
        self.assertEqual(res.steps_executed, 3)

    def test_05_if_blocked_ahead_true_with_else(self):
        src = """
        TURN RIGHT
        MOVE
        IF BLOCKED_AHEAD {
            TURN LEFT
            MOVE 3
        } ELSE {
            MOVE
        }
        """
        # At (0,1) facing SOUTH, (0,2) is '.', so ELSE runs -> (0,2)
        res = run_program(src)
        self.assertFalse(res.success)
        self.assertEqual((res.final_x, res.final_y), (0, 2))

    def test_06_if_not_at_goal_optional_no_else(self):
        src = """
        IF NOT AT_GOAL {
            MOVE 3
        }
        """
        res = run_program(src)
        self.assertTrue(res.success)

    def test_07_nested_repeat_and_if(self):
        src = """
        REPEAT 3 {
            IF NOT BLOCKED_AHEAD {
                MOVE
            }
        }
        """
        res = run_program(src)
        self.assertTrue(res.success)

    def test_08_empty_block_and_comments(self):
        src = """
        // Comment at start
        REPEAT 2 { } // empty block
        MOVE 3
        """
        res = run_program(src)
        self.assertTrue(res.success)

    def test_09_status_statement(self):
        res = run_program("STATUS\nMOVE 3\nSTATUS")
        self.assertTrue(res.success)
        self.assertEqual(res.steps_executed, 5)

    def test_10_collision_with_rock_and_crater(self):
        # Hit rock at (1,1)
        res_rock = run_program("MOVE\nTURN RIGHT\nMOVE")
        self.assertFalse(res_rock.success)
        self.assertIn("rock (#)", res_rock.reason)

        # Hit crater at (2,2)
        res_crater = run_program("MOVE 2\nTURN RIGHT\nMOVE 2")
        self.assertFalse(res_crater.success)
        self.assertIn("crater (O)", res_crater.reason)

    def test_11_boundary_exit_fails(self):
        res = run_program("TURN LEFT\nMOVE")
        self.assertFalse(res.success)
        self.assertIn("left the map", res.reason)


class TestMarsRoverInvalid(unittest.TestCase):
    def test_12_lexical_unknown_character(self):
        with self.assertRaises(LexicalError) as ctx:
            Lexer("MOVE @").tokenize()
        self.assertEqual(ctx.exception.line, 1)
        self.assertEqual(ctx.exception.col, 6)

    def test_13_lexical_unknown_keyword(self):
        with self.assertRaises(LexicalError) as ctx:
            Lexer("JUMP 2").tokenize()
        self.assertEqual(ctx.exception.line, 1)

    def test_14_lexical_invalid_number_identifier_mix(self):
        with self.assertRaises(LexicalError):
            Lexer("MOVE 3abc").tokenize()

    def test_15_syntax_missing_direction_after_turn(self):
        tokens = Lexer("TURN").tokenize()
        with self.assertRaises(RoverSyntaxError):
            Parser(tokens).parse()

    def test_16_syntax_invalid_direction_after_turn(self):
        tokens = Lexer("TURN MOVE").tokenize()
        with self.assertRaises(RoverSyntaxError):
            Parser(tokens).parse()

    def test_17_syntax_repeat_missing_count(self):
        tokens = Lexer("REPEAT { MOVE }").tokenize()
        with self.assertRaises(RoverSyntaxError):
            Parser(tokens).parse()

    def test_18_syntax_missing_lbrace(self):
        tokens = Lexer("REPEAT 2 MOVE }").tokenize()
        with self.assertRaises(RoverSyntaxError):
            Parser(tokens).parse()

    def test_19_syntax_missing_rbrace(self):
        tokens = Lexer("REPEAT 2 { MOVE").tokenize()
        with self.assertRaises(RoverSyntaxError):
            Parser(tokens).parse()

    def test_20_syntax_if_missing_condition(self):
        tokens = Lexer("IF { MOVE }").tokenize()
        with self.assertRaises(RoverSyntaxError):
            Parser(tokens).parse()

    def test_21_syntax_else_without_if(self):
        tokens = Lexer("ELSE { MOVE }").tokenize()
        with self.assertRaises(RoverSyntaxError):
            Parser(tokens).parse()

    def test_22_semantic_repeat_zero(self):
        tokens = Lexer("REPEAT 0 { MOVE }").tokenize()
        ast = Parser(tokens).parse()
        with self.assertRaises(SemanticError):
            SemanticChecker().check(ast)

    def test_23_semantic_move_zero(self):
        tokens = Lexer("MOVE 0").tokenize()
        ast = Parser(tokens).parse()
        with self.assertRaises(SemanticError):
            SemanticChecker().check(ast)


class TestMapRenderAndAnimator(unittest.TestCase):
    def test_24_map_render_has_border_and_directional_robot(self):
        m = make_simple_map()
        # Empty cells render as spaces, '#' as ROCK_CHAR
        rendered_east = m.render(0, 0, "EAST").splitlines()
        self.assertEqual(rendered_east[0], BORDER_CHAR * 6)
        self.assertEqual(rendered_east[-1], BORDER_CHAR * 6)
        # row 0: border + robot(EAST) + space + space + GOAL + border
        expected = BORDER_CHAR + ROBOT_CHARS["EAST"] + " " + " " + GOAL_CHAR + BORDER_CHAR
        self.assertEqual(rendered_east[1], expected)
        # NORTH direction
        rendered_north = m.render(0, 0, "NORTH").splitlines()
        expected_north = BORDER_CHAR + ROBOT_CHARS["NORTH"] + " " + " " + GOAL_CHAR + BORDER_CHAR
        self.assertEqual(rendered_north[1], expected_north)

    def test_25_animator_alt_screen_cursor_and_diff_render(self):
        buf = io.StringIO()
        sleeps = []
        m = make_simple_map()
        with TerminalAnimator(fps=2.0, stream=buf, sleep_fn=sleeps.append) as anim:
            anim.draw_initial(m.render(0, 0, "EAST"), "Init")
            anim.update(m.render(1, 0, "EAST"), "Step 1", wait=True)

        out = buf.getvalue()
        self.assertIn(ENTER_ALT_SCREEN, out)
        self.assertIn(HIDE_CURSOR, out)
        self.assertIn(SHOW_CURSOR, out)
        self.assertIn(EXIT_ALT_SCREEN, out)
        self.assertEqual(sleeps, [0.5])
        # Differential render: the EAST robot char must appear in the diff (rover moved to col 1)
        self.assertIn(ROBOT_CHARS["EAST"], out)
        # The cell at the rover's old position (now a space) must also appear
        self.assertIn(" ", out)

    def test_26_animator_restores_terminal_on_keyboard_interrupt(self):
        buf = io.StringIO()
        with self.assertRaises(KeyboardInterrupt):
            with TerminalAnimator(fps=2.0, stream=buf, sleep_fn=lambda _: None):
                raise KeyboardInterrupt()
        out = buf.getvalue()
        self.assertIn(SHOW_CURSOR, out)
        self.assertIn(EXIT_ALT_SCREEN, out)

    def test_27_kitty_font_scaler_preserves_and_restores_font_size(self):
        calls = []
        sizes = [(100, 40), (70, 28), (70, 28)]

        def fake_run(cmd, **kwargs):
            calls.append(cmd)
            if cmd == ["kitten", "@", "ls"]:
                payload = [{"font_size": 14.5, "tabs": [{"windows": [{"is_self": True}]}]}]
                return subprocess.CompletedProcess(cmd, 0, stdout=json.dumps(payload), stderr="")
            return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")

        def fake_size():
            return sizes.pop(0) if sizes else (70, 28)

        scaler = KittyFontScaler(
            target_font_size=22.0,
            run_fn=fake_run,
            which_fn=lambda _: "/usr/bin/kitten",
            get_size_fn=fake_size,
            sleep_fn=lambda _: None,
            env={"KITTY_WINDOW_ID": "1"},
        )
        with self.assertRaises(KeyboardInterrupt):
            with scaler:
                self.assertEqual(scaler.terminal_size, (70, 28))
                raise KeyboardInterrupt()

        self.assertEqual(
            calls,
            [
                ["kitten", "@", "ls"],
                ["kitten", "@", "set-font-size", "22"],
                ["kitten", "@", "set-font-size", "14.5"],
            ],
        )

    def test_28_kitty_font_scaler_graceful_when_unavailable(self):
        scaler = KittyFontScaler(
            target_font_size=22.0,
            which_fn=lambda _: None,
            get_size_fn=lambda: (80, 24),
            env={},
        )
        with scaler:
            self.assertIsNone(scaler.original_font_size)
            self.assertEqual(scaler.terminal_size, (80, 24))

    def test_29_kitty_font_scaler_falls_back_to_zero_when_ls_omits_font_size(self):
        calls = []

        def fake_run(cmd, **kwargs):
            calls.append(cmd)
            if cmd == ["kitten", "@", "ls"]:
                return subprocess.CompletedProcess(cmd, 0, stdout="[{" + '"id": 1}]', stderr="")
            return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")

        scaler = KittyFontScaler(
            target_font_size=20.0,
            run_fn=fake_run,
            which_fn=lambda _: "/usr/bin/kitten",
            get_size_fn=lambda: (80, 24),
            sleep_fn=lambda _: None,
            env={"KITTY_WINDOW_ID": "1"},
        )
        with scaler:
            pass

        self.assertEqual(
            calls,
            [
                ["kitten", "@", "ls"],
                ["kitten", "@", "set-font-size", "20"],
                ["kitten", "@", "set-font-size", "0"],
            ],
        )


if __name__ == "__main__":
    unittest.main()
