from dataclasses import dataclass
from typing import List, Optional, Union
from lexer import RoverError, Token


class RoverSyntaxError(RoverError):
    kind = "SyntaxError"


MAX_NESTING = 20


@dataclass
class MoveNode:
    steps: int
    line: int
    col: int


@dataclass
class TurnNode:
    direction: str  # "LEFT" or "RIGHT"
    line: int
    col: int


@dataclass
class StatusNode:
    line: int
    col: int


@dataclass
class ConditionNode:
    sensor: str  # "BLOCKED_AHEAD" or "AT_GOAL"
    negated: bool
    line: int
    col: int


@dataclass
class RepeatNode:
    count: int
    body: List["StatementNode"]
    line: int
    col: int


@dataclass
class IfNode:
    condition: ConditionNode
    then_body: List["StatementNode"]
    else_body: Optional[List["StatementNode"]]
    line: int
    col: int


StatementNode = Union[MoveNode, TurnNode, StatusNode, RepeatNode, IfNode]


@dataclass
class ProgramNode:
    statements: List[StatementNode]


class Parser:
    def __init__(self, tokens: List[Token]):
        self.tokens = tokens
        self.pos = 0
        self.depth = 0

    def _current(self) -> Token:
        return self.tokens[self.pos]

    def _consume(self, expected_type: str) -> Token:
        tok = self._current()
        if tok.type != expected_type:
            raise RoverSyntaxError(
                tok.line,
                tok.col,
                f"Expected '{expected_type}', got '{tok.type}'",
            )
        self.pos += 1
        return tok

    def parse(self) -> ProgramNode:
        statements = self._parse_stmt_list(stop_types={"EOF"})
        self._consume("EOF")
        return ProgramNode(statements=statements)

    def _parse_stmt_list(self, stop_types: set) -> List[StatementNode]:
        stmts: List[StatementNode] = []
        while self._current().type not in stop_types:
            stmts.append(self._parse_stmt())
        return stmts

    def _parse_stmt(self) -> StatementNode:
        tok = self._current()
        if tok.type == "MOVE":
            return self._parse_move()
        if tok.type == "TURN":
            return self._parse_turn()
        if tok.type == "REPEAT":
            return self._parse_repeat()
        if tok.type == "IF":
            return self._parse_if()
        if tok.type == "STATUS":
            self._consume("STATUS")
            return StatusNode(line=tok.line, col=tok.col)
        raise RoverSyntaxError(tok.line, tok.col, f"Unexpected token '{tok.type}' in statement")

    def _parse_move(self) -> MoveNode:
        tok = self._consume("MOVE")
        steps = 1
        if self._current().type == "NUMBER":
            num_tok = self._consume("NUMBER")
            steps = int(num_tok.value)
        return MoveNode(steps=steps, line=tok.line, col=tok.col)

    def _parse_turn(self) -> TurnNode:
        tok = self._consume("TURN")
        dir_tok = self._current()
        if dir_tok.type not in ("LEFT", "RIGHT"):
            raise RoverSyntaxError(
                dir_tok.line,
                dir_tok.col,
                f"Expected 'LEFT' or 'RIGHT' after 'TURN', got '{dir_tok.type}'",
            )
        self.pos += 1
        return TurnNode(direction=dir_tok.type, line=tok.line, col=tok.col)

    def _parse_repeat(self) -> RepeatNode:
        tok = self._consume("REPEAT")
        num_tok = self._consume("NUMBER")
        body = self._parse_block()
        return RepeatNode(count=int(num_tok.value), body=body, line=tok.line, col=tok.col)

    def _parse_if(self) -> IfNode:
        tok = self._consume("IF")
        condition = self._parse_condition()
        then_body = self._parse_block()
        else_body = None
        if self._current().type == "ELSE":
            self._consume("ELSE")
            else_body = self._parse_block()
        return IfNode(condition=condition, then_body=then_body, else_body=else_body, line=tok.line, col=tok.col)

    def _parse_block(self) -> List[StatementNode]:
        brace = self._current()
        if self.depth >= MAX_NESTING:
            raise RoverSyntaxError(
                brace.line,
                brace.col,
                f"Maximum block nesting depth ({MAX_NESTING}) exceeded",
            )
        self.depth += 1
        self._consume("LBRACE")
        stmts = self._parse_stmt_list(stop_types={"RBRACE", "EOF"})
        self._consume("RBRACE")
        self.depth -= 1
        return stmts

    def _parse_condition(self) -> ConditionNode:
        tok = self._current()
        negated = False
        if tok.type == "NOT":
            negated = True
            self._consume("NOT")
        sensor_tok = self._current()
        if sensor_tok.type not in ("BLOCKED_AHEAD", "AT_GOAL"):
            raise RoverSyntaxError(
                sensor_tok.line,
                sensor_tok.col,
                f"Expected condition sensor ('BLOCKED_AHEAD' or 'AT_GOAL'), got '{sensor_tok.type}'",
            )
        self.pos += 1
        return ConditionNode(sensor=sensor_tok.type, negated=negated, line=tok.line, col=tok.col)


def format_ast(node: Union[ProgramNode, StatementNode], indent: int = 0) -> str:
    pad = "  " * indent
    if isinstance(node, ProgramNode):
        lines = [f"{pad}Program"]
        for stmt in node.statements:
            lines.append(format_ast(stmt, indent + 1))
        return "\n".join(lines)
    if isinstance(node, MoveNode):
        return f"{pad}Move(steps={node.steps})"
    if isinstance(node, TurnNode):
        return f"{pad}Turn(direction={node.direction})"
    if isinstance(node, StatusNode):
        return f"{pad}Status"
    if isinstance(node, RepeatNode):
        lines = [f"{pad}Repeat(count={node.count})"]
        for stmt in node.body:
            lines.append(format_ast(stmt, indent + 1))
        return "\n".join(lines)
    if isinstance(node, IfNode):
        neg = "NOT " if node.condition.negated else ""
        lines = [f"{pad}If({neg}{node.condition.sensor})"]
        lines.append(f"{pad}  Then:")
        for stmt in node.then_body:
            lines.append(format_ast(stmt, indent + 2))
        if node.else_body is not None:
            lines.append(f"{pad}  Else:")
            for stmt in node.else_body:
                lines.append(format_ast(stmt, indent + 2))
        return "\n".join(lines)
    return f"{pad}{node}"
