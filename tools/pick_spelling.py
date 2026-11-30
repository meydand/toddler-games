# Builds tools/tts_text.json: what text to actually send to the voice for each phrase key.
# Hebrew TTS misreads many pointed (niqqud) words, e.g. תִּפְסִי -> "tefsi", טַוָּס -> "teves".
# For every unique word we render several spellings, transcribe each with a phoneme recognizer,
# score against the expected pronunciation, and keep the best. Phrases are rebuilt word by word.
# Usage: node tools/phrases.js && python tools/pick_spelling.py && python tools/gen_audio.py
# Deps: pip install torch transformers librosa
import hashlib, json, pathlib, re, sys, warnings
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import hebspell as h, azure_tts

warnings.filterwarnings("ignore")
ROOT = pathlib.Path(__file__).resolve().parent
CACHE = ROOT / ".tts_cache" / re.sub(r"\W", "_", azure_tts.VOICE)
WORD = re.compile(r"[\u05D0-\u05EA\u0591-\u05C7\u05F3]+")
MANUAL = json.loads((ROOT / "tts_manual.json").read_text(encoding="utf-8"))

def variants(w):
    if w in MANUAL:
        return {"x": MANUAL[w]}
    base = h.strip(w)
    v = {"n": w, "m": h.male(w), "y": h.male(w, True), "p": base}
    if len(base) == 1:  # a bare letter sound like בַּ: plain "ב" would be read as the letter name
        v = {"n": w, "nh": w + "ה", "ph": base + "ה", "pa": base + "א"}
    out, seen = {}, set()
    for k, s in v.items():
        if s not in seen:
            seen.add(s); out[k] = s
    return out

def cpath(text):
    return CACHE / f"{hashlib.md5(text.encode()).hexdigest()}.mp3"

def render_all(texts):
    todo = [t for t in set(texts) if not (cpath(t).exists() and cpath(t).stat().st_size)]
    with ThreadPoolExecutor(6) as ex:
        list(ex.map(lambda t: azure_tts.synth(t, cpath(t)), todo))

class Ear:
    def __init__(self):
        import torch, librosa
        from transformers import Wav2Vec2FeatureExtractor, Wav2Vec2CTCTokenizer, AutoModelForCTC
        M = "facebook/wav2vec2-xlsr-53-espeak-cv-ft"
        self.torch, self.librosa = torch, librosa
        self.fe, self.tok = Wav2Vec2FeatureExtractor.from_pretrained(M), Wav2Vec2CTCTokenizer.from_pretrained(M)
        self.model = AutoModelForCTC.from_pretrained(M).eval()
        self.memo_path = CACHE / "ipa.json"
        self.memo = json.loads(self.memo_path.read_text(encoding="utf-8")) if self.memo_path.exists() else {}

    def __call__(self, text):
        p = cpath(text)
        if p.name not in self.memo:
            if not p.exists(): return None
            a, _ = self.librosa.load(str(p), sr=16000)
            with self.torch.no_grad():
                ids = self.model(self.fe(a, sampling_rate=16000, return_tensors="pt").input_values).logits.argmax(-1)
            self.memo[p.name] = self.tok.batch_decode(ids)[0]
        return h.norm(self.memo[p.name])

    def save(self):
        self.memo_path.write_text(json.dumps(self.memo, ensure_ascii=False), encoding="utf-8")

def score(want, got):
    return h.dist(want, got) / max(1, len(want))

# Hila Dragon reads unpointed/plene text better than niqqud, so prefer it on ties
BIAS = {"x": -1, "y": 0, "m": 0.01, "p": 0.03, "n": 0.05, "nh": 0.05, "ph": 0.02, "pa": 0.02}

def main():
    phrases = json.loads((ROOT / "phrases.json").read_text(encoding="utf-8"))
    CACHE.mkdir(parents=True, exist_ok=True)
    words = sorted({w for t in phrases.values() for w in WORD.findall(t)})
    plan = {w: variants(w) for w in words}
    print(len(words), "unique words,", sum(map(len, plan.values())), "variants", flush=True)
    render_all([s for vs in plan.values() for s in vs.values()])

    ear = Ear()
    best, log = {}, []
    for w, vs in plan.items():
        want = h.ipa(w if "x" not in vs else w)
        sc = {n: score(want, g) for n, s in vs.items() if (g := ear(s)) is not None}
        b = min(sc, key=lambda n: sc[n] + BIAS[n]) if sc else "n"
        best[w] = vs.get(b, w)
        if b != "y": log.append(f"{w} -> {best[w]}  ({', '.join(f'{n}:{sc[n]:.2f}' for n in sc)})")
    ear.save()
    (CACHE / "word_choices.txt").write_text("\n".join(log), encoding="utf-8")

    chosen = {k: WORD.sub(lambda m: best.get(m.group(), m.group()), t) for k, t in phrases.items()}
    (ROOT / "tts_text.json").write_text(json.dumps(chosen, ensure_ascii=False, indent=0), encoding="utf-8")
    print(len(log), "words respelled; see .tts_cache/word_choices.txt", flush=True)

    # validation: whole-phrase score, pointed original vs rebuilt text
    render_all(list(chosen.values()) + list(phrases.values()))
    old = new = 0
    for k, t in phrases.items():
        want = h.ipa(t)
        old += score(want, ear(t) or ""); new += score(want, ear(chosen[k]) or "")
    ear.save()
    print(f"mean phrase error: niqqud {old/len(phrases):.3f} -> chosen {new/len(phrases):.3f}")

main()
