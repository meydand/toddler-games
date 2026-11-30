# Azure Speech synthesis (key in %USERPROFILE%\.toddler_speech_key, region eastus).
import os, pathlib, time, urllib.request, urllib.error
from xml.sax.saxutils import escape

VOICE = os.environ.get("AZURE_VOICE", "he-IL-Hila:DragonLatestNeural")
REGION = os.environ.get("AZURE_REGION", "eastus")
_KEY = None

def key():
    global _KEY
    if _KEY is None:
        _KEY = os.environ.get("AZURE_SPEECH_KEY") or pathlib.Path(os.environ["USERPROFILE"], ".toddler_speech_key").read_text().strip()
    return _KEY

def synth(text, path, voice=VOICE):
    ssml = (f"<speak version='1.0' xmlns='http://www.w3.org/2001/10/synthesis' xml:lang='he-IL'>"
            f"<voice name='{voice}'><lang xml:lang='he-IL'>{escape(text)}</lang></voice></speak>")
    for attempt in range(6):
        req = urllib.request.Request(f"https://{REGION}.tts.speech.microsoft.com/cognitiveservices/v1", ssml.encode(),
            {"Ocp-Apim-Subscription-Key": key(), "Content-Type": "application/ssml+xml",
             "X-Microsoft-OutputFormat": "audio-24khz-48kbitrate-mono-mp3", "User-Agent": "toddler-games"})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                data = r.read()
            if data:
                pathlib.Path(path).write_bytes(data); return True
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 502, 503): print("HTTP", e.code, text); return False
        except Exception:
            pass
        time.sleep(2 * (attempt + 1))
    print("FAILED", text); return False
