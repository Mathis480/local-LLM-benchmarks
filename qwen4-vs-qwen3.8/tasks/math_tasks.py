"""Arithmetic / combinatorics / word problems. Every expected answer is computed here, not typed in."""
from fractions import Fraction
from itertools import product
from math import comb

from .common import ANSWER_RULE, numeric_check, string_check


def _primes_below(n):
    sieve = bytearray([1]) * n
    sieve[0:2] = b"\x00\x00"
    for i in range(2, int(n ** 0.5) + 1):
        if sieve[i]:
            sieve[i * i::i] = bytearray(len(sieve[i * i::i]))
    return [i for i in range(n) if sieve[i]]


def _det(m):
    m = [[Fraction(x) for x in row] for row in m]
    n, det = len(m), Fraction(1)
    for c in range(n):
        p = next(r for r in range(c, n) if m[r][c] != 0)
        if p != c:
            m[c], m[p] = m[p], m[c]
            det = -det
        det *= m[c][c]
        for r in range(c + 1, n):
            f = m[r][c] / m[c][c]
            m[r] = [a - f * b for a, b in zip(m[r], m[c])]
    return det


def _annuity(p, rate, n):
    r = Fraction(rate) / 12
    a = float(p) * float(r) / (1 - (1 + float(r)) ** -n)
    return Fraction(round(a * 100), 100)


def _trailing_zeros(n):
    z, k = 0, 5
    while k <= n:
        z += n // k
        k *= 5
    return z


def _shoelace(pts):
    s = 0
    for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]):
        s += x1 * y2 - x2 * y1
    return Fraction(abs(s), 2)


_M = [[2, -1, 0, 3], [1, 4, -2, 0], [0, 3, 5, -1], [-2, 0, 1, 6]]
_CRT = next(n for n in range(1, 7 * 11 * 13 + 1) if n % 7 == 3 and n % 11 == 4 and n % 13 == 5)

# Trains: A leaves 9:00 at 80 km/h, B leaves 9:45 at 100 km/h, 360 km apart.
_t = (Fraction(360) + Fraction(100) * Fraction(3, 4)) / 180          # hours after 9:00
_meet_min = 9 * 60 + _t * 60
assert _meet_min.denominator == 1
_MEET = f"{int(_meet_min) // 60}:{int(_meet_min) % 60:02d}"

RAW = [
    ("m01", "Wie viele positive ganze Zahlen n ≤ 10000 sind weder durch 3 noch durch 5 noch durch 7 teilbar?",
     numeric_check(sum(1 for n in range(1, 10001) if n % 3 and n % 5 and n % 7))),
    ("m02", "Wie groß ist die Quersumme (Summe der Dezimalziffern) von 2^100?",
     numeric_check(sum(map(int, str(2 ** 100))))),
    ("m03", "Auf einem Gitter läuft man von (0,0) nach (8,8) und darf nur Schritte nach rechts (x+1) oder oben (y+1) machen. "
            "Wie viele Wege gibt es, bei denen man nie über der Diagonale ist, also stets y ≤ x gilt?",
     numeric_check(comb(16, 8) // 9)),
    ("m04", "Finde die kleinste positive ganze Zahl n mit n mod 7 = 3, n mod 11 = 4 und n mod 13 = 5.",
     numeric_check(_CRT)),
    ("m05", "Man wirft dreimal hintereinander zwei faire sechsseitige Würfel. Wie groß ist die Wahrscheinlichkeit, "
            "dass mindestens einmal die Augensumme genau 7 ist? Gib das Ergebnis als vollständig gekürzten Bruch a/b an.",
     numeric_check(1 - Fraction(5, 6) ** 3)),
    ("m06", "Wie viele Lösungen hat x + y + z = 20 in ganzen Zahlen mit 0 ≤ x, y, z ≤ 9?",
     numeric_check(sum(1 for x, y in product(range(10), repeat=2) if 0 <= 20 - x - y <= 9))),
    ("m07", "Welchen Rest lässt 7^2026 bei Division durch 1000?",
     numeric_check(pow(7, 2026, 1000))),
    ("m08", "Ein Kredit über 12.000 € wird in 36 gleichen Monatsraten (Annuität) zurückgezahlt. Der Nominalzins ist 4 % p. a., "
            "verzinst wird monatlich mit 4 %/12. Wie hoch ist die Monatsrate, auf den Cent gerundet? Gib nur die Zahl in Euro an.",
     numeric_check(_annuity(12000, Fraction(4, 100), 36), tol=Fraction(1, 100))),
    ("m09", "Mit wie vielen Nullen endet die Dezimaldarstellung von 2026! (Fakultät)?",
     numeric_check(_trailing_zeros(2026))),
    ("m10", "Welchen Flächeninhalt hat das Dreieck mit den Eckpunkten (1|2), (7|5) und (4|11)?",
     numeric_check(_shoelace([(1, 2), (7, 5), (4, 11)]))),
    ("m11", "Wie viele fünfstellige natürliche Zahlen (ohne führende Null) haben Ziffern, die von links nach rechts streng ansteigen?",
     numeric_check(sum(1 for n in range(10000, 100000) if all(a < b for a, b in zip(str(n), str(n)[1:]))))),
    ("m12", "Wie groß ist die Summe aller Primzahlen unter 1000?",
     numeric_check(sum(_primes_below(1000)))),
    ("m13", "Zug A fährt um 9:00 Uhr in X ab und fährt mit konstant 80 km/h nach Y. Zug B fährt um 9:45 Uhr in Y ab und fährt mit "
            "konstant 100 km/h nach X. X und Y sind 360 km voneinander entfernt. Um wie viel Uhr begegnen sich die Züge? "
            "Antworte im Format HH:MM.",
     string_check(_MEET)),
    ("m14", "Ein fairer Würfel wird so lange geworfen, bis jede der sechs Augenzahlen mindestens einmal gefallen ist. "
            "Wie viele Würfe braucht man im Erwartungswert? Gib das exakte Ergebnis als Dezimalzahl an.",
     numeric_check(6 * sum(Fraction(1, k) for k in range(1, 7)))),
    ("m15", "Berechne die Determinante der Matrix (zeilenweise): [2, -1, 0, 3], [1, 4, -2, 0], [0, 3, 5, -1], [-2, 0, 1, 6].",
     numeric_check(_det(_M))),
]

TASKS = [{"id": i, "cat": "mathe", "prompt": p + ANSWER_RULE, "check": c} for i, p, c in RAW]
