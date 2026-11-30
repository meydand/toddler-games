# Renders tools/phrases.json to audio/<key>.mp3 with Azure Speech (he-IL-Hila:DragonLatestNeural).
# Text sent to the voice comes from tools/tts_text.json (pick_spelling.py), keys stay from the game text.
# Usage: node tools/phrases.js && python tools/pick_spelling.py && python tools/gen_audio.py
import hashlib, json, pathlib, re, shutil, sys
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import azure_tts

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "audio"
CACHE = ROOT / "tools" / ".tts_cache" / re.sub(r"\W", "_", azure_tts.VOICE)
# remembers voice+text each clip was rendered from, so changes get re-rendered
SPOKEN_FILE = ROOT / "tools" / "spoken.json"
SPOKEN = json.loads(SPOKEN_FILE.read_text(encoding="utf-8")) if SPOKEN_FILE.exists() else {}

def render(key, text):
    dst, tag = OUT / f"{key}.mp3", f"{azure_tts.VOICE}|{text}"
    if dst.exists() and dst.stat().st_size > 0 and SPOKEN.get(key) == tag:
        return
    cached = CACHE / f"{hashlib.md5(text.encode()).hexdigest()}.mp3"  # already rendered by pick_spelling.py
    if cached.exists() and cached.stat().st_size > 0:
        shutil.copy(cached, dst); SPOKEN[key] = tag
    elif azure_tts.synth(text, dst):
        SPOKEN[key] = tag

def main():
    phrases = json.loads((ROOT / "tools" / "phrases.json").read_text(encoding="utf-8"))
    tts = ROOT / "tools" / "tts_text.json"
    spoken_as = json.loads(tts.read_text(encoding="utf-8")) if tts.exists() else {}
    OUT.mkdir(exist_ok=True)
    for f in OUT.glob("*.mp3"):
        if f.stem not in phrases:
            f.unlink()
    with ThreadPoolExecutor(6) as ex:
        list(ex.map(lambda kv: render(kv[0], spoken_as.get(kv[0], kv[1])), phrases.items()))
    SPOKEN_FILE.write_text(json.dumps(SPOKEN, ensure_ascii=False, indent=0), encoding="utf-8")
    done = sorted(f.stem for f in OUT.glob("*.mp3") if f.stat().st_size > 0)
    (OUT / "index.json").write_text(json.dumps(done), encoding="utf-8")
    print(len(done), "/", len(phrases), "clips")

main()
