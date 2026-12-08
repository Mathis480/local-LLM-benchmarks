"""Helpers shared by the task modules."""
import re
from fractions import Fraction


def final_answer(text):
    """Last 'ANTWORT: ...' line of a reply, or None."""
    hits = re.findall(r"ANTWORT:\s*(.+)", text or "")
    if not hits:
        return None
    ans = hits[-1].strip().strip("*`$ ").rstrip(".")
    return ans


def to_number(s):
    """Parse '1.234,5', '1234.5', '91/216', '€ 354,29' and similar into a Fraction."""
    if s is None:
        return None
    s = s.replace("−", "-").replace("€", "").replace("EUR", "").replace(" ", "").replace(" ", "")
    s = s.strip(".")
    m = re.fullmatch(r"(-?\d+)/(\d+)", s)
    if m:
        return Fraction(int(m.group(1)), int(m.group(2)))
    if "," in s and "." in s:          # 1.234,56 -> 1234.56
        s = s.replace(".", "").replace(",", ".")
    elif "," in s:
        s = s.replace(",", ".")
    try:
        return Fraction(s)
    except (ValueError, ZeroDivisionError):
        return None


def numeric_check(expected, tol=Fraction(0)):
    expected = Fraction(expected)

    def check(reply):
        ans = final_answer(reply["content"])
        got = to_number(ans)
        if got is None:
            return False, f"keine Zahl: {ans!r}"
        ok = abs(got - expected) <= tol
        return ok, f"erwartet {expected}, bekommen {ans}"
    return check


def string_check(expected):
    def norm(x):
        return re.sub(r"\s+", "", x or "").lower()

    def check(reply):
        ans = final_answer(reply["content"])
        return norm(ans) == norm(expected), f"erwartet {expected!r}, bekommen {ans!r}"
    return check


ANSWER_RULE = "\n\nSchreibe am Ende eine eigene Zeile im Format `ANTWORT: <Ergebnis>` und nichts weiter darin."
