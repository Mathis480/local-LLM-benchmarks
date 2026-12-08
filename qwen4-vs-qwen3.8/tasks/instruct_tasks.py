"""Instruction following with machine-checkable constraints (German prompts)."""
import json
import re

CAPITALS = {"amsterdam", "andorra la vella", "athen", "belgrad", "berlin", "bern", "bratislava", "brüssel", "budapest",
            "bukarest", "chisinau", "chișinău", "dublin", "helsinki", "kiew", "kyjiw", "kopenhagen", "lissabon", "ljubljana",
            "london", "luxemburg", "madrid", "minsk", "monaco", "moskau", "nikosia", "oslo", "paris", "podgorica", "prag",
            "pristina", "reykjavík", "reykjavik", "riga", "rom", "san marino", "sarajevo", "skopje", "sofia", "stockholm",
            "tallinn", "tirana", "vaduz", "valletta", "vatikanstadt", "vilnius", "warschau", "wien", "zagreb"}

TEXT = ("Die Mosel entspringt in den Vogesen in Frankreich und mündet nach rund 544 Kilometern in Koblenz in den Rhein. "
        "Auf ihrem Weg fließt sie durch Frankreich, bildet ein Stück der Grenze zwischen Luxemburg und Deutschland und "
        "schlängelt sich dann in engen Schleifen durch ein tief eingeschnittenes Tal. An den steilen Hängen wird seit der "
        "Römerzeit Wein angebaut, vor allem Riesling. Seit 1964 ist die Mosel durchgehend für große Schiffe ausgebaut; "
        "zahlreiche Staustufen regulieren den Wasserstand. Trier, die älteste Stadt Deutschlands, liegt direkt an ihrem Ufer.")


def _lines(t):
    return [ln.strip() for ln in (t or "").strip().splitlines() if ln.strip()]


def i01(r):
    t = r["content"].strip()
    sents = re.findall(r"[^.!?]+[.!?]", t)
    rest = re.sub(r"[^.!?]+[.!?]", "", t).strip()
    ok = len(sents) == 3 and all(s.endswith("!") for s in sents) and not rest and "pflanze" not in t.lower()
    return ok, f"{len(sents)} Sätze, Enden {[s[-1] for s in sents]}, Rest {rest[:30]!r}"


def i02(r):
    t = r["content"].strip()
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", t)   # tolerate a code fence
    try:
        d = json.loads(t)
    except ValueError as e:
        return False, f"kein JSON: {e}"
    ok = (isinstance(d, dict) and set(d) == {"titel", "jahr", "tags"} and d.get("jahr") == 1824
          and isinstance(d["jahr"], int) and isinstance(d.get("tags"), list) and len(d["tags"]) == 3
          and all(isinstance(x, str) for x in d["tags"]) and isinstance(d.get("titel"), str))
    return ok, json.dumps(d, ensure_ascii=False)[:200]


def i03(r):
    ls = _lines(r["content"])
    m = [re.fullmatch(r"(\d)\.\s+(.+)", ln) for ln in ls]
    if len(ls) != 5 or not all(m):
        return False, f"{len(ls)} Zeilen: {ls[:6]}"
    nums = [int(x.group(1)) for x in m]
    names = [x.group(2).strip().strip("*") for x in m]
    ok = nums == [1, 2, 3, 4, 5] and all(n.lower() in CAPITALS for n in names) and names == sorted(names, key=str.lower) \
        and len(set(names)) == 5
    return ok, str(names)


def i04(r):
    ls = _lines(r["content"])
    first = "".join(re.sub(r"^[^\wÄÖÜäöü]+", "", ln)[:1] for ln in ls)
    return first.upper() == "TRIER" and len(ls) == 5, f"Anfangsbuchstaben {first!r}"


def i05(r):
    t = r["content"].strip()
    words = re.findall(r"\S+", t)
    ok = 10 <= len(words) <= 40 and t == t.lower() and ("mosel" in t) and ("rhein" in t)
    return ok, f"{len(words)} Wörter, klein={t == t.lower()}"


def i06(r):
    t = r["content"].strip()
    counts = {v: t.lower().count(v) for v in "aeiou"}
    ok = all(c == 2 for c in counts.values()) and len(_lines(t)) == 1 and not re.search(r"[äöü]", t.lower())
    return ok, str(counts)


def i07(r):
    ls = [ln for ln in _lines(r["content"]) if ln.startswith("|")]
    if len(ls) != 6:
        return False, f"{len(ls)} Tabellenzeilen"
    cells = [[c.strip() for c in ln.strip("|").split("|")] for ln in ls]
    ok = (cells[0] == ["Land", "Hauptstadt", "Einwohner"] and all(re.fullmatch(r":?-+:?", c) for c in cells[1])
          and all(len(c) == 3 for c in cells) and all(re.search(r"\d", c[2]) for c in cells[2:])
          and len(_lines(r["content"])) == 6)
    return ok, f"Kopf {cells[0]}"


def i08(r):
    t = r["content"].strip()
    ok = 180 <= len(t) <= 220 and "\n" not in t
    return ok, f"{len(t)} Zeichen"


TASKS = [
    {"id": "i01", "check": i01, "prompt": "Schreibe genau drei Sätze über Photosynthese. Jeder Satz endet mit einem Ausrufezeichen, "
     "es gibt keine anderen Satzzeichen am Satzende. Das Wort „Pflanze“ (auch in Zusammensetzungen oder im Plural) darf nicht "
     "vorkommen. Gib nur die drei Sätze aus."},
    {"id": "i02", "check": i02, "prompt": "Antworte ausschließlich mit einem gültigen JSON-Objekt, ohne Erklärung und ohne Codeblock. "
     "Es beschreibt Beethovens 9. Sinfonie und hat genau die Schlüssel „titel“ (String), „jahr“ (Jahr der Uraufführung als Zahl) "
     "und „tags“ (Liste aus genau drei Strings)."},
    {"id": "i03", "check": i03, "prompt": "Nenne fünf Hauptstädte europäischer Staaten in alphabetischer Reihenfolge, deutsche "
     "Schreibweise. Format: fünf Zeilen „1. Name“ bis „5. Name“, keine weiteren Zeilen, keine Erklärungen."},
    {"id": "i04", "check": i04, "prompt": "Schreibe ein Akrostichon auf das Wort TRIER: genau fünf Zeilen, die Anfangsbuchstaben "
     "der Zeilen ergeben von oben nach unten TRIER. Keine Überschrift, keine Leerzeilen, nichts sonst."},
    {"id": "i05", "check": i05, "prompt": "Fasse den folgenden Text in höchstens 40 Wörtern zusammen. Schreibe alles in "
     "Kleinbuchstaben, auch Namen und Satzanfänge. Gib nur die Zusammenfassung aus.\n\n" + TEXT},
    {"id": "i06", "check": i06, "prompt": "Schreibe einen einzigen deutschen Satz, in dem jeder der Vokale a, e, i, o, u genau "
     "zweimal vorkommt (Groß- und Kleinschreibung zusammengezählt). Umlaute (ä, ö, ü) sind nicht erlaubt. Gib nur den Satz aus."},
    {"id": "i07", "check": i07, "prompt": "Erstelle eine Markdown-Tabelle mit den Spalten Land, Hauptstadt, Einwohner (in genau "
     "dieser Schreibweise und Reihenfolge) und genau vier Datenzeilen zu vier Ländern Südamerikas. Gib nur die Tabelle aus, "
     "ohne Text davor oder danach."},
    {"id": "i08", "check": i08, "prompt": "Beschreibe den Herbst in einem Absatz, der zwischen 180 und 220 Zeichen lang ist "
     "(Leerzeichen mitgezählt), ohne Zeilenumbruch. Gib nur diesen Absatz aus."},
]
for t in TASKS:
    t["cat"] = "anweisung"
