import csv
import os
import threading
import time
from pathlib import Path
from typing import List, Literal

from fastapi import FastAPI, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

import engine
import faithfulness
import stt

app = FastAPI(title="AphasiaBridge API")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

_csv_lock = threading.Lock()


class Profile(BaseModel):
    names: List[str] = Field(default_factory=list)
    politeness: str = "polite"


class SuggestRequest(BaseModel):
    text: str = ""
    symbols: List[str] = Field(default_factory=list)
    profile: Profile = Field(default_factory=Profile)


class SuggestResponse(BaseModel):
    status: Literal["ok", "unclear"]
    suggestions: List[str] = []
    clarify_options: List[str] = []
    latency_ms: int = 0
    debug: str = ""   # non-empty => a fallback happened (e.g. "llm error: ..."); UI can show "try again"


class TranscribeResponse(BaseModel):
    text: str = ""
    latency_ms: int = 0
    debug: str = ""   # non-empty => STT failed; UI can show "try again"


def _log_latency(result: dict) -> None:
    """Optional: set env LATENCY_CSV=/path/latency.csv. Stores timing and status ONLY, never the user's text."""
    path = os.environ.get("LATENCY_CSV")
    if not path:
        return
    with _csv_lock:
        new = not os.path.exists(path)
        with open(path, "a", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            if new:
                w.writerow(["timestamp", "status", "n_suggestions", "latency_ms", "debug"])
            w.writerow([time.strftime("%Y-%m-%d %H:%M:%S"), result["status"],
                        len(result["suggestions"]), result["latency_ms"], result["debug"]])


@app.get("/health")
def health():
    return {"ok": True}


@app.post("/suggest", response_model=SuggestResponse)
def suggest(req: SuggestRequest):
    result = engine.suggest_logic(req.text, req.symbols, req.profile.model_dump())
    if os.environ.get("FAITHFULNESS_CHECK") == "1":      # optional second-pass check, off by default
        result = faithfulness.apply(result, req.text, req.symbols)
    _log_latency(result)
    return result


@app.post("/transcribe", response_model=TranscribeResponse)
async def transcribe(request: Request):
    """Raw audio bytes in the body (Content-Type: audio/wav etc.) -> {"text": ...}. Audio is never stored."""
    mime = request.headers.get("content-type", "").split(";")[0].strip().lower()
    if mime not in stt.ALLOWED_MIME:
        raise HTTPException(415, "send audio/wav (or mp3, ogg, flac, aac, aiff)")
    data = await request.body()
    if len(data) > stt.MAX_BYTES:
        raise HTTPException(413, "audio too large")
    if not data:
        return {"text": "", "latency_ms": 0, "debug": "empty audio"}
    return await run_in_threadpool(stt.transcribe, data, mime)


@app.get("/demo", include_in_schema=False)
def demo():
    """Minimal phone-friendly page: type/tap -> suggestions -> edit/approve -> Speak."""
    return FileResponse(Path(__file__).with_name("demo.html"))

# NOTE: deliberately NO public /log endpoint. Inputs live only in the in-memory engine.LOG
# (read it inside the notebook) and vanish on restart.
