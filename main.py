import argparse
import os
import sys
import time

from animator import KittyFontScaler, TerminalAnimator
from interpreter import Interpreter, MapError, SemanticChecker, SemanticError, load_map
from lexer import Lexer, LexicalError
from parser import Parser, RoverSyntaxError, format_ast


def resolve_map_path(map_arg: str) -> str:
    if os.path.isfile(map_arg):
        return map_arg
    candidate = os.path.join("maps", map_arg)
    if os.path.isfile(candidate):
        return candidate
    return candidate


def _think(delay: float) -> None:
    if delay > 0:
        time.sleep(delay)


def main(argv=None) -> int:
    arg_parser = argparse.ArgumentParser(
        description="MarsRover - Saját mininyelv és interpreter"
    )
    arg_parser.add_argument("map_name", help="Pálya neve (pl. mars1) vagy elérési útja")
    arg_parser.add_argument("solution_file", help="A .rover programfájl elérési útja")
    arg_parser.add_argument(
        "--ast", action="store_true", help="Az előállított AST megjelenítése"
    )
    arg_parser.add_argument(
        "--fps", type=float, default=4.0, help="Animáció sebessége FPS-ben (alapértelmezett: 4.0)"
    )
    arg_parser.add_argument(
        "--fast", action="store_true", help="Gondolkodási szünetek kihagyása"
    )
    arg_parser.add_argument(
        "--no-anim", action="store_true", help="Egyszerű szöveges megjelenítés animáció nélkül"
    )
    arg_parser.add_argument(
        "--font-size", type=float, default=22.0, help="Kitty terminál betűméret animáció közben (alapértelmezett: 22)"
    )
    arg_parser.add_argument(
        "--no-font-scale", action="store_true", help="Kitty betűméret-módosítás kikapcsolása"
    )
    args = arg_parser.parse_args(argv)

    think_delay = 0.0 if args.fast else 0.45

    try:
        print("[1/6] Loading map...", flush=True)
        _think(think_delay)
        map_path = resolve_map_path(args.map_name)
        try:
            rover_map = load_map(map_path)
        except MapError as err:
            print(f"MapError: {err}", file=sys.stderr)
            return 1

        try:
            with open(args.solution_file, "r", encoding="utf-8") as f:
                source = f.read()
        except OSError as err:
            print(f"FileError: Could not read '{args.solution_file}': {err}", file=sys.stderr)
            return 1

        print("[2/6] Lexical analysis...", flush=True)
        _think(think_delay)
        try:
            tokens = Lexer(source).tokenize()
        except LexicalError as err:
            print(str(err), file=sys.stderr)
            return 1

        print("[3/6] Parsing...", flush=True)
        _think(think_delay)
        try:
            ast = Parser(tokens).parse()
            SemanticChecker().check(ast)
        except (RoverSyntaxError, SemanticError) as err:
            print(str(err), file=sys.stderr)
            return 1

        print("[4/6] AST generated successfully.", flush=True)
        _think(think_delay)
        if args.ast:
            print("\n--- AST ---")
            print(format_ast(ast))
            print("-----------\n")

        print("[5/6] Starting rover simulation...", flush=True)
        _think(think_delay)

        use_ansi = (not args.no_anim) and sys.stdout.isatty()
        step_num = 0
        initial_grid = rover_map.render(rover_map.start_x, rover_map.start_y, rover_map.start_dir)
        initial_status = (
            f"Init | Pos: ({rover_map.start_x}, {rover_map.start_y}) | "
            f"Dir: {rover_map.start_dir} | FPS: {args.fps:g}"
        )

        if use_ansi:
            target_font = None if args.no_font_scale else args.font_size
            with KittyFontScaler(target_font_size=target_font), TerminalAnimator(fps=args.fps) as anim:
                anim.draw_initial(initial_grid, initial_status)
                time.sleep(1.0 / args.fps)

                def on_step_ansi(action: str, x: int, y: int, direction: str, rendered: str) -> None:
                    nonlocal step_num
                    step_num += 1
                    status = f"Step {step_num}: {action} | Pos: ({x}, {y}) | Dir: {direction}"
                    anim.update(rendered, status, wait=True)

                result = Interpreter(rover_map, on_step=on_step_ansi).run(ast)
                final_status = (
                    f"{'SUCCESS' if result.success else 'FAIL'}: {result.reason} "
                    f"(steps={result.steps_executed})"
                )
                anim.update(
                    rover_map.render(result.final_x, result.final_y, result.final_dir),
                    final_status,
                    wait=True,
                )
        else:
            print(initial_status)
            print(initial_grid)
            print()

            def on_step_plain(action: str, x: int, y: int, direction: str, rendered: str) -> None:
                nonlocal step_num
                step_num += 1
                print(f"Step {step_num}: {action} -> pos=({x}, {y}), dir={direction}")
                print(rendered)
                print()

            result = Interpreter(rover_map, on_step=on_step_plain).run(ast)

        print("[6/6] Evaluating result...")
        if result.success:
            print(f"SUCCESS: {result.reason} (steps={result.steps_executed})")
            return 0
        print(
            f"FAIL: {result.reason} "
            f"(pos=({result.final_x}, {result.final_y}), dir={result.final_dir})"
        )
        return 1

    except KeyboardInterrupt:
        print("\nSimulation interrupted by user.", file=sys.stderr)
        return 130


if __name__ == "__main__":
    sys.exit(main())
