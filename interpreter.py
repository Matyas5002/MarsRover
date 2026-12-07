from dataclasses import dataclass
from typing import Callable, List, Optional, Tuple
from parser import (
    IfNode,
    MoveNode,
    ProgramNode,
    RepeatNode,
    StatementNode,
    StatusNode,
    TurnNode,
)

DIRECTIONS = ["NORTH", "EAST", "SOUTH", "WEST"]
DIR_DELTAS = {
    "NORTH": (0, -1),
    "EAST": (1, 0),
    "SOUTH": (0, 1),
    "WEST": (-1, 0),
}

ROBOT_CHARS = {
    "NORTH": "\U000f0737",
    "EAST": "\U000f0734",
    "SOUTH": "\U000f072e",
    "WEST": "\U000f0731",
}
ROCK_CHAR = "\u2588"
BORDER_CHAR = "\u2588"
GOAL_CHAR = "\U000f023f"

MAX_REPEAT = 1000
MAX_MOVE_STEPS = 100
MAX_NESTING = 20
MAX_EXECUTION_STEPS = 1000


class MapError(Exception):
    pass


class SemanticError(Exception):
    def __init__(self, line: int, col: int, message: str):
        self.line = line
        self.col = col
        self.message = message
        super().__init__(f"SemanticError at line {line}, col {col}: {message}")


class RoverRuntimeError(Exception):
    def __init__(self, line: int, col: int, message: str):
        self.line = line
        self.col = col
        self.message = message
        super().__init__(f"RuntimeError at line {line}, col {col}: {message}")


@dataclass
class RoverMap:
    width: int
    height: int
    start_x: int
    start_y: int
    start_dir: str
    goal_x: int
    goal_y: int
    grid: List[List[str]]

    def in_bounds(self, x: int, y: int) -> bool:
        return 0 <= x < self.width and 0 <= y < self.height

    def is_obstacle(self, x: int, y: int) -> bool:
        return self.grid[y][x] in ("#", "O")

    def render(self, rover_x: int, rover_y: int, rover_dir: str = "EAST") -> str:
        border = BORDER_CHAR * (self.width + 2)
        lines = [border]
        robot_ch = ROBOT_CHARS.get(rover_dir, "R")
        for y in range(self.height):
            row_chars = [BORDER_CHAR]
            for x in range(self.width):
                if x == rover_x and y == rover_y:
                    row_chars.append(robot_ch)
                elif x == self.goal_x and y == self.goal_y:
                    row_chars.append(GOAL_CHAR)
                elif self.grid[y][x] == "#":
                    row_chars.append(ROCK_CHAR)
                elif self.grid[y][x] == "_":
                    row_chars.append(" ")
                else:
                    row_chars.append(self.grid[y][x])
            row_chars.append(BORDER_CHAR)
            lines.append("".join(row_chars))
        lines.append(border)
        return "\n".join(lines)


def load_map(path: str) -> RoverMap:
    try:
        with open(path, "r", encoding="utf-8") as f:
            raw_lines = [line.strip() for line in f.readlines() if line.strip()]
    except OSError as exc:
        raise MapError(f"Could not read map file '{path}': {exc}") from exc

    if len(raw_lines) < 5:
        raise MapError("Map file is too short; missing header or grid.")

    width = height = None
    start_x = start_y = None
    start_dir = None
    goal_x = goal_y = None
    grid_start_idx = 0

    for idx, line in enumerate(raw_lines):
        parts = line.split()
        if parts[0] == "WIDTH" and len(parts) == 2:
            width = _parse_int(parts[1], "WIDTH")
        elif parts[0] == "HEIGHT" and len(parts) == 2:
            height = _parse_int(parts[1], "HEIGHT")
        elif parts[0] == "START" and len(parts) == 4:
            start_x = _parse_int(parts[1], "START x")
            start_y = _parse_int(parts[2], "START y")
            start_dir = parts[3].upper()
            if start_dir not in DIRECTIONS:
                raise MapError(f"Invalid START direction '{parts[3]}'")
        elif parts[0] == "GOAL" and len(parts) == 3:
            goal_x = _parse_int(parts[1], "GOAL x")
            goal_y = _parse_int(parts[2], "GOAL y")
        else:
            grid_start_idx = idx
            break
    else:
        grid_start_idx = len(raw_lines)

    if None in (width, height, start_x, start_y, start_dir, goal_x, goal_y):
        raise MapError("Map header must define WIDTH, HEIGHT, START, and GOAL.")

    if width <= 0 or height <= 0:
        raise MapError("Map WIDTH and HEIGHT must be positive.")

    grid_lines = raw_lines[grid_start_idx:]
    if len(grid_lines) != height:
        raise MapError(f"Expected {height} grid rows, found {len(grid_lines)}.")

    grid: List[List[str]] = []
    for y, row in enumerate(grid_lines):
        if len(row) != width:
            raise MapError(f"Grid row {y} has length {len(row)}, expected {width}.")
        for x, ch in enumerate(row):
            if ch not in ("_", "#", "O"):
                raise MapError(f"Invalid map character '{ch}' at ({x}, {y}).")
        grid.append(list(row))

    if not (0 <= start_x < width and 0 <= start_y < height):
        raise MapError("START position is out of bounds.")
    if not (0 <= goal_x < width and 0 <= goal_y < height):
        raise MapError("GOAL position is out of bounds.")
    if grid[start_y][start_x] in ("#", "O"):
        raise MapError("START position cannot be on an obstacle.")
    if grid[goal_y][goal_x] in ("#", "O"):
        raise MapError("GOAL position cannot be on an obstacle.")

    return RoverMap(
        width=width,
        height=height,
        start_x=start_x,
        start_y=start_y,
        start_dir=start_dir,
        goal_x=goal_x,
        goal_y=goal_y,
        grid=grid,
    )


def _parse_int(val: str, label: str) -> int:
    try:
        return int(val)
    except ValueError as exc:
        raise MapError(f"Invalid integer for {label}: '{val}'") from exc


class SemanticChecker:
    def check(self, program: ProgramNode) -> None:
        self._check_block(program.statements, depth=0)

    def _check_block(self, stmts: List[StatementNode], depth: int) -> None:
        if depth > MAX_NESTING:
            line = stmts[0].line if stmts else 1
            col = stmts[0].col if stmts else 1
            raise SemanticError(line, col, f"Maximum block nesting depth ({MAX_NESTING}) exceeded")

        for stmt in stmts:
            if isinstance(stmt, MoveNode):
                if stmt.steps < 1 or stmt.steps > MAX_MOVE_STEPS:
                    raise SemanticError(
                        stmt.line,
                        stmt.col,
                        f"MOVE steps must be between 1 and {MAX_MOVE_STEPS}, got {stmt.steps}",
                    )
            elif isinstance(stmt, RepeatNode):
                if stmt.count < 1 or stmt.count > MAX_REPEAT:
                    raise SemanticError(
                        stmt.line,
                        stmt.col,
                        f"REPEAT count must be between 1 and {MAX_REPEAT}, got {stmt.count}",
                    )
                self._check_block(stmt.body, depth + 1)
            elif isinstance(stmt, IfNode):
                self._check_block(stmt.then_body, depth + 1)
                if stmt.else_body is not None:
                    self._check_block(stmt.else_body, depth + 1)


@dataclass
class SimulationResult:
    success: bool
    reason: str
    steps_executed: int
    final_x: int
    final_y: int
    final_dir: str


class Interpreter:
    def __init__(
        self,
        rover_map: RoverMap,
        on_step: Optional[Callable[[str, int, int, str, str], None]] = None,
    ):
        self.map = rover_map
        self.x = rover_map.start_x
        self.y = rover_map.start_y
        self.direction = rover_map.start_dir
        self.steps_executed = 0
        self.on_step = on_step

    def run(self, program: ProgramNode) -> SimulationResult:
        try:
            self._exec_block(program.statements)
        except RoverRuntimeError as err:
            return SimulationResult(
                success=False,
                reason=str(err),
                steps_executed=self.steps_executed,
                final_x=self.x,
                final_y=self.y,
                final_dir=self.direction,
            )

        if self._at_goal():
            return SimulationResult(
                success=True,
                reason="Rover reached the goal.",
                steps_executed=self.steps_executed,
                final_x=self.x,
                final_y=self.y,
                final_dir=self.direction,
            )
        return SimulationResult(
            success=False,
            reason="Program finished before reaching the goal.",
            steps_executed=self.steps_executed,
            final_x=self.x,
            final_y=self.y,
            final_dir=self.direction,
        )

    def _tick(self, line: int, col: int) -> None:
        self.steps_executed += 1
        if self.steps_executed > MAX_EXECUTION_STEPS:
            raise RoverRuntimeError(
                line,
                col,
                f"Execution step limit ({MAX_EXECUTION_STEPS}) exceeded",
            )

    def _notify(self, action: str) -> None:
        if self.on_step is not None:
            self.on_step(
                action,
                self.x,
                self.y,
                self.direction,
                self.map.render(self.x, self.y, self.direction),
            )

    def _exec_block(self, stmts: List[StatementNode]) -> None:
        for stmt in stmts:
            if isinstance(stmt, MoveNode):
                for _ in range(stmt.steps):
                    self._tick(stmt.line, stmt.col)
                    dx, dy = DIR_DELTAS[self.direction]
                    nx, ny = self.x + dx, self.y + dy
                    if not self.map.in_bounds(nx, ny):
                        raise RoverRuntimeError(
                            stmt.line,
                            stmt.col,
                            f"Rover left the map at ({nx}, {ny})",
                        )
                    if self.map.is_obstacle(nx, ny):
                        obstacle = "rock (#)" if self.map.grid[ny][nx] == "#" else "crater (O)"
                        raise RoverRuntimeError(
                            stmt.line,
                            stmt.col,
                            f"Rover collided with {obstacle} at ({nx}, {ny})",
                        )
                    self.x, self.y = nx, ny
                    self._notify("MOVE")

            elif isinstance(stmt, TurnNode):
                self._tick(stmt.line, stmt.col)
                idx = DIRECTIONS.index(self.direction)
                if stmt.direction == "LEFT":
                    self.direction = DIRECTIONS[(idx - 1) % 4]
                else:
                    self.direction = DIRECTIONS[(idx + 1) % 4]
                self._notify(f"TURN {stmt.direction}")

            elif isinstance(stmt, StatusNode):
                self._tick(stmt.line, stmt.col)
                self._notify("STATUS")

            elif isinstance(stmt, RepeatNode):
                for _ in range(stmt.count):
                    self._exec_block(stmt.body)

            elif isinstance(stmt, IfNode):
                cond_val = self._eval_condition(stmt)
                if cond_val:
                    self._exec_block(stmt.then_body)
                elif stmt.else_body is not None:
                    self._exec_block(stmt.else_body)

    def _eval_condition(self, node: IfNode) -> bool:
        sensor = node.condition.sensor
        if sensor == "BLOCKED_AHEAD":
            res = self._blocked_ahead()
        elif sensor == "AT_GOAL":
            res = self._at_goal()
        else:
            raise RoverRuntimeError(node.line, node.col, f"Unknown sensor '{sensor}'")
        return (not res) if node.condition.negated else res

    def _blocked_ahead(self) -> bool:
        dx, dy = DIR_DELTAS[self.direction]
        nx, ny = self.x + dx, self.y + dy
        if not self.map.in_bounds(nx, ny):
            return True
        return self.map.is_obstacle(nx, ny)

    def _at_goal(self) -> bool:
        return self.x == self.map.goal_x and self.y == self.map.goal_y
