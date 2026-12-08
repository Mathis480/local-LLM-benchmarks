"""Logic puzzles. Each one is solved here by brute force; import fails if a puzzle has no unique solution."""
from itertools import permutations, product

from .common import ANSWER_RULE, string_check


def _unique(solutions, name):
    assert len(solutions) == 1, f"{name}: {len(solutions)} Lösungen {solutions[:5]}"
    return solutions[0]


# --- Puzzle 1: knights and knaves -------------------------------------------------------------
# True = Ritter (always tells the truth), False = Schurke (always lies).
def _kk():
    sols = []
    for a, b, c, d in product([True, False], repeat=4):
        s_a = (not b) and (not c)                      # A: "B und C sind beide Schurken."
        s_b = (a + b + c + d) == 2                     # B: "Genau zwei von uns vieren sind Ritter."
        s_c = d == a                                   # C: "D ist von derselben Art wie A."
        s_d = (not a) or (not c)                       # D: "A oder C ist ein Schurke."
        if (s_a == a) and (s_b == b) and (s_c == c) and (s_d == d):
            sols.append("".join("R" if x else "S" for x in (a, b, c, d)))
    return _unique(sols, "kk")


# --- Puzzle 2: queue ordering ----------------------------------------------------------------
_P = ["Anna", "Ben", "Clara", "David", "Emma"]


def _queue():
    sols = []
    for order in permutations(_P):
        pos = {n: i for i, n in enumerate(order)}      # 0 = vorne
        if abs(pos["Ben"] - pos["David"]) != 1:
            continue
        if pos["Emma"] in (0, 4):
            continue
        if not (pos["Clara"] == pos["Emma"] + 2 or pos["Emma"] == pos["Clara"] + 2):
            continue
        if pos["David"] == 4:
            continue
        if pos["Ben"] < pos["Anna"]:
            continue
        sols.append(",".join(order))
    return _unique(sols, "queue")


# --- Puzzle 3: four houses ------------------------------------------------------------------
_COL = ["rot", "grün", "blau", "gelb"]
_PET = ["Hund", "Katze", "Fisch", "Vogel"]
_NAT = ["Deutsche", "Französin", "Italiener", "Spanierin"]


def _houses():
    sols = []
    for col in permutations(_COL):
        if col.index("grün") + 1 != col.index("blau"):           # Grün steht direkt links von Blau
            continue
        if col[0] == "rot":                                       # Das rote Haus ist nicht ganz links
            continue
        for nat in permutations(_NAT):
            if nat[col.index("gelb")] != "Italiener":             # Der Italiener wohnt im gelben Haus
                continue
            if nat[0] != "Spanierin" and nat[3] != "Spanierin":   # Die Spanierin wohnt an einem Ende
                continue
            if abs(nat.index("Deutsche") - col.index("rot")) != 1:  # Die Deutsche wohnt neben dem roten Haus
                continue
            for pet in permutations(_PET):
                if pet[nat.index("Französin")] != "Katze":        # Die Französin hat die Katze
                    continue
                if abs(pet.index("Hund") - pet.index("Vogel")) != 1:  # Hund und Vogel wohnen nebeneinander
                    continue
                if pet[col.index("blau")] == "Hund":              # Im blauen Haus wohnt kein Hund
                    continue
                if pet[3] != "Vogel":                             # Ganz rechts wohnt der Vogel
                    continue
                if pet[nat.index("Deutsche")] == "Fisch":         # Die Deutsche hat keinen Fisch
                    continue
                sols.append(nat[pet.index("Fisch")])
    sols = sorted(set(sols))
    return _unique(sols, "houses")


TASKS = [
    {"id": "l01", "cat": "logik", "check": string_check(_kk()), "prompt":
     "Auf einer Insel gibt es Ritter, die immer die Wahrheit sagen, und Schurken, die immer lügen. Vier Bewohner A, B, C, D sagen:\n"
     "A: „B und C sind beide Schurken.“\n"
     "B: „Genau zwei von uns vieren sind Ritter.“\n"
     "C: „D ist von derselben Art wie A.“\n"
     "D: „A oder C ist ein Schurke.“\n"
     "Wer ist was? Gib die Antwort als vier Buchstaben in der Reihenfolge A, B, C, D an, R für Ritter und S für Schurke (z. B. RSSR)."
     + ANSWER_RULE},
    {"id": "l02", "cat": "logik", "check": string_check(_queue()), "prompt":
     "Anna, Ben, Clara, David und Emma stehen hintereinander in einer Schlange (Platz 1 = vorne, Platz 5 = hinten).\n"
     "- Ben und David stehen direkt nebeneinander.\n"
     "- Emma steht weder ganz vorne noch ganz hinten.\n"
     "- Zwischen Clara und Emma steht genau eine Person.\n"
     "- David steht nicht ganz hinten.\n"
     "- Ben steht nicht vor Anna.\n"
     "In welcher Reihenfolge stehen sie? Gib die Namen von vorne nach hinten, durch Kommas getrennt, ohne Leerzeichen an."
     + ANSWER_RULE},
    {"id": "l03", "cat": "logik", "check": string_check(_houses()), "prompt":
     "Vier Häuser stehen nebeneinander in einer Reihe (von links nach rechts). Jedes hat eine andere Farbe (rot, grün, blau, gelb), "
     "in jedem wohnt eine Person anderer Nationalität (Deutsche, Französin, Italiener, Spanierin) mit einem anderen Haustier "
     "(Hund, Katze, Fisch, Vogel).\n"
     "1. Das grüne Haus steht direkt links neben dem blauen.\n"
     "2. Das rote Haus steht nicht ganz links.\n"
     "3. Der Italiener wohnt im gelben Haus.\n"
     "4. Die Spanierin wohnt in einem der beiden äußeren Häuser.\n"
     "5. Die Deutsche wohnt direkt neben dem roten Haus.\n"
     "6. Die Französin hat die Katze.\n"
     "7. Hund und Vogel wohnen in benachbarten Häusern.\n"
     "8. Im blauen Haus wohnt kein Hund.\n"
     "9. Im Haus ganz rechts wohnt der Vogel.\n"
     "10. Die Deutsche hat keinen Fisch.\n"
     "Welche Nationalität hat die Person mit dem Fisch? Antworte mit einem Wort (Deutsche, Französin, Italiener oder Spanierin)."
     + ANSWER_RULE},
]
