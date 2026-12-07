# Előadáson bemutatandó projekt – Saját mininyelv fordítóprogramja vagy interpretere

## A projekt célja

A projekt célja egy saját tervezésű mininyelvhez **ténylegesen működő fordítóprogram vagy interpreter** elkészítése, egy választott elemzőeszköz vagy elemzőgenerátor alkalmazásával vagy saját elemző megvalósításával. A lexikális és szintaktikai elemzés önmagában **nem elegendő**: a helyes bemenetből előállított faszerkezetet a programnak a további feldolgozásban fel kell használnia, és a bemenetnek megfelelő eredményt kell előállítania vagy műveleteket kell végrehajtania.

A projekt eredményeként olyan működő alkalmazásnak kell elkészülnie, amely a saját nyelven megadott bemenetet elemzi, majd annak jelentése alapján műveleteket hajt végre, működést szimulál, vagy egy másik rendszer által felhasználható kimenetet állít elő.

A fejlesztési folyamatot, a tervezési döntéseket, az implementációt és a tesztelést be kell mutatni.

## A projekt lépései

### 1. Nyelv tervezése

A projekt egyik fő feladata egy saját mininyelv megtervezése. Ez lehet például parancsnyelv, konfigurációs leíró nyelv, adatfeldolgozó vagy lekérdező nyelv, illetve egyszerű programozási vagy vezérlési nyelv. A cél nem egy létező nyelv elemzőjének változtatás nélküli átvétele.

A nyelv grammatikája tartalmazzon **legalább 10 különböző szabályt**, amelyek a nyelv különböző elemeit és szerkezeteit írják le (például változók, értékek, kifejezések, utasítások, listák vagy blokkok).

A nyelvben kötelezően szerepeljenek a következő szerkezetek:

- **Szekvencia:** több elem meghatározott sorrendben követi egymást.
- **Választás:** több lehetséges szerkezet közül az egyik használható.
- **Ismétlés:** egy elem vagy szerkezet többször is előfordulhat.
- **Opcionális elem:** egy elem megjelenése nem kötelező.
- **Összetett szerkezet:** egy szerkezet más szerkezeteket is tartalmazhat, például egy blokk több utasítást, vagy egy kifejezés további kifejezéseket.

### 2. Elemzőeszköz vagy elemzőgenerátor választása

A nyelv lexikális és szintaktikai elemzéséhez használhattok meglévő elemzőeszközt, vagy készíthettek saját elemzőt.

Mutassátok be az alkalmazott elemzési módszert (például LL, LR, LALR, PEG, Earley, ...), illetve saját elemző esetén annak működési elvét. Külön térjetek ki a tokenek felismerésére, a szóközök és megjegyzések kezelésére, valamint a lexikális és szintaktikai hibákra.

### 3. Lexikális és szintaktikai elemzés, faszerkezet

Az elemző ismerje fel a nyelv szintaktikailag helyes bemeneteit, és utasítsa el a hibás bemeneteket. Az elemzés eredményeként álljon rendelkezésre **absztrakt szintaxisfa (AST)** vagy az elemző által generált elemzési fa,

<div style="break-after: page;"></div>

amelyet a program a további feldolgozásban ténylegesen felhasznál.

A bemutatón szemléltetni kell a faszerkezetet, és el kell magyarázni, hogy a csomópontjai hogyan vesznek részt a feldolgozásban.

### 4. További feldolgozási fázis – választható megoldások

Minden projektnek ténylegesen működő interpretert vagy fordítóprogramot kell eredményeznie. A következő megoldások közül lehet választani:

**A. Interpreter készítése.** A saját nyelven írt programot a faszerkezet bejárásával közvetlenül hajtsátok végre. Például számítsátok ki a kifejezéseket, hajtsatok végre parancsokat, vagy alkalmazzatok konfigurációs műveleteket egy szimulált környezetben.

**B. Kódgenerálás.** A saját nyelven írt programot fordítsátok le egy választott célnyelvre (például Python, JavaScript vagy C). Az előállított kódnak vagy más formátumú kimenetnek a célrendszerben ténylegesen felhasználhatónak kell lennie, és meg kell őriznie a bemenet jelentését.

**C. Szemantikai elemzés és végrehajtás/fordítás.** Végezzetek szemantikai ellenőrzéseket (például deklarációk, hatókörök, típusok, hivatkozások vagy konfigurációs megszorítások ellenőrzését), majd a sikeresen ellenőrzött programot hajtsátok végre vagy fordítsátok futtatható kódra. A szemantikai ellenőrzés önmagában nem teljesíti ezt a követelményt.

A választott megoldásnak látható, ellenőrizhető eredményt kell előállítania. A puszta „helyes/hibás” visszajelzés nem tekinthető interpreternek vagy fordítóprogramnak.

### 5. Implementáció és tesztelés

Készítsetek **legalább 20 tesztesetet**, amelyek lefedik a fő nyelvi konstrukciókat és a teljes feldolgozási folyamatot. Ezek között legyen:

- legalább 10 helyes bemenet, a hozzájuk tartozó elvárt eredménnyel;
- legalább 10 lexikális vagy szintaktikai hibát tartalmazó bemenet.

A tesztek fedjék le az egymásba ágyazott szerkezeteket, a határeseteket, valamint a szemantikai hibákat is, amennyiben a program ilyen ellenőrzéseket végez.

Minden teszthez adjátok meg a bemenetet, az elvárt eredményt és a tényleges eredményt. A hibák esetén a program lehetőség szerint adjon informatív hibaüzenetet (például hibakategória, sor és oszlop). Nem kötelező több hiba után automatikusan folytatni az elemzést.

### 6. Bemutató

A bemutatón ismertessétek:

1. A nyelv célját és szabályait: a felhasználási területét, a fő nyelvi konstrukciókat és néhány teljes, érvényes bemeneti példát.
2. Az elemzőt: a választott eszközt, a kulcsszavakat, tokeneket, speciális szimbólumokat, a grammatikát és az alkalmazott elemzési módszert.
3. Az AST-t vagy elemzési fát: a faszerkezetet és annak felhasználását a feldolgozásban.
4. A működő interpretert vagy fordítóprogramot: mutassátok be egy teljes bemenet feldolgozását, annak végrehajtását, szimulációját vagy lefordítását, valamint az előállított eredményt.
5. A tesztelést és hibakezelést: legalább egy helyes és egy hibás bemenet feldolgozását.
6. A fejlesztési kihívásokat: a fontosabb problémákat és azok megoldását.

A bemutató során kérhető egy bemenet helyszíni módosítása és az új eredmény ismertetése is.

<div style="break-after: page;"></div>

## Pontozás

| Követelmény | Pontszám |
|:--|--:|
| 1. Saját nyelv és grammatika tervezése | 2 |
| 2. Lexikális és szintaktikai elemzés | 2 |
| 3. AST előállítása | 1 |
| 4. Működő interpreter vagy fordítóprogram megvalósítása (A, B vagy C) | 3 |
| 5. Tesztelés, bemutató | 2 |
| **Összesen** | **10** |

### A 10-es érdemjegy feltételei

A **10-es érdemjegyhez az összes kötelező követelmény teljesítése és a működő projekt szemináriumon való bemutatása is szükséges.** Nem elegendő a forráskód leadása. A bemutatón a hallgatónak ismertetnie kell a megoldás működését, és válaszolnia kell a megvalósítással kapcsolatos kérdésekre.

Aki a projektet csak a vizsgaidőszakban mutatja be, legfeljebb **8-as** érdemjegyet kaphat. A projektet alapvetően egyénileg kell elkészíteni. **2–3 fős csoportmunka megengedett, de ebben az esetben a maximális érdemjegy 8-as.**

Az alább közölt konfigurációs mintaprojekt változtatás nélküli felhasználásával szintén legfeljebb **6-as** érdemjegy szerezhető. Ezek a korlátozások a megszerzett pontszámtól független felső határok.

### További értékelhető megoldások

Az alapkövetelményeken túl pozitívan értékelhető például saját elemző készítése, összetettebb szemantikai vizsgálat vagy típusellenőrzés, fejlettebb hibadiagnosztika, optimalizálás, illetve a feldolgozási lépések vizualizálása. Ezek **nem helyettesítik** a kötelező működő interpretert vagy fordítóprogramot.

---

## Nyelvi komplexitás

### 1. Szekvencia

A szekvencia meghatározza a szimbólumok vagy utasítások kötelező sorrendjét. Például egy aritmetikai kifejezésben az operandusok és operátorok szabályos sorrendben szerepelnek.

Egy egyszerű protokoll üzenetsorrendje:

```text
HELLO client-v1
USER alice
PASS secret123
OK authenticated
```

A protokoll csak akkor érvényes, ha az üzenetek a meghatározott sorrendben követik egymást.

<div style="break-after: page;"></div>

### 2. Választás (alternáció)

A nyelv egy adott helyen több megengedett szerkezet közül választhat. Például a `type:` után az `int`, `string` vagy `bool` valamelyike következhet. A `|` jel a grammatikában az alternációt jelölheti, nem feltétlenül része a bemeneti szövegnek.

### 3. Ismétlés

Egy szerkezet nulla vagy több, illetve a grammatika előírásától függően egy vagy több alkalommal jelenhet meg. Példa: `[elem1, elem2, elem3]`.

### 4. Opcionális szerkezetek

Egy elem vagy blokk jelenléte nem kötelező. Például egy konfigurációban a `timeout` beállítás elhagyható.

### 5. Összetett és egymásba ágyazott szerkezetek

Kisebb nyelvi elemekből összetett szerkezetek hozhatók létre, például utasításblokkok, listák vagy egymásba ágyazott konfigurációs blokkok. Példa: több utasításból álló blokk, amely újabb blokkot tartalmaz.

### Példa egy konfigurációs nyelvre

Egy lehetséges projekt egy webkiszolgáló beállításait leíró saját nyelv. Az alábbi példák YAML-szerű minták; a hallgató maga határozza meg a saját nyelvének pontos szintaxisát és szemantikáját.

**Szekvencia:** egymás után következő beállítások.

```yaml
server_name: example.com
port: 80
allowed_ips: [192.168.1.1, 192.168.1.2]
```

**Választás:** különböző típusú konfigurációs blokkok.

```yaml
database:
  type: mysql
  host: localhost
  port: 3306

cache:
  type: redis
  host: localhost
  port: 6379
```

**Ismétlés:** több szolgáltatás felsorolása.

```yaml
services:
  - name: service1
    protocol: http
  - name: service2
    protocol: https
```

**Opcionális szerkezet:** elhagyható időkorlát.

<div style="break-after: page;"></div>

```yaml
logging:
  level: debug
  timeout: 30 # opcionális
```

**Összetett szerkezet:** több albeállítást tartalmazó blokk.

```yaml
security:
  encryption: true
  allowed_methods: [GET, POST, PUT]
```

**Fontos:** a konfiguráció felismerése és szintaktikai ellenőrzése önmagában nem teljesíti a projektet. A működő megoldás például feldolgozhatja a beállításokat egy szimulált kiszolgáló működésének vezérlésére, vagy más formátumú, ténylegesen felhasználható konfigurációt generálhat. A mintaprojekt változtatás nélküli átvételével legfeljebb **6-os** érdemjegy szerezhető.

---

## Használható elemzőeszközök

Az alábbi lista kiindulópont, nem kötelező ezek közül választani. Az eszközök eltérő kategóriákba tartozhatnak: elemzőgenerátorok, parsing könyvtárak vagy parserkombinátorok.

- **PLY (Python):** [https://ply.readthedocs.io/en/latest/](https://ply.readthedocs.io/en/latest/) – `pip install ply`
- **Lark (Python):** [https://lark-parser.readthedocs.io/en/latest/](https://lark-parser.readthedocs.io/en/latest/) – `pip install lark`
- **Flex + Bison:** [https://github.com/westes/flex](https://github.com/westes/flex) és [https://www.gnu.org/software/bison/](https://www.gnu.org/software/bison/) – Linux: `sudo apt install flex bison`; macOS: `brew install flex bison`; Windows: [https://github.com/lexxmark/winflexbison/releases/](https://github.com/lexxmark/winflexbison/releases/)
- **ANTLR (Java és további célnyelvek):** [https://www.antlr.org/](https://www.antlr.org/)
- **JavaCC (Java):** [https://javacc.github.io/javacc/](https://javacc.github.io/javacc/)
- **Jison (JavaScript):** [https://gerhobbelt.github.io/jison/](https://gerhobbelt.github.io/jison/)
- **Nearley (JavaScript):** [https://nearley.js.org/](https://nearley.js.org/)
- **Parsec (Haskell):** [https://github.com/haskell/parsec](https://github.com/haskell/parsec)
- **FastParse (Scala):** [https://github.com/lihaoyi/fastparse](https://github.com/lihaoyi/fastparse)
- **Ragel (állapotgép-generátor, elsősorban lexikális feldolgozáshoz):** [https://www.colm.net/open-source/ragel/](https://www.colm.net/open-source/ragel/)
- **Lemon (parsergenerátor):** [https://www.sqlite.org/src/doc/trunk/doc/lemon.html](https://www.sqlite.org/src/doc/trunk/doc/lemon.html)

További lehetőségek: Coco/R, SableCC, GOLD Parser, Happy, Menhir, Marpa, Ohm, Pegen, Racc, Mouse, TatSu ...

Olyan eszköz is választható, amelyhez a további feldolgozási fázist külön kell implementálni.
