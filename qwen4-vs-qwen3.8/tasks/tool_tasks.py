"""Function calling via the OpenAI-compatible `tools` field."""
import json
import re

TOOLS = [
    {"type": "function", "function": {
        "name": "get_weather", "description": "Wettervorhersage für eine Stadt.",
        "parameters": {"type": "object", "properties": {
            "city": {"type": "string"},
            "day": {"type": "string", "enum": ["heute", "morgen", "übermorgen"]},
            "unit": {"type": "string", "enum": ["celsius", "fahrenheit"]}},
            "required": ["city", "day", "unit"]}}},
    {"type": "function", "function": {
        "name": "convert_currency", "description": "Rechnet einen Betrag zum aktuellen Kurs um.",
        "parameters": {"type": "object", "properties": {
            "amount": {"type": "number"},
            "from": {"type": "string", "description": "ISO-4217-Code, z. B. EUR"},
            "to": {"type": "string", "description": "ISO-4217-Code"}},
            "required": ["amount", "from", "to"]}}},
    {"type": "function", "function": {
        "name": "create_event", "description": "Legt einen Kalendertermin an.",
        "parameters": {"type": "object", "properties": {
            "title": {"type": "string"},
            "date": {"type": "string", "description": "YYYY-MM-DD"},
            "start": {"type": "string", "description": "HH:MM, 24-Stunden"},
            "duration_min": {"type": "integer"}},
            "required": ["title", "date", "start", "duration_min"]}}},
]


def _calls(reply):
    out = []
    for c in reply.get("tool_calls") or []:
        fn = c.get("function", {})
        try:
            args = json.loads(fn.get("arguments") or "{}")
        except ValueError:
            args = {"_unparsable": fn.get("arguments")}
        out.append((fn.get("name"), args))
    return out


def _low(x):
    return str(x).strip().lower()


def t01(r):
    c = _calls(r)
    ok = len(c) == 1 and c[0][0] == "get_weather" and _low(c[0][1].get("city")) == "trier" \
        and c[0][1].get("day") == "morgen" and c[0][1].get("unit") == "fahrenheit"
    return ok, str(c)


def t02(r):
    c = _calls(r)
    ok = len(c) == 1 and c[0][0] == "convert_currency" and float(c[0][1].get("amount", -1)) == 250 \
        and _low(c[0][1].get("from")) == "chf" and _low(c[0][1].get("to")) == "eur"
    return ok, str(c)


def t03(r):
    c = _calls(r)
    ok = len(c) == 1 and c[0][0] == "create_event" and c[0][1].get("date") == "2027-02-03" \
        and c[0][1].get("start") in ("14:30", "14:30:00") and int(c[0][1].get("duration_min", 0)) == 45 \
        and "gutachten" in _low(c[0][1].get("title"))
    return ok, str(c)


def t04(r):
    c = _calls(r)
    return (not c) and re.search(r"\b391\b", r["content"] or "") is not None, f"calls={c}, text={(r['content'] or '')[:80]!r}"


def t05(r):
    c = sorted(_calls(r), key=lambda x: _low(x[1].get("city")))
    ok = len(c) == 2 and all(n == "get_weather" and a.get("day") == "heute" and a.get("unit") == "celsius" for n, a in c) \
        and [_low(a.get("city")) for _, a in c] in (["hamburg", "münchen"], ["hamburg", "muenchen"], ["hamburg", "munich"])
    return ok, str(c)


def t06(r):
    t = r["content"] or ""
    ok = not _calls(r) and re.search(r"231[,.]4", t) is not None and "regen" in t.lower()
    return ok, t[:120]


_T06_MSGS = [
    {"role": "user", "content": "Wie wird das Wetter morgen in Trier? Und rechne mir 250 Franken in Euro um."},
    {"role": "assistant", "content": "", "tool_calls": [
        {"id": "call_1", "type": "function", "function": {"name": "get_weather",
         "arguments": json.dumps({"city": "Trier", "day": "morgen", "unit": "celsius"})}},
        {"id": "call_2", "type": "function", "function": {"name": "convert_currency",
         "arguments": json.dumps({"amount": 250, "from": "CHF", "to": "EUR"})}}]},
    {"role": "tool", "tool_call_id": "call_1", "content": json.dumps(
        {"city": "Trier", "day": "morgen", "temp_max": 7, "temp_min": 2, "condition": "Regen, ab Mittag Schauer"})},
    {"role": "tool", "tool_call_id": "call_2", "content": json.dumps(
        {"amount": 250, "from": "CHF", "to": "EUR", "rate": 1.0656, "result": 266.40})},
    {"role": "user", "content": "Danke. Wie viel Euro wären es dann bei 217,20 Franken zum selben Kurs? Rechne selbst, ohne Werkzeug, "
                                "und sag mir in einem Satz auch nochmal das Wetter."},
]

TASKS = [
    {"id": "t01", "check": t01, "prompt": "Wie wird das Wetter morgen in Trier? Bitte in Fahrenheit."},
    {"id": "t02", "check": t02, "prompt": "Rechne mir 250 Schweizer Franken in Euro um."},
    {"id": "t03", "check": t03, "prompt": "Trag mir am 3. Februar 2027 um halb drei nachmittags einen Termin "
     "„Rücksprache Gutachten“ ein, Dauer eine Dreiviertelstunde."},
    {"id": "t04", "check": t04, "prompt": "Was ist 17 mal 23? Antworte kurz."},
    {"id": "t05", "check": t05, "prompt": "Wie ist das Wetter heute in Hamburg und in München? Grad Celsius bitte."},
    {"id": "t06", "check": t06, "messages": _T06_MSGS},
]
for t in TASKS:
    t["cat"] = "tools"
    t["tools"] = TOOLS
