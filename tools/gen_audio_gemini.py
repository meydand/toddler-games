# Renders tools/phrases.json with Gemini TTS (expressive, teacher-like voice) into audio_gemini/,
# resumable across runs (free-tier daily limits). When every clip exists it replaces audio/.
# Usage: set GEMINI_API_KEY=...  &&  node tools/phrases.js && python tools/gen_audio_gemini.py
# Deps: pip install lameenc
import base64, json, os, pathlib, shutil, sys, time, urllib.request, urllib.error
import lameenc

ROOT = pathlib.Path(__file__).resolve().parent.parent
STAGE, OUT = ROOT / "audio_gemini", ROOT / "audio"
MODEL = os.environ.get("GEMINI_TTS_MODEL", "gemini-2.5-flash-preview-tts")
VOICE = os.environ.get("GEMINI_VOICE", "Leda")
STYLE = ("Say in Hebrew, like a warm, cheerful kindergarten teacher talking slowly and clearly "
         "to a happy 3-year-old girl, smiling and playful: ")
KEY = os.environ.get("GEMINI_API_KEY") or sys.exit("Set GEMINI_API_KEY")
URL = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent"

def tts(text):
    body = {"contents": [{"parts": [{"text": STYLE + text}]}],
            "generationConfig": {"responseModalities": ["AUDIO"],
                                 "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": VOICE}}}}}
    req = urllib.request.Request(URL, json.dumps(body).encode(), {"Content-Type": "application/json", "x-goog-api-key": KEY})
    with urllib.request.urlopen(req, timeout=120) as r:
        part = json.load(r)["candidates"][0]["content"]["parts"][0]["inlineData"]
    return base64.b64decode(part["data"])  # 16-bit mono PCM, 24 kHz

def to_mp3(pcm):
    enc = lameenc.Encoder()
    enc.set_bit_rate(48); enc.set_in_sample_rate(24000); enc.set_channels(1); enc.set_quality(2)
    return enc.encode(pcm) + enc.flush()

def main():
    phrases = json.loads((ROOT / "tools" / "phrases.json").read_text(encoding="utf-8"))
    STAGE.mkdir(exist_ok=True)
    todo = [(k, t) for k, t in phrases.items() if not (STAGE / f"{k}.mp3").exists()]
    print(len(phrases) - len(todo), "/", len(phrases), "already done")
    for i, (k, t) in enumerate(todo):
        for attempt in range(6):
            try:
                (STAGE / f"{k}.mp3").write_bytes(to_mp3(tts(t)))
                break
            except urllib.error.HTTPError as e:
                msg = e.read().decode(errors="ignore")
                if e.code == 429 and "PerDay" in msg:
                    sys.exit(f"Daily quota reached after {i} new clips. Re-run tomorrow to continue.")
                if e.code in (429, 500, 503):
                    time.sleep(min(60, 7 * (attempt + 1))); continue
                sys.exit(f"HTTP {e.code}: {msg[:300]}")
            except Exception as e:
                time.sleep(5)
        if i % 25 == 0:
            print(i, "/", len(todo), t)
    missing = [k for k in phrases if not (STAGE / f"{k}.mp3").exists()]
    if missing:
        sys.exit(f"{len(missing)} clips still missing; re-run to continue.")
    for f in OUT.glob("*.mp3"):
        f.unlink()
    for k in phrases:
        shutil.copy(STAGE / f"{k}.mp3", OUT / f"{k}.mp3")
    (OUT / "index.json").write_text(json.dumps(sorted(phrases)), encoding="utf-8")
    print("All", len(phrases), "Gemini clips installed into audio/")

main()
