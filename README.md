# MarsRover – Saját programozási nyelv és interpreter

## 1. A projekt célja
A projekt célja egy saját tervezésű mininyelv (**MarsRover**) és a hozzá tartozó, Python standard könyvtárára épülő (nulla külső függőséget használó) lexer, rekurzív leszálló parser, absztrakt szintaxisfa (AST), szemantikai ellenőrző és AST-alapú interpreter elkészítése.

## 2. A nyelv ötlete és felhasználási területe
A **MarsRover** nyelv segítségével egy virtuális marsjárót lehet irányítani előre elkészített marsi pályákon (`maps/`). A játékos `.rover` fájlokban írja meg a vezérlőprogramot, amellyel a robotot a kezdőponttól a célpontig kell eljuttatnia a sziklák (`#`) és kráterek (`O`) kikerülésével.

## 3. A nyelv kulcsszavai és tokenjei
- **Kulcsszavak:** `MOVE`, `TURN`, `LEFT`, `RIGHT`, `REPEAT`, `IF`, `ELSE`, `STATUS`, `BLOCKED_AHEAD`, `AT_GOAL`, `NOT`
- **Egyéb tokenek:** `NUMBER` (egész számok), `LBRACE` (`{`), `RBRACE` (`}`), `EOF`
- **Megjegyzések és szóközök:** a `//` kezdetű sorvégi megjegyzéseket és a whitespace karaktereket a lexer figyelmen kívül hagyja.

A lexer karakterenként végighalad a forráson. A whitespace karakterek (szóköz, tabulátor, carriage return, újsor) és a `//` kezdetű sorvégi megjegyzéseket kimaradja. Számsorozatot `NUMBER`-ként, betűvel vagy `_`-vel kezdődő szót azonosítóként reconhezik. Egy azonosító, amely nem szerepel a kulcsszovalistában, lexikális hiba (`Unknown identifier or keyword`), egy szám közvetlenül betűvel vagy `_`-val követett szám is lexikális hiba (`Invalid number literal starting with ...`). A lexer nyomon tartja a sor- és oszlopszámot, amelyet minden hibaüzenetben használ (`LexicalError at line L, col C: ...`). További hibaeset: ismeretlen karakter (`Unexpected character`).

## 4. A nyelv grammatikája (15 szabály)
```text
1.  program     -> stmt_list EOF
2.  stmt_list   -> stmt stmt_list | ε
3.  stmt        -> move_stmt | turn_stmt | repeat_stmt | if_stmt | status_stmt
4.  move_stmt   -> MOVE opt_num
5.  opt_num     -> NUMBER | ε
6.  turn_stmt   -> TURN direction
7.  direction   -> LEFT | RIGHT
8.  repeat_stmt -> REPEAT NUMBER block
9.  if_stmt     -> IF condition block else_branch
10. else_branch -> ELSE block | ε
11. block       -> LBRACE stmt_list RBRACE
12. condition   -> opt_not sensor
13. opt_not     -> NOT | ε
14. status_stmt -> STATUS
15. sensor      -> BLOCKED_AHEAD | AT_GOAL
```

Kötelező szerkezetek teljesülése:
- **Szekvencia:** `stmt_list`
- **Választás:** `stmt`, `direction`, `sensor`
- **Ismétlés:** `stmt_list`, `REPEAT NUMBER block`
- **Opcionális elem:** `opt_num` (`MOVE`), `else_branch` (`IF`), `opt_not` (`condition`)
- **Egymásba ágyazható szerkezetek:** `block` a `REPEAT` és `IF`/`ELSE` utasításokban

## 5. Az alkalmazott elemzési módszer
Kézzel írt, LL(1)-szerű **rekurzív leszálló elemző** (`parser.py`), amely a `lexer.py` által előállított tokenlistát dolgozza fel, és sor-/oszlopszámmal ellátott `LexicalError` vagy `RoverSyntaxError` kivételt dob hibás bemenet esetén.

#### 5.1. FIRST és FOLLOW halmazok

`STMT_START = {MOVE, TURN, REPEAT, IF, STATUS}`.

| Nemterminális | FIRST | FOLLOW |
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
| `status_stmt` | `{STATUS}` | `STMT_START ∪ {EOF, }`}` |

---

#### 5.2. LL(1) táblázat `M[Nemterminális, Előreolvasott token]`

| Nemterminális | `MOVE` | `TURN` | `REPEAT` | `IF` | `ELSE` | `STATUS` | `LEFT` | `RIGHT` | `NOT` | `BLOCKED_AHEAD` / `AT_GOAL` | `NUMBER` | `{` | `}` | `EOF` |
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
| **`status_stmt`** | | | | | | `STATUS` | | | | | | | | |

Minden cella maximum 1 elemet tartalmaz.

## 6. Az AST felépítése és szerepe
Az AST csomópontok (`ProgramNode`, `MoveNode`, `TurnNode`, `StatusNode`, `ConditionNode`, `RepeatNode`, `IfNode`) a program szerkezetét reprezentálják. A `--ast` kapcsolóval a fa kirajzolható. A `SemanticChecker` bejárja az AST csomópontjait, és érvényelje a MOVE lépésszámot, a REPEAT iteration számát és a blokkmélyességet; az `Interpreter` pedig bejárja az AST csomópontjait, módosítja a járó állapotát, és meghívja az `on_step` visszahívást minden végrehajtott lépésen.

Példa AST a `mars1` megoldáshoz (`python3 main.py mars1 solutions/solution1.rover --ast --no-anim --fast`):

```
--- AST ---
Program
  Repeat(count=4)
    If(BLOCKED_AHEAD)
      Then:
        Turn(direction=RIGHT)
        Move(steps=2)
        Turn(direction=LEFT)
      Else:
        Move(steps=1)
  Move(steps=4)
  Turn(direction=RIGHT)
  Move(steps=2)
  Turn(direction=LEFT)
  Move(steps=4)
  Turn(direction=RIGHT)
  If(NOT AT_GOAL)
    Then:
      Move(steps=4)
  Status
-----------
```

## 7. Az interpreter és az animáció működése
Az `Interpreter` (`interpreter.py`) nyomon követi a marsjáró pozícióját (`x`, `y`), irányát (`NORTH`, `EAST`, `SOUTH`, `WEST`) és a végrehajtott lépések számát (`steps_executed`, legfeljebb `MAX_EXECUTION_STEPS = 1000` lépés). Ez a korlát a végrehajtott lépések számára vonatkozik; nem véd közvetlenül a végtelen ciklusok ellen, mert a `REPEAT` iterációszám `MAX_REPEAT = 1000`-al van korlátozott. Az új `MAX_TOTAL_OPERATIONS = 100000` műveletkorlát minden végrehajtott utasításra, `REPEAT` iterációra és `IF` kiértékelésre érvényes, így a nagy számú beágyazott üres ciklus is leállítható. Sziklába (`#`), kráterbe (`O`) ütközés vagy pályaelhagyás esetén `RoverRuntimeError` keletkezik, ami `FAIL` eredménnyel zárul.

A pályákon `_` jelöli az üres mezőket (megjelenítéskor szóközzé alakul). A keret és a sziklák Nerd Font ikonokkal jelennek meg, a robot iránya is ikonnal jelzett (`NORTH`/`EAST`/`SOUTH`/`WEST`). Interaktív terminálban az `animator.py` (`TerminalAnimator`) ANSI escape szekvenciákkal (alternatív képernyőpuffer, kurzor elrejtése, differenciális ANSI kirajzolás) jeleníti meg a marsjáró mozgását alapértelmezetten **4 FPS** sebességgel. `Ctrl+C` esetén is visszaállítja a terminál eredeti állapotát. Kitty terminálban a `KittyFontScaler` automatikusan növeli a betűméretet animáció közben, majd visszaállítja.

## 8. Teljes érvényes program és kimenete
Futtatás: `python3 main.py mars1 solutions/solution1.rover`
```
.rover file
    │
    ▼
[Lexer]  ──LexicalError──► hibaüzenet stderr-re, kilépési kód 1
    │ List[Token]
    ▼
[Parser] ──SyntaxError───► hibaüzenet stderr-re, kilépési kód 1
    │ ProgramNode (AST)
    ▼
[SemanticChecker] ──SemanticError──► hibaüzenet stderr-re, kilépési kód 1
    │ ellenőrzött AST
    ▼
[Interpreter] ◄── RoverMap (a pályafájlból)
    │  bejárja az AST csomópontjait,
    │  módosítja a járó állapotát,
    │  meghívja az on_step visszahívást
    │                 │
    │                 ▼
    │          [TerminalAnimator]
    │          differenciális ANSI kirajzolás
    ▼
SimulationResult(success, reason, steps)
    │
    ▼
SUCCESS / FAIL kiírása stdout-ra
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
RuntimeError at line 2, col 1: Rover left the map at (0, -1)
```

A `solutions/solution2_1.rover` fájl egy céltudatosan hibás program, melyet a hibakezelés bemutatására használnak. Futása `python3 main.py mars2 solutions/solution2_1.rover --no-anim --fast` parancsra:

```text
SyntaxError at line 17, col 1: Expected 'LEFT' or 'RIGHT' after 'TURN', got 'MOVE'
```

(kilépési kód: 1). A hiba a `TURN` utasítás utáni tokennél (`MOVE`) jelentkezik, mert ottunderte egy irány (`LEFT` vagy `RIGHT`) kell lennie.

## 10. Tesztesetek eredményei
A `tests/test_mars_rover.py` fájlban **55 automatizált teszteset** található (`unittest`). A 24-29. tesztesetek az animátort és a kirajzolást covered, a 나머get a nyelvet és az interpretert tesztelik.

| # | Leírás | Bemenet (összefoglaló) | Elvárt eredmény | Tényleges eredmény |
|---|---|---|---|---|
| 01 | Egyszerű mozgás célba | `MOVE\nMOVE\nMOVE` | SUCCESS (3,0) | OK |
| 02 | MOVE opcionális számmal | `MOVE 3` | SUCCESS (3,0) | OK |
| 03 | TURN LEFT+RIGHT | `TURN RIGHT\nTURN RIGHT\nTURN LEFT` | dir=SOUTH | OK |
| 04 | REPEAT ciklus | `REPEAT 3 { MOVE }` | SUCCESS, 3 lépés | OK |
| 05 | IF BLOCKED_AHEAD + ELSE | blokk akadállyal | ELSE ág fut | OK |
| 06 | IF NOT AT_GOAL (nincs ELSE) | feltételes mozgás | SUCCESS | OK |
| 07 | Egymásba ágyazott REPEAT+IF | `REPEAT 3 { IF NOT BLOCKED_AHEAD { MOVE } }` | SUCCESS | OK |
| 08 | Üres blokk + kommentek | `REPEAT 2 { } // ...` | SUCCESS | OK |
| 09 | STATUS utasítás | `STATUS\nMOVE 3\nSTATUS` | SUCCESS, 5 lépés | OK |
| 10 | Szikla/kráter ütközés | `MOVE\nTURN RIGHT\nMOVE` | FAIL (rock) | OK |
| 11 | Pályaelhagyás | `TURN LEFT\nMOVE` | FAIL (map) | OK |
| 12 | Lexikális: ismeretlen karakter | `MOVE @` | LexicalError col 6 | OK |
| 13 | Lexikális: ismeretlen kulcsszó | `JUMP 2` | LexicalError | OK |
| 14 | Lexikális: szám+betű keveredés | `MOVE 3abc` | LexicalError | OK |
| 15 | Szintaktikai: hiányzó irány TURN után | `TURN` | SyntaxError | OK |
| 16 | Szintaktikai: rossz irány | `TURN MOVE` | SyntaxError | OK |
| 17 | Szintaktikai: REPEAT COUNT nélkül | `REPEAT { MOVE }` | SyntaxError | OK |
| 18 | Szintaktikai: hiányzó `{` | `REPEAT 2 MOVE }` | SyntaxError | OK |
| 19 | Szintaktikai: hiányzó `}` | `REPEAT 2 { MOVE` | SyntaxError | OK |
| 20 | Szintaktikai: IF feltétel nélkül | `IF { MOVE }` | SyntaxError | OK |
| 21 | Szintaktikai: ELSE IF nélkül | `ELSE { MOVE }` | SyntaxError | OK |
| 22 | Szemantikai: REPEAT 0 | `REPEAT 0 { MOVE }` | SemanticError | OK |
| 23 | Szemantikai: MOVE 0 | `MOVE 0` | SemanticError | OK |
| 24 | Render: keret és irányfüggő robot | `render(0,0,"EAST")` | helyes keret+ikon | OK |
| 25 | Animátor: ANSI diff-render | frame váltás | csak módosult cellák | OK |
| 26 | Animátor: Ctrl+C visszaállítás | `KeyboardInterrupt` | a terminál helyreáll | OK |
| 27 | Kitty scaler: méret mentés+visszaáll. | mock `kitten @ ls` | 14.5→22→14.5 | OK |
| 28 | Kitty scaler: nem elérhető | kitten=None | hibaüzenet nélkül kihagyja | OK |
| 29 | Kitty scaler: ls nem adja a font_size-t | hiányos ls JSON | fallback: `0` | OK |
| 30 | Szemantikai: MOVE 100 engedélyezett | `MOVE 100` | SemanticCheck sikeres | OK |
| 31 | Szemantikai: MOVE 101 hiba | `MOVE 101` | SemanticError | OK |
| 32 | Szemantikai: REPEAT 1000 engedélyezett | `REPEAT 1000 { MOVE }` | SemanticCheck sikeres | OK |
| 33 | Szemantikai: REPEAT 1001 hiba | `REPEAT 1001 { MOVE }` | SemanticError | OK |
| 34 | Blokkmélyesség 20 elfogadott | 21-es beágyazás | SyntaxError | OK |
| 35 | Blokkmélyesség 21 hiba | 21-es beágyazás | SyntaxError | OK |
| 36 | Lépéskorlát: `REPEAT 1000 { STATUS }` | 1000 STATUS | lépéskorlát hiba nélkül | OK |
| 37 | Lépéskorlát túllépés | `REPEAT 1000 { STATUS }\nSTATUS` | FAIL + "Execution step limit (1000) exceeded" | OK |
| 38 | Műveletkorlát | 3-szor 1000-es üres REPEAT | FAIL + "Operation limit" | OK |
| 39 | Lexikális: Unicode számjegy | `MOVE ²` | LexicalError col 6 | OK |
| 40 | Lexikális: `/` egyetlen karakter | `/` | LexicalError | OK |
| 41 | Lexikális: kisbetűs kulcsszó | `move` | LexicalError | OK |
| 42 | IF AT_GOAL + ELSE | `IF AT_GOAL {...} ELSE {...}` | ELSE ág fut | OK |
| 43 | IF NOT BLOCKED_AHEAD | `IF NOT BLOCKED_AHEAD { MOVE }` | mozgás történik | OK |
| 44 | BLOCKED_AHEAD a pályasarlón | `TURN LEFT\nTURN LEFT\nIF BLOCKED_AHEAD {...}` | NORTH irány | OK |
| 45 | load_map: hiányzó fejlécmező | ideiglenes fájl | MapError | OK |
| 46 | load_map: hibás sorhossz | ideiglenes fájl | MapError | OK |
| 47 | load_map: hibás sor darabszám | ideiglenes fájl | MapError | OK |
| 48 | load_map: érvénytelen karakter | ideiglenes fájl | MapError | OK |
| 49 | load_map: START akadályon | ideiglenes fájl | MapError | OK |
| 50 | load_map: GOAL a pályán kívül | ideiglenes fájl | MapError | OK |
| 51 | load_map: érvénytelen START irány | ideiglenes fájl | MapError | OK |
| 52 | format_ast: REPEAT + IF/ELSE | kis program | pontos AST szöveg | OK |
| 53 | CLI: mars1 + solution1 | `main.main([...])` | visszatérési kód 0 | OK |
| 54 | CLI: mars2 + solution2 | `main.main([...])` | visszatérési kód 0 | OK |
| 55 | CLI: mars2 + solution2_1 | `main.main([...])` | visszatérési kód 1 + SyntaxError | OK |

Futtatás: `python3 -m unittest discover -s tests -v` → **55/55 sikeres**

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
- **Biztonság és korlátok:** `MAX_REPEAT = 1000`, `MAX_MOVE_STEPS = 100`, `MAX_NESTING = 20`, `MAX_EXECUTION_STEPS = 1000`, `MAX_TOTAL_OPERATIONS = 100000`.
- **Differenciális renderelés:** csak a megváltozott cellák frissülnek ANSI cursor-positioning szekvenciákkal a teljes képernyő törlése helyett.
- **Kitty font scaling:** `kitten @ ls` JSON-ból olvassa ki az eredeti betűméretet; ha nem érhető el, hibaüzenet nélkül kihagyja; kivétel és Ctrl+C esetén is visszaállít.
