"""Speech-to-text for AphasiaBridge: audio in -> plain Arabic text out.

Uses the same Gemini client as engine.py (audio input), but with its OWN prompt. engine.py's
prompt and model are not touched. Audio is processed in memory only and never stored or logged.

The transcript is NOT sent to /suggest automatically: the client puts it in the text box so the
user can check and edit it first (speech from people with aphasia is often misrecognised).
"""
import time

from google.genai import types

import engine

STT_MODEL = engine.MODEL
MAX_BYTES = 8 * 1024 * 1024           # ~4 min of 16 kHz mono WAV; the demo UI caps recordings at 15 s
ALLOWED_MIME = {"audio/wav", "audio/x-wav", "audio/mpeg", "audio/mp3", "audio/ogg",
                "audio/flac", "audio/aac", "audio/aiff"}

STT_PROMPT = """Transcribe the Arabic speech in this audio, word for word.
The speaker may have aphasia: speech can be halting, with single words, long pauses, repeated attempts or partial words.
RULES
1. Write only the words that were actually said, in Arabic script, without diacritics.
2. Do NOT complete sentences, correct grammar, fix word choice, translate, or add words that were not said.
3. If a word is unintelligible, skip it. Do not guess.
4. If there is no intelligible speech, output nothing.
5. Output plain text only: no quotes, no labels, no explanation, no timestamps."""


def transcribe(audio: bytes, mime: str) -> dict:
    t0 = time.time()
    text, debug = "", ""
    last = None
    for attempt in range(2):
        try:
            r = engine._client.models.generate_content(
                model=STT_MODEL,
                contents=[types.Part.from_bytes(data=audio, mime_type=mime),
                          "Transcribe this audio."],
                config=types.GenerateContentConfig(system_instruction=STT_PROMPT, temperature=0),
            )
            text = " ".join((r.text or "").split())
            last = None
            break
        except Exception as e:   # noqa: BLE001
            last = e
            if attempt == 0:
                time.sleep(1)
    if last is not None:
        debug = f"stt error: {type(last).__name__}: {str(last)[:100]}"
    return {"text": text, "latency_ms": int((time.time() - t0) * 1000), "debug": debug}
