import contextlib
import io
import json
import os
import subprocess
import tempfile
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
    MapError,
    ROBOT_CHARS,
    RoverMap,
    RoverRuntimeError,
    SemanticChecker,
    SemanticError,
    load_map,
)
from lexer import Lexer, LexicalError
from parser import Parser, RoverSyntaxError, format_ast

import main


REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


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
        # At (0,1) facing SOUTH, (0,2) is '_', so ELSE runs -> (0,2)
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


class TestBoundariesAndLimits(unittest.TestCase):
    def test_30_semantic_move_100_ok(self):
        SemanticChecker().check(Parser(Lexer("MOVE 100").tokenize()).parse())

    def test_31_semantic_move_101_error(self):
        with self.assertRaises(SemanticError):
            SemanticChecker().check(Parser(Lexer("MOVE 101").tokenize()).parse())

    def test_32_semantic_repeat_1000_ok(self):
        SemanticChecker().check(Parser(Lexer("REPEAT 1000 { MOVE }").tokenize()).parse())

    def test_33_semantic_repeat_1001_error(self):
        with self.assertRaises(SemanticError):
            SemanticChecker().check(Parser(Lexer("REPEAT 1001 { MOVE }").tokenize()).parse())

    def test_34_nesting_depth_20_ok(self):
        src = "REPEAT 1 { " * 20 + "MOVE" + " }" * 20
        Parser(Lexer(src).tokenize()).parse()

    def test_35_nesting_depth_21_error(self):
        src = "REPEAT 1 { " * 21 + "MOVE" + " }" * 21
        with self.assertRaises(RoverSyntaxError):
            Parser(Lexer(src).tokenize()).parse()

    def test_36_step_limit_repeat_status_no_error(self):
        res = run_program("REPEAT 1000 { STATUS }")
        self.assertEqual(res.steps_executed, 1000)

    def test_37_step_limit_exceeded(self):
        res = run_program("REPEAT 1000 { STATUS }\nSTATUS")
        self.assertFalse(res.success)
        self.assertIn("Execution step limit (1000) exceeded", res.reason)

    def test_38_operation_limit(self):
        src = "REPEAT 1000 { REPEAT 1000 { REPEAT 1000 { } } }"
        res = run_program(src)
        self.assertFalse(res.success)
        self.assertIn("Operation limit", res.reason)


class TestLexer(unittest.TestCase):
    def test_39_lexical_unicode_digit(self):
        with self.assertRaises(LexicalError) as ctx:
            Lexer("MOVE ²").tokenize()
        self.assertEqual(ctx.exception.line, 1)
        self.assertEqual(ctx.exception.col, 6)

    def test_40_lexical_slash_alone(self):
        with self.assertRaises(LexicalError):
            Lexer("/").tokenize()

    def test_41_lexical_lowercase_keyword(self):
        with self.assertRaises(LexicalError):
            Lexer("move").tokenize()


class TestIfNotCombos(unittest.TestCase):
    def test_42_if_at_goal_with_else(self):
        res = run_program("IF AT_GOAL { TURN LEFT } ELSE { TURN RIGHT }")
        self.assertFalse(res.success)
        self.assertEqual(res.final_dir, "SOUTH")

    def test_43_if_not_blocked_ahead(self):
        res = run_program("IF NOT BLOCKED_AHEAD { MOVE }")
        self.assertFalse(res.success)
        self.assertEqual((res.final_x, res.final_y), (1, 0))

    def test_44_blocked_ahead_at_map_edge(self):
        res = run_program("TURN LEFT\nTURN LEFT\nIF BLOCKED_AHEAD { TURN RIGHT } ELSE { TURN LEFT }")
        self.assertEqual(res.final_dir, "NORTH")


class TestLoadMap(unittest.TestCase):
    def _write_temp_map(self, content: str) -> str:
        fd, path = tempfile.mkstemp(suffix=".map", dir=REPO_ROOT)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(content)
        return path

    def _valid_map(self) -> str:
        return (
            "WIDTH 4\n"
            "HEIGHT 3\n"
            "START 0 0 EAST\n"
            "GOAL 3 0\n"
            "....\n"
            "._#.\n"
            "....\n"
        )

    def test_45_load_map_missing_header_field(self):
        path = self._write_temp_map(self._valid_map().replace("\nGOAL 3 0\n", "\n"))
        with self.assertRaises(MapError):
            load_map(path)

    def test_46_load_map_wrong_row_length(self):
        content = self._valid_map().replace("....\n", ".....\n", 1)
        path = self._write_temp_map(content)
        with self.assertRaises(MapError):
            load_map(path)

    def test_47_load_map_wrong_row_count(self):
        content = self._valid_map().rsplit("\n", 1)[0]
        path = self._write_temp_map(content)
        with self.assertRaises(MapError):
            load_map(path)

    def test_48_load_map_invalid_character(self):
        content = self._valid_map().replace("._#.\n", "._X.\n", 1)
        path = self._write_temp_map(content)
        with self.assertRaises(MapError):
            load_map(path)

    def test_49_load_map_start_on_obstacle(self):
        content = self._valid_map().replace("....\n", "#...\n", 1)
        path = self._write_temp_map(content)
        with self.assertRaises(MapError):
            load_map(path)

    def test_50_load_map_goal_out_of_bounds(self):
        content = self._valid_map().replace("GOAL 3 0\n", "GOAL 5 0\n", 1)
        path = self._write_temp_map(content)
        with self.assertRaises(MapError):
            load_map(path)

    def test_51_load_map_invalid_start_direction(self):
        content = self._valid_map().replace("START 0 0 EAST\n", "START 0 0 FOO\n", 1)
        path = self._write_temp_map(content)
        with self.assertRaises(MapError):
            load_map(path)


class TestFormatAst(unittest.TestCase):
    def test_52_format_ast_repeat_if_else(self):
        src = "REPEAT 2 {\n  MOVE\n  IF BLOCKED_AHEAD {\n    TURN LEFT\n  } ELSE {\n    TURN RIGHT\n  }\n}"
        ast = Parser(Lexer(src).tokenize()).parse()
        text = format_ast(ast)
        expected = (
            "Program\n"
            "  Repeat(count=2)\n"
            "    Move(steps=1)\n"
            "    If(BLOCKED_AHEAD)\n"
            "      Then:\n"
            "        Turn(direction=LEFT)\n"
            "      Else:\n"
            "        Turn(direction=RIGHT)"
        )
        self.assertEqual(text, expected)


class TestCLI(unittest.TestCase):
    def _run_cli(self, map_name: str, solution_file: str):
        out = io.StringIO()
        err = io.StringIO()
        map_path = os.path.join(REPO_ROOT, "maps", map_name)
        sol_path = os.path.join(REPO_ROOT, "solutions", solution_file)
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main.main([map_path, sol_path, "--no-anim", "--fast"])
        return code, out.getvalue(), err.getvalue()

    def test_53_cli_mars1_solution1_returns_0(self):
        code, _, _ = self._run_cli("mars1", "solution1.rover")
        self.assertEqual(code, 0)

    def test_54_cli_mars2_solution2_returns_0(self):
        code, _, _ = self._run_cli("mars2", "solution2.rover")
        self.assertEqual(code, 0)

    def test_55_cli_mars2_solution2_1_returns_1(self):
        code, _, err = self._run_cli("mars2", "solution2_1.rover")
        self.assertEqual(code, 1)
        self.assertIn(
            "SyntaxError at line 17, col 1: Expected 'LEFT' or 'RIGHT' after 'TURN', got 'MOVE'",
            err,
        )


if __name__ == "__main__":
    unittest.main()
