# Renders tools/phrases.json to audio/<key>.mp3 with a natural Hebrew neural voice.
# Usage: node tools/phrases.js && python tools/gen_audio.py   (pip install edge-tts)
import asyncio, json, pathlib
import edge_tts

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "audio"
VOICE, RATE, PITCH = "he-IL-HilaNeural", "-12%", "+6Hz"

async def render(sem, key, text):
    dst = OUT / f"{key}.mp3"
    if dst.exists() and dst.stat().st_size > 0:
        return
    async with sem:
        for attempt in range(4):
            try:
                await edge_tts.Communicate(text, VOICE, rate=RATE, pitch=PITCH).save(str(dst))
                return
            except Exception as e:
                if attempt == 3:
                    print("FAILED", key, text, e)
                await asyncio.sleep(2 * (attempt + 1))

async def main():
    phrases = json.loads((ROOT / "tools" / "phrases.json").read_text(encoding="utf-8"))
    OUT.mkdir(exist_ok=True)
    for f in OUT.glob("*.mp3"):
        if f.stem not in phrases:
            f.unlink()
    sem = asyncio.Semaphore(8)
    await asyncio.gather(*(render(sem, k, t) for k, t in phrases.items()))
    done = sorted(f.stem for f in OUT.glob("*.mp3") if f.stat().st_size > 0)
    (OUT / "index.json").write_text(json.dumps(done), encoding="utf-8")
    print(len(done), "/", len(phrases), "clips")

asyncio.run(main())
