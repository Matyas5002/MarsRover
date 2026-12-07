# MarsRover – Saját programozási nyelv és interpreter

## 1. A projekt célja
A projekt célja egy saját tervezésű mininyelv (**MarsRover**) és a hozzá tartozó, Python standard könyvtárára épülő (nulla külső függőséget használó) lexer, rekurzív leszálló parser, absztrakt szintaxisfa (AST), szemantikai ellenőrző és AST-alapú interpreter elkészítése.

## 2. A nyelv ötlete és felhasználási területe
A **MarsRover** nyelv segítségével egy virtuális marsjárót lehet irányítani előre elkészített marsi pályákon (`maps/`). A játékos `.rover` fájlokban írja meg a vezérlőprogramot, amellyel a robotot a kezdőponttól a célpontig kell eljuttatnia a sziklák (`#`) és kráterek (`O`) kikerülésével.

## 3. A nyelv kulcsszavai és tokenjei
- **Kulcsszavak:** `MOVE`, `TURN`, `LEFT`, `RIGHT`, `REPEAT`, `IF`, `ELSE`, `STATUS`, `BLOCKED_AHEAD`, `AT_GOAL`, `NOT`
- **Egyéb tokenek:** `NUMBER` (egész számok), `LBRACE` (`{`), `RBRACE` (`}`), `EOF`
- **Megjegyzések és szóközök:** a `//` kezdetű sorvégi megjegyzéseket és a whitespace karaktereket a lexer figyelmen kívül hagyja.

## 4. A nyelv grammatikája (12 szabály)
```text
1.  program     -> stmt_list EOF
2.  stmt_list   -> stmt stmt_list | ε
3.  stmt        -> move_stmt | turn_stmt | repeat_stmt | if_stmt | status_stmt
4.  move_stmt   -> MOVE NUMBER?
5.  turn_stmt   -> TURN direction
6.  direction   -> LEFT | RIGHT
7.  repeat_stmt -> REPEAT NUMBER block
8.  if_stmt     -> IF condition block else_branch?
9.  else_branch -> ELSE block
10. block       -> LBRACE stmt_list RBRACE
11. condition   -> NOT? sensor
12. sensor      -> BLOCKED_AHEAD | AT_GOAL
```

Kötelező szerkezetek teljesülése:
- **Szekvencia:** `stmt_list`
- **Választás:** `stmt`, `direction`, `sensor`
- **Ismétlés:** `stmt_list`, `REPEAT NUMBER block`
- **Opcionális elem:** `NUMBER?` (`MOVE`), `else_branch?` (`IF`), `NOT?` (`condition`)
- **Egymásba ágyazható szerkezetek:** `block` a `REPEAT` és `IF`/`ELSE` utasításokban

## 5. Az alkalmazott elemzési módszer
Kézzel írt, LL(1)-szerű **rekurzív leszálló elemző** (`parser.py`), amely a `lexer.py` által előállított tokenlistát dolgozza fel, és sor-/oszlopszámmal ellátott `LexicalError` vagy `RoverSyntaxError` kivételt dob hibás bemenet esetén.

#### 5.1. FIRST and FOLLOW Sets

Let `STMT_START = {MOVE, TURN, REPEAT, IF, STATUS}`.

| Non-terminal | FIRST | FOLLOW |
|---|---|---|
| `program` | `STMT_START ∪ {EOF}` | `∅` |
| `stmt_list` | `STMT_START ∪ {ε}` | `{EOF, }`}` |
| `stmt` | `STMT_START` | `STMT_START ∪ {EOF, }`}` |
| `move_stmt` | `{MOVE}` | `STMT_START ∪ {EOF, }`}` |
| `opt_num` | `{NUMBER, ε}` | `STMT_START ∪ {EOF, }`}` |
| `turn_stmt` | `{TURN}` | `STMT_START ∪ {EOF, }`}` |
| `direction` | `{LEFT, RIGHT}` | `STMT_START ∪ {EOF, }`}` |
| `repeat_stmt` | `{REPEAT}` | `STMT_START ∪ {EOF, }`}` |
| `if_stmt` | `{IF}` | `STMT_START ∪ {EOF, }`}` |
| `else_branch` | `{ELSE, ε}` | `STMT_START ∪ {EOF, }`}` |
| `block` | `{ { }` | `STMT_START ∪ {EOF, }, ELSE}` |
| `condition` | `{NOT, BLOCKED_AHEAD, AT_GOAL}` | `{ { }` |
| `opt_not` | `{NOT, ε}` | `{BLOCKED_AHEAD, AT_GOAL}` |
| `sensor` | `{BLOCKED_AHEAD, AT_GOAL}` | `{ { }` |

---

#### 5.2. LL(1) Táblázat `M[Non-terminal, Lookahead]`

| Non-terminal | `MOVE` | `TURN` | `REPEAT` | `IF` | `ELSE` | `STATUS` | `LEFT` | `RIGHT` | `NOT` | `BLOCKED_AHEAD` / `AT_GOAL` | `NUMBER` | `{` | `}` | `EOF` |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **`program`** | `stmt_list EOF` | `stmt_list EOF` | `stmt_list EOF` | `stmt_list EOF` | | `stmt_list EOF` | | | | | | | | `stmt_list EOF` |
| **`stmt_list`** | `stmt stmt_list` | `stmt stmt_list` | `stmt stmt_list` | `stmt stmt_list` | | `stmt stmt_list` | | | | | | | `ε` | `ε` |
| **`stmt`** | `move_stmt` | `turn_stmt` | `repeat_stmt` | `if_stmt` | | `status_stmt` | | | | | | | | |
| **`move_stmt`** | `MOVE opt_num` | | | | | | | | | | | | | |
| **`opt_num`** | `ε` | `ε` | `ε` | `ε` | | `ε` | | | | | `NUMBER` | | `ε` | `ε` |
| **`turn_stmt`** | | `TURN direction` | | | | | | | | | | | | |
| **`direction`** | | | | | | | `LEFT` | `RIGHT` | | | | | | |
| **`repeat_stmt`** | | | `REPEAT NUMBER block` | | | | | | | | | | | |
| **`if_stmt`** | | | | `IF condition block else_branch` | | | | | | | | | | |
| **`else_branch`** | `ε` | `ε` | `ε` | `ε` | `ELSE block` | `ε` | | | | | | | `ε` | `ε` |
| **`block`** | | | | | | | | | | | | `{ stmt_list }` | | |
| **`condition`** | | | | | | | | | `opt_not sensor` | `opt_not sensor` | | | | |
| **`opt_not`** | | | | | | | | | `NOT` | `ε` | | | | |
| **`sensor`** | | | | | | | | | | `BLOCKED_AHEAD` / `AT_GOAL` | | | | |

Minden cella maximum 1 elemet tartalmaz.

## 6. Az AST felépítése és szerepe
Az AST csomópontok (`ProgramNode`, `MoveNode`, `TurnNode`, `StatusNode`, `ConditionNode`, `RepeatNode`, `IfNode`) a program szerkezetét reprezentálják. A `--ast` kapcsolóval a fa kirajzolható. A `SemanticChecker` és az `Interpreter` közvetlenül az AST csomópontjait járja be.

## 7. Az interpreter és az animáció működése
Az `Interpreter` (`interpreter.py`) nyomon követi a marsjáró pozícióját (`x`, `y`), irányát (`NORTH`, `EAST`, `SOUTH`, `WEST`) és a végrehajtott lépések számát (maximum `1000` lépés a végtelen ciklusok ellen). Sziklába (`#`), kráterbe (`O`) ütközés vagy pályaelhagyás esetén `RoverRuntimeError` keletkezik, ami `FAIL` eredménnyel zárul.

A pályákon `_` jelöli az üres mezőket (megjelenítéskor szóközzé alakul). A keret és a sziklák Nerd Font ikonokkal jelennek meg, a robot iránya is ikonnal jelzett (`NORTH`/`EAST`/`SOUTH`/`WEST`). Interaktív terminálban az `animator.py` (`TerminalAnimator`) ANSI escape szekvenciákkal (alternate screen buffer, kurzor elrejtése, differenciális kirajzolás) jeleníti meg a marsjáró mozgását alapértelmezetten **4 FPS** sebességgel. `Ctrl+C` esetén is visszaállítja a terminál eredeti állapotát. Kitty terminálban a `KittyFontScaler` automatikusan növeli a betűméretet animáció közben, majd visszaállítja.

## 8. Teljes érvényes program és kimenete
Futtatás: `python3 main.py mars1 solutions/solution1.rover`
```
.rover file
    │
    ▼
[Lexer]  ──LexicalError──► stderr + exit 1
    │ List[Token]
    ▼
[Parser] ──SyntaxError───► stderr + exit 1
    │ ProgramNode (AST)
    ▼
[SemanticChecker] ──SemanticError──► stderr + exit 1
    │ validated AST
    ▼
[Interpreter] ◄── RoverMap (from map file)
    │  walks AST nodes,
    │  mutates rover state,
    │  fires on_step callbacks
    │                 │
    │                 ▼
    │          [TerminalAnimator]
    │          differential ANSI render
    ▼
SimulationResult(success, reason, steps)
    │
    ▼
SUCCESS / FAIL printed to stdout
```
A program hat fázison fut át:
```text
[1/6] Loading map...
[2/6] Lexical analysis...
[3/6] Parsing...
[4/6] AST generated successfully.
[5/6] Starting rover simulation...
...  (lépésenkénti ASCII animáció)
[6/6] Evaluating result...
SUCCESS: Rover reached the goal. (steps=25)
```

Mars2 pálya: `python3 main.py mars2 solutions/solution2.rover` → **SUCCESS (steps=29)**

## 9. Hibás program és hibaüzenete

**Lexikális hiba:**
```text
Bemenet: MOVE @
LexicalError at line 1, col 6: Unexpected character '@'
```

**Szintaktikai hiba:**
```text
Bemenet: TURN MOVE
SyntaxError at line 1, col 6: Expected 'LEFT' or 'RIGHT' after 'TURN', got 'MOVE'
```

**Szemantikai hiba:**
```text
Bemenet: REPEAT 0 { MOVE }
SemanticError at line 1, col 1: REPEAT count must be between 1 and 1000, got 0
```

**Futásidejű hiba:**
```text
Bemenet: TURN LEFT
         MOVE
RuntimeError at line 2, col 1: Rover left the map at (-1, 0)
```

## 10. Tesztesetek eredményei
A `tests/test_mars_rover.py` fájlban **29 automatizált teszteset** található (`unittest`):

| # | Leírás | Bemenet (összefoglaló) | Elvárt | Státusz |
|---|---|---|---|---|
| 01 | Egyszerű mozgás célba | `MOVE\nMOVE\nMOVE` | SUCCESS (3,0) | ✅ |
| 02 | MOVE opcionális számmal | `MOVE 3` | SUCCESS (3,0) | ✅ |
| 03 | TURN LEFT+RIGHT | `TURN RIGHT\nTURN RIGHT\nTURN LEFT` | dir=SOUTH | ✅ |
| 04 | REPEAT ciklus | `REPEAT 3 { MOVE }` | SUCCESS, 3 lépés | ✅ |
| 05 | IF BLOCKED_AHEAD + ELSE | blokk akadállyal | ELSE ág fut | ✅ |
| 06 | IF NOT AT_GOAL (nincs ELSE) | feltételes mozgás | SUCCESS | ✅ |
| 07 | Egymásba ágyazott REPEAT+IF | `REPEAT 3 { IF NOT BLOCKED_AHEAD { MOVE } }` | SUCCESS | ✅ |
| 08 | Üres blokk + kommentek | `REPEAT 2 { } // ...` | SUCCESS | ✅ |
| 09 | STATUS utasítás | `STATUS\nMOVE 3\nSTATUS` | SUCCESS, 5 lépés | ✅ |
| 10 | Szikla/kráter ütközés | `MOVE\nTURN RIGHT\nMOVE` | FAIL (rock) | ✅ |
| 11 | Pályaelhagyás | `TURN LEFT\nMOVE` | FAIL (map) | ✅ |
| 12 | Lexikális: ismeretlen karakter | `MOVE @` | LexicalError col 6 | ✅ |
| 13 | Lexikális: ismeretlen kulcsszó | `JUMP 2` | LexicalError | ✅ |
| 14 | Lexikális: szám+betű keveredés | `MOVE 3abc` | LexicalError | ✅ |
| 15 | Szintaktikai: hiányzó irány TURN után | `TURN` | SyntaxError | ✅ |
| 16 | Szintaktikai: rossz irány | `TURN MOVE` | SyntaxError | ✅ |
| 17 | Szintaktikai: REPEAT COUNT nélkül | `REPEAT { MOVE }` | SyntaxError | ✅ |
| 18 | Szintaktikai: hiányzó `{` | `REPEAT 2 MOVE }` | SyntaxError | ✅ |
| 19 | Szintaktikai: hiányzó `}` | `REPEAT 2 { MOVE` | SyntaxError | ✅ |
| 20 | Szintaktikai: IF feltétel nélkül | `IF { MOVE }` | SyntaxError | ✅ |
| 21 | Szintaktikai: ELSE IF nélkül | `ELSE { MOVE }` | SyntaxError | ✅ |
| 22 | Szemantikai: REPEAT 0 | `REPEAT 0 { MOVE }` | SemanticError | ✅ |
| 23 | Szemantikai: MOVE 0 | `MOVE 0` | SemanticError | ✅ |
| 24 | Render: keret és irányfüggő robot | `render(0,0,"EAST")` | helyes keret+ikon | ✅ |
| 25 | Animátor: ANSI diff-render | frame váltás | csak módosult cellák | ✅ |
| 26 | Animátor: Ctrl+C visszaállítás | `KeyboardInterrupt` | terminal helyreáll | ✅ |
| 27 | Kitty scaler: méret mentés+visszaáll. | mock `kitten @ ls` | 14.5→22→14.5 | ✅ |
| 28 | Kitty scaler: nem elérhető | kitten=None | graceful skip | ✅ |
| 29 | Kitty scaler: ls nem adja a font_size-t | hiányos ls JSON | fallback: `0` | ✅ |

Futtatás: `python3 -m unittest discover -s tests -v` → **29/29 sikeres**

## 11. A futtatás pontos módja
- Program futtatása (4 FPS animációval): `python3 main.py mars1 solutions/solution1.rover`
- AST megjelenítésével: `python3 main.py mars1 solutions/solution1.rover --ast`
- Második pálya: `python3 main.py mars2 solutions/solution2.rover`
- Egyedi FPS: `python3 main.py mars1 solutions/solution1.rover --fps 2`
- Kitty betűméret kikapcsolása: `python3 main.py mars1 solutions/solution1.rover --no-font-scale`
- Gondolkodási szünetek nélkül: `python3 main.py mars1 solutions/solution1.rover --fast`
- Csak szöveges megjelenítés: `python3 main.py mars1 solutions/solution1.rover --no-anim`
- Tesztek futtatása: `python3 -m unittest discover -s tests -v`

## 12. Implementációs döntések és kihívások
- **Nulla külső függőség:** kizárólag Python standard könyvtár (`dataclasses`, `argparse`, `unittest`, `subprocess`, `shutil`, `json`).
- **Biztonság és korlátok:** `MAX_REPEAT = 1000`, `MAX_MOVE_STEPS = 100`, `MAX_NESTING = 20`, `MAX_EXECUTION_STEPS = 1000`.
- **Differenciális renderelés:** csak a megváltozott cellák frissülnek ANSI cursor-positioning szekvenciákkal a teljes képernyő törlése helyett.
- **Kitty font scaling:** `kitten @ ls` JSON-ból olvassa ki az eredeti betűméretet; ha nem érhető el, graceful skip; kivétel és Ctrl+C esetén is visszaállít.