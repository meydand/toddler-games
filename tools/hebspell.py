# Helpers for choosing what text to send to the TTS engine.
# Hila (edge-tts) misreads many pointed words, so we also try unpointed spellings.
import re, unicodedata

DAGESH, SHIN, SIN, HOLAM, SHURUK_DOT = "\u05BC", "\u05C1", "\u05C2", "\u05B9", "\u05BC"
SHVA, HPATAH, HSEGOL, HQAMATS = "\u05B0", "\u05B2", "\u05B1", "\u05B3"
PATAH, QAMATS, SEGOL, TSERE, HIRIQ, QUBUTS = "\u05B7", "\u05B8", "\u05B6", "\u05B5", "\u05B4", "\u05BB"
POINTS = re.compile("[\u0591-\u05C7]")
LETTER = re.compile("[\u05D0-\u05EA]")

def strip(s):
    return POINTS.sub("", s)

def clusters(word):
    out = []
    for ch in word:
        if LETTER.match(ch) or not out:
            out.append([ch, ""])
        else:
            out[-1][1] += ch
    return out

FULLV = (PATAH, QAMATS, SEGOL, TSERE, HIRIQ, HOLAM, QUBUTS, HPATAH, HSEGOL, HQAMATS)

def has_vowel(c):
    return (c[0] == "ו" and c[1] in (DAGESH, HOLAM)) or any(v in c[1] for v in FULLV)

def male_word(word, aggressive=False):
    """Plene spelling. aggressive=True also adds yod in closed syllables (colloquial: תיפסי, מיספר)."""
    cl = clusters(word)
    res = []
    for i, (c, m) in enumerate(cl):
        if not LETTER.match(c):
            res.append(c + strip(m)); continue
        nxt = cl[i + 1] if i + 1 < len(cl) else None
        s = c
        if c == "י" and HIRIQ in m and i > 0:
            s = "יי"
        elif c == "ו" and i > 0 and HOLAM not in m and m != DAGESH and any(v in m for v in (PATAH, QAMATS, SEGOL, TSERE, HIRIQ)):
            s = "וו"
        elif HIRIQ in m and nxt and LETTER.match(nxt[0]) and nxt[0] != "י" and (
                (i + 2 < len(cl) or has_vowel(nxt)) if aggressive
                else (has_vowel(nxt) and not (DAGESH in nxt[1] and nxt[0] not in "בכפ"))):
            s += "י"
        elif HOLAM in m and c != "ו" and not (nxt and nxt[0] == "ו"):
            s += "ו"
        elif QUBUTS in m:
            s += "ו"
        res.append(s)
    return "".join(res)

def male(s, aggressive=False):
    return re.sub(r"[\u05D0-\u05EA\u0591-\u05C7]+", lambda m: male_word(m.group(), aggressive), s)

# --- expected pronunciation (rough Israeli Hebrew) from pointed text ---
def ipa(s):
    out = []
    for w in re.findall(r"[\u05D0-\u05EA\u0591-\u05C7]+", s):
        cl = clusters(w)
        for i, (c, m) in enumerate(cl):
            last = i == len(cl) - 1
            d = DAGESH in m
            cons = {"א": "", "ב": "b" if d else "v", "ג": "g", "ד": "d", "ה": "h", "ז": "z", "ח": "x", "ט": "t",
                    "י": "j", "כ": "k" if d else "x", "ך": "x", "ל": "l", "מ": "m", "ם": "m", "נ": "n", "ן": "n",
                    "ס": "s", "ע": "", "פ": "p" if d else "f", "ף": "f", "צ": "ts", "ץ": "ts", "ק": "k", "ר": "r",
                    "ת": "t", "ש": "s" if SIN in m else "ʃ", "ו": "v"}.get(c, "")
            if c == "ו" and HOLAM in m and i > 0: cons = "o"; m = m.replace(HOLAM, "")
            elif c == "ו" and m == DAGESH and i > 0: cons = "u"; m = ""
            elif c == "ה" and last and not d: cons = ""
            elif c == "י" and not m and i > 0 and cl[i - 1][1] and any(v in cl[i - 1][1] for v in (HIRIQ, TSERE)): cons = ""
            v = ""
            if any(x in m for x in (PATAH, QAMATS, HPATAH, HQAMATS)): v = "a"
            elif any(x in m for x in (SEGOL, TSERE, HSEGOL)): v = "e"
            elif HIRIQ in m: v = "i"
            elif HOLAM in m: v = "o"
            elif QUBUTS in m: v = "u"
            if c in "חע" and last and v == "a": out.append("a" + cons)  # furtive patah
            else: out.append(cons + v)
    return "".join(out)

NORM = [("tʃ", "tʃ"), ("aɪ", "aj"), ("eɪ", "ej"), ("ɔɪ", "oj"), ("ts", "ts")]
MAP = {"ɛ": "e", "ə": "e", "ɪ": "i", "ʊ": "u", "ɔ": "o", "ʌ": "a", "ɐ": "a", "ɑ": "a", "æ": "a", "χ": "x",
       "ʁ": "r", "ɾ": "r", "ʀ": "r", "ɣ": "r", "ħ": "x", "ç": "x", "w": "v", "β": "v", "ɡ": "g", "ɲ": "n", "ŋ": "n"}

def norm(p):
    p = unicodedata.normalize("NFC", p)
    for a, b in NORM: p = p.replace(a, b)
    return "".join(MAP.get(ch, ch) for ch in p if ch not in " ːˈˌʔʰ'ʲ̃")

def dist(a, b):
    prev = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        cur = [i]
        for j, y in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (x != y)))
        prev = cur
    return prev[-1]
