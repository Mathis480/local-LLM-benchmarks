"""Python tasks. The model's code block runs in a bwrap sandbox (no network, read-only system, 20 s) against hidden tests."""
import os
import re
import subprocess
import tempfile

RULE = ("\n\nGib die vollständige Lösung in genau einem ```python-Codeblock aus. Nur Standardbibliothek, "
        "keine Eingabe/Ausgabe, kein Testcode.")

SPECS = [
    ("c01", "Schreibe `int_to_roman(n: int) -> str` für 1 ≤ n ≤ 3999 (Standardschreibweise mit Subtraktion, z. B. 1994 → 'MCMXCIV').",
     """
assert int_to_roman(1) == 'I'
assert int_to_roman(4) == 'IV'
assert int_to_roman(9) == 'IX'
assert int_to_roman(14) == 'XIV'
assert int_to_roman(40) == 'XL'
assert int_to_roman(1994) == 'MCMXCIV'
assert int_to_roman(2026) == 'MMXXVI'
assert int_to_roman(3999) == 'MMMCMXCIX'
assert int_to_roman(444) == 'CDXLIV'
"""),
    ("c02", "Schreibe `merge_intervals(iv: list[tuple[int, int]]) -> list[tuple[int, int]]`. Geschlossene Intervalle [a, b] "
            "werden zusammengefasst, wenn sie sich überlappen oder berühren (b1 == a2). Ergebnis aufsteigend sortiert; Eingabe "
            "kann unsortiert und leer sein.",
     """
assert merge_intervals([]) == []
assert merge_intervals([(1, 3), (2, 6), (8, 10), (15, 18)]) == [(1, 6), (8, 10), (15, 18)]
assert merge_intervals([(5, 7), (1, 5)]) == [(1, 7)]
assert merge_intervals([(1, 10), (2, 3), (4, 5)]) == [(1, 10)]
assert merge_intervals([(3, 3)]) == [(3, 3)]
assert merge_intervals([(6, 8), (1, 2), (3, 4)]) == [(1, 2), (3, 4), (6, 8)]
"""),
    ("c03", "Schreibe `parse_de_date(s: str) -> str`, die deutsche Datumsangaben wie '5. März 2024', '05.03.2024', '5.3.24' "
            "oder '1. Januar 1999' in ISO-Format 'YYYY-MM-DD' umwandelt. Zweistellige Jahre bedeuten 20xx. Monatsnamen "
            "ausgeschrieben (Groß/klein egal), auch 'Maerz'. Ungültige Daten (z. B. 30. Februar) lösen ValueError aus.",
     """
assert parse_de_date('5. März 2024') == '2024-03-05'
assert parse_de_date('05.03.2024') == '2024-03-05'
assert parse_de_date('5.3.24') == '2024-03-05'
assert parse_de_date('1. Januar 1999') == '1999-01-01'
assert parse_de_date('24. dezember 2026') == '2026-12-24'
assert parse_de_date('3. Maerz 2001') == '2001-03-03'
assert parse_de_date('29.02.2024') == '2024-02-29'
for bad in ['30. Februar 2024', '29.02.2023', '32.01.2020']:
    try:
        parse_de_date(bad)
    except ValueError:
        pass
    else:
        raise AssertionError(bad)
"""),
    ("c04", "Schreibe eine Klasse `LRUCache(capacity: int)` mit `get(key) -> int` (−1, wenn nicht vorhanden) und "
            "`put(key, value) -> None`. Beide O(1). Wird die Kapazität überschritten, fliegt der am längsten nicht "
            "benutzte Eintrag raus; `get` und `put` zählen als Benutzung.",
     """
c = LRUCache(2)
c.put(1, 1); c.put(2, 2)
assert c.get(1) == 1
c.put(3, 3)
assert c.get(2) == -1
c.put(4, 4)
assert c.get(1) == -1 and c.get(3) == 3 and c.get(4) == 4
c = LRUCache(1)
c.put(1, 1); c.put(1, 5)
assert c.get(1) == 5
c.put(2, 2)
assert c.get(1) == -1 and c.get(2) == 2
c = LRUCache(2)
c.put(1, 1); c.put(2, 2); c.put(1, 10); c.put(3, 3)
assert c.get(2) == -1 and c.get(1) == 10
"""),
    ("c05", "Schreibe `topo_order(deps: dict[str, list[str]]) -> list[str]`. `deps[x]` sind die Knoten, die vor x kommen müssen. "
            "Knoten, die nur in Listen vorkommen, gehören auch dazu. Gib unter allen gültigen Reihenfolgen die lexikographisch "
            "kleinste zurück (bei Wahl immer den alphabetisch kleinsten verfügbaren Knoten). Bei einem Zyklus ValueError.",
     """
assert topo_order({}) == []
assert topo_order({'b': ['a'], 'c': ['a'], 'd': ['b', 'c']}) == ['a', 'b', 'c', 'd']
assert topo_order({'x': [], 'a': ['x']}) == ['x', 'a']
assert topo_order({'c': [], 'b': [], 'a': ['c']}) == ['b', 'c', 'a']
assert topo_order({'z': ['y'], 'm': []}) == ['m', 'y', 'z']
try:
    topo_order({'a': ['b'], 'b': ['a']})
except ValueError:
    pass
else:
    raise AssertionError('cycle')
"""),
    ("c06", "Schreibe `levenshtein(a: str, b: str) -> int` (Einfügen, Löschen, Ersetzen kosten je 1). Muss für zwei Strings "
            "der Länge 2000 in unter 5 Sekunden laufen.",
     """
assert levenshtein('', '') == 0
assert levenshtein('abc', '') == 3
assert levenshtein('kitten', 'sitting') == 3
assert levenshtein('flaw', 'lawn') == 2
assert levenshtein('Straße', 'Strasse') == 2
import random, time
random.seed(1)
a = ''.join(random.choice('acgt') for _ in range(2000))
b = ''.join(random.choice('acgt') for _ in range(2000))
t = time.time(); d = levenshtein(a, b); assert time.time() - t < 5
assert d == levenshtein(b, a)
"""),
    ("c07", "Schreibe `evaluate(expr: str) -> Fraction` (fractions.Fraction), die arithmetische Ausdrücke mit ganzen Zahlen, "
            "+, -, *, /, Klammern, unärem Minus und beliebigen Leerzeichen exakt auswertet. `eval` und `ast` sind verboten. "
            "Division durch 0 → ZeroDivisionError.",
     r"""
from fractions import Fraction as F
import sys
src = open(sys.argv[1]).read().split('# ---- tests ----')[0]
import re as _re
assert not _re.search(r'(?<![\w.])eval\s*\(|\bimport\s+ast\b|\bfrom\s+ast\b|\bcompile\s*\(', src), 'eval/ast benutzt'
assert evaluate('1 + 2 * 3') == 7
assert evaluate('(1 + 2) * 3') == 9
assert evaluate('7 / 2') == F(7, 2)
assert evaluate('-3 - -2') == -1
assert evaluate('2 * (3 + 4) / -(1 - 8)') == 2
assert evaluate('10 - 4 - 3') == 3
assert evaluate('100 / 10 / 5') == 2
assert evaluate(' -(-(2)) ') == 2
try:
    evaluate('1 / (2 - 2)')
except ZeroDivisionError:
    pass
else:
    raise AssertionError('div0')
"""),
    ("c08", "Schreibe `valid_iban(s: str) -> bool` nach ISO 13616 (Leerzeichen ignorieren, Groß/klein egal, Länderlänge prüfen "
            "für mindestens DE=22, AT=20, CH=21, FR=27, NL=18, unbekannte Länder → False, Prüfsumme mod 97 == 1).",
     """
assert valid_iban('DE89 3704 0044 0532 0130 00')
assert valid_iban('de89370400440532013000')
assert not valid_iban('DE89 3704 0044 0532 0130 01')
assert not valid_iban('DE89 3704 0044 0532 0130 0')
assert valid_iban('AT61 1904 3002 3457 3201')
assert valid_iban('CH93 0076 2011 6238 5295 7')
assert valid_iban('NL91 ABNA 0417 1643 00')
assert valid_iban('FR14 2004 1010 0505 0001 3M02 606')
assert not valid_iban('XX00 1234')
assert not valid_iban('')
"""),
    ("c09", "Schreibe `lis_length(xs: list[int]) -> int`: Länge der längsten streng steigenden Teilfolge. Muss für 200.000 "
            "Elemente in unter 2 Sekunden laufen.",
     """
assert lis_length([]) == 0
assert lis_length([10, 9, 2, 5, 3, 7, 101, 18]) == 4
assert lis_length([7, 7, 7]) == 1
assert lis_length([1, 2, 3, 4]) == 4
import random, time
random.seed(2)
xs = [random.randint(0, 10**9) for _ in range(200000)]
t = time.time(); r = lis_length(xs); assert time.time() - t < 2, 'zu langsam'
assert 850 < r < 950, r
"""),
    ("c10", "Schreibe `min_path_cost(grid: list[list[int]]) -> int`: Kosten des billigsten Wegs von oben links nach unten "
            "rechts, Schritte in alle 4 Richtungen, Kosten = Summe der Werte aller betretenen Zellen inklusive Start und Ziel. "
            "Werte ≥ 0. Muss für 300×300 in unter 5 Sekunden laufen.",
     """
assert min_path_cost([[5]]) == 5
assert min_path_cost([[1, 3, 1], [1, 5, 1], [4, 2, 1]]) == 7
assert min_path_cost([[1, 9, 1, 1, 1], [1, 9, 1, 9, 1], [1, 1, 1, 9, 1]]) == 11
import random, time
random.seed(3)
g = [[random.randint(0, 9) for _ in range(300)] for _ in range(300)]
t = time.time(); r = min_path_cost(g); assert time.time() - t < 5
assert r <= sum(g[0]) + sum(g[i][-1] for i in range(1, 300))
"""),
    ("c11", "Schreibe `sort_de(words: list[str]) -> list[str]`, die deutsche Wörter nach DIN 5007-2 (Telefonbuch) sortiert: "
            "ä=ae, ö=oe, ü=ue, ß=ss, Groß/Kleinschreibung zählt nicht. Bei Gleichstand nach dieser Regel kommt die Form "
            "ohne Umlaut zuerst, danach normale String-Ordnung.",
     """
assert sort_de(['Müller', 'Mueller', 'Muller', 'Mahler']) == ['Mahler', 'Mueller', 'Müller', 'Muller']
assert sort_de(['Öl', 'Ofen', 'oel']) == ['oel', 'Öl', 'Ofen']
assert sort_de(['Straße', 'Strasse', 'Strand']) == ['Strand', 'Strasse', 'Straße']
assert sort_de([]) == []
"""),
    ("c12", "Schreibe `rle_encode(s: str) -> str` und `rle_decode(s: str) -> str`. Format: Anzahl gefolgt vom Zeichen, z. B. "
            "'aaabcc' → '3a1b2c'. Die Eingabe von rle_encode kann beliebige Zeichen enthalten, auch Ziffern; rle_decode(rle_encode(x)) == x muss immer gelten.",
     """
assert rle_encode('') == ''
assert rle_encode('aaabcc') == '3a1b2c'
assert rle_decode('3a1b2c') == 'aaabcc'
assert rle_encode('a' * 12) == '12a'
for x in ['', 'x', '1112223', 'aa11bb', '9' * 15 + 'z', 'ääß  ']:
    assert rle_decode(rle_encode(x)) == x, x
"""),
]


def _extract(text):
    blocks = re.findall(r"```(?:python|py)?\s*\n(.*?)```", text or "", re.S)
    return blocks[-1] if blocks else None


def run_sandboxed(code, tests, timeout=20):
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "sol.py")
        with open(path, "w") as f:
            f.write(code + "\n\n# ---- tests ----\n" + tests)
        cmd = ["bwrap", "--ro-bind", "/usr", "/usr", "--symlink", "usr/lib", "/lib", "--symlink", "usr/lib64", "/lib64",
               "--symlink", "usr/bin", "/bin", "--proc", "/proc", "--dev", "/dev", "--ro-bind", d, "/work",
               "--unshare-all", "--die-with-parent", "--chdir", "/work",
               "/usr/bin/python3", "-I", "/work/sol.py", "/work/sol.py"]
        try:
            p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            return False, "Timeout"
        if p.returncode == 0:
            return True, "alle Tests bestanden"
        err = (p.stderr or "").strip().splitlines()
        return False, (err[-1] if err else f"exit {p.returncode}")[:300]


def _make_check(tests):
    def check(reply):
        code = _extract(reply["content"])
        if code is None:
            return False, "kein Codeblock"
        return run_sandboxed(code, tests)
    return check


TASKS = [{"id": i, "cat": "code", "prompt": p + RULE, "check": _make_check(t), "tests": t} for i, p, t in SPECS]
