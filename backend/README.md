# AphasiaBridge backend

FastAPI service that turns Arabic fragments / symbol labels into 1–3 short Modern Standard Arabic suggestions,
or asks a simple clarifying question when the input is too vague.

## Pipeline
input (text + symbols) → Arabic normalization (`normalize.py`) → LLM (`engine.py`, Gemini) → rule-based verifier → suggestions → *user approval (client)* → TTS (client)

## API
`POST /suggest`
```json
{"text": "...", "symbols": ["..."], "profile": {"names": [], "politeness": "polite"}}
```
→
```json
{"status": "ok" | "unclear", "suggestions": ["..."], "clarify_options": ["..."], "latency_ms": 0, "debug": ""}
```
`debug` is non-empty when a fallback happened (e.g. `llm error: ...`): the client should show "try again" rather than "I didn't understand".
`POST /transcribe` (speech to text): send raw audio bytes as the body with `Content-Type: audio/wav` (also mp3/ogg/flac/aac/aiff, max 8 MB) →
```json
{"text": "...", "latency_ms": 0, "debug": ""}
```
`debug` starting with `stt error` means transcription failed (show "try again"). Audio is processed in memory and never stored.
`GET /health` → `{"ok": true}`

## Run locally
```bash
pip install -r requirements.txt
export LLM_API_KEY=...        # never commit this
uvicorn main:app --port 8000
```
## Tests
```bash
pip install -r requirements-dev.txt
pytest -q                      # offline tests, no API key or network needed
```
## Docker
```bash
docker build -t aphasiabridge .
docker run -p 8000:8000 -e LLM_API_KEY=... aphasiabridge
```
On Render / Railway / Fly.io: deploy this folder with the Dockerfile and set `LLM_API_KEY` as a secret.

## Verifier (what it does and does not do)
Enforces: valid JSON, ≤10 words per suggestion, ≤3 suggestions, Arabic letters only (no digits/Latin/URLs/emoji),
a short banned list (diagnosis and dose terms), clarify options only from a fixed menu.
Does **not** check meaning: "no invented facts" is enforced by the prompt, not guaranteed by code.

## Speech to text
`stt.py` sends the audio to Gemini (same client and model as `engine.py`, separate transcription prompt that forbids completing or correcting words). The `/demo` mic button records up to 15 s, converts to 16 kHz mono WAV in the browser, calls `/transcribe`, and puts the result in the text box. The transcript is **not** auto-submitted: the user checks/edits it, then taps *اقترح جملة*. The mic needs HTTPS (ngrok/Render/Fly are fine). Not yet evaluated on aphasic speech: measure it before claiming accuracy.

## Extras
- **`/demo`** – phone-friendly page (type/tap → suggestions → edit → *Speak*). Open `<public-url>/demo` on a phone for the end-to-end test. Uses the browser's `ar-SA` voice; check your phone has an Arabic voice installed.
- **Faithfulness check (optional, off by default):** `FAITHFULNESS_CHECK=1` enables a second LLM call that drops suggestions adding information not in the input (`faithfulness.py`). Turn it on only for a separate evidence run; the frozen results were measured with it off.
- **Latency CSV:** set `LATENCY_CSV=latency.csv` to log timing/status per request (never the user's text).
- **`preflight.py <url>`** – run 30 min before your slot. **`check_submission.py`** – verify video link and deck PDF.
- **Deploy:** `render.yaml`, `fly.toml` (untested here – run `preflight.py` on the new URL). Set `LLM_API_KEY` as a platform secret. `push_to_github.sh <repo-url>` copies this folder to `<repo>/backend/` after a secret scan; CI runs `pytest` on every push.
- **`docs/`** – Slide 4 and Slide 9 diagrams as SVG.

## Privacy
No database. Requests are kept only in an in-memory list (`engine.LOG`) for evaluation and vanish on restart; there is no public log endpoint.
The API key lives server-side (Colab Secrets / platform secret). Fragments and profile names are sent to the LLM provider to generate suggestions.

## Status
`engine.py` (prompt, model, verifier) is **frozen**: do not edit after the evidence runs. MSA only; no real-user trials yet.
