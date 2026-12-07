from dataclasses import dataclass
from typing import List


class RoverError(Exception):
    kind = "RoverError"

    def __init__(self, line: int, col: int, message: str):
        self.line = line
        self.col = col
        self.message = message
        super().__init__(f"{self.kind} at line {line}, col {col}: {message}")


class LexicalError(RoverError):
    kind = "LexicalError"


KEYWORDS = {
    "MOVE",
    "TURN",
    "LEFT",
    "RIGHT",
    "REPEAT",
    "IF",
    "ELSE",
    "STATUS",
    "BLOCKED_AHEAD",
    "AT_GOAL",
    "NOT",
}


@dataclass(frozen=True)
class Token:
    type: str
    value: str
    line: int
    col: int


class Lexer:
    def __init__(self, source: str):
        self.source = source
        self.pos = 0
        self.line = 1
        self.col = 1

    def _peek(self) -> str:
        if self.pos >= len(self.source):
            return ""
        return self.source[self.pos]

    def _advance(self) -> str:
        ch = self.source[self.pos]
        self.pos += 1
        if ch == "\n":
            self.line += 1
            self.col = 1
        else:
            self.col += 1
        return ch

    def tokenize(self) -> List[Token]:
        tokens: List[Token] = []
        length = len(self.source)

        while self.pos < length:
            ch = self._peek()

            if ch in " \t\r\n":
                self._advance()
                continue

            if ch == "/" and self.pos + 1 < length and self.source[self.pos + 1] == "/":
                while self.pos < length and self._peek() != "\n":
                    self._advance()
                continue

            if ch == "{":
                tokens.append(Token("LBRACE", "{", self.line, self.col))
                self._advance()
                continue

            if ch == "}":
                tokens.append(Token("RBRACE", "}", self.line, self.col))
                self._advance()
                continue

            if "0" <= ch <= "9":
                start_line, start_col = self.line, self.col
                num_str = ""
                while self.pos < length and "0" <= self._peek() <= "9":
                    num_str += self._advance()
                if self.pos < length and (("a" <= self._peek() <= "z") or ("A" <= self._peek() <= "Z") or self._peek() == "_"):
                    raise LexicalError(start_line, start_col, f"Invalid number literal starting with '{num_str}'")
                tokens.append(Token("NUMBER", num_str, start_line, start_col))
                continue

            if ("a" <= ch <= "z") or ("A" <= ch <= "Z") or ch == "_":
                start_line, start_col = self.line, self.col
                ident = ""
                while self.pos < length and (("a" <= self._peek() <= "z") or ("A" <= self._peek() <= "Z") or ("0" <= self._peek() <= "9") or self._peek() == "_"):
                    ident += self._advance()
                if ident in KEYWORDS:
                    tokens.append(Token(ident, ident, start_line, start_col))
                else:
                    raise LexicalError(start_line, start_col, f"Unknown identifier or keyword '{ident}'")
                continue

            raise LexicalError(self.line, self.col, f"Unexpected character '{ch}'")

        tokens.append(Token("EOF", "", self.line, self.col))
        return tokens
