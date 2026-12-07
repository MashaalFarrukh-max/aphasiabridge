"""OPTIONAL second-pass faithfulness check (checklist Day 2, 'if time allows').

A second, cheap LLM call asks: does each suggestion add information that is not in the input?
Suggestions flagged 'yes' are dropped; if none survive, the result falls back to 'unclear'.

OFF by default so the frozen evidence runs stay valid. Turn on with env  FAITHFULNESS_CHECK=1
(read on every request, so you can flip it live in the notebook). Costs one extra call (~1-3 s).
This is a second model judging the first: it reduces invented facts, it does not guarantee zero.
If the checker itself fails, suggestions are kept (fail-open) and debug says so.
"""
import json
import re
import time

from google.genai import types

import engine
from normalize import normalize_ar

CHECK_PROMPT = """You are a strict checker for an Arabic assistive-communication tool.
You get INPUT fragments (what the user typed or tapped) and CANDIDATE sentences.
For each candidate decide: does it ADD information that is not in the input fragments?
Added information means new objects, people, places, reasons, times, amounts, feelings,
medical claims, or extra requests.
NOT added information: grammar (pronouns, verb forms, prepositions), the words "من فضلك" or other
politeness, and rephrasing the same meaning.
Output ONLY JSON: {"results":[{"i":0,"adds_info":true}, ...]} with one entry per candidate, in order.
No markdown, no explanation."""


def _parse(raw: str) -> dict:
    raw = re.sub(r"^```(?:json)?|```$", "", raw.strip(), flags=re.M).strip()
    return json.loads(raw[raw.find("{"): raw.rfind("}") + 1])


def check(clean_input: str, suggestions: list) -> list:
    """Return a list of booleans (True = the sentence adds information) for each suggestion."""
    cand = "\n".join(f"{i}: {s}" for i, s in enumerate(suggestions))
    msg = f"INPUT: {clean_input}\nCANDIDATES:\n{cand}"
    last = None
    for attempt in range(2):
        try:
            r = engine._client.models.generate_content(
                model=engine.MODEL,
                contents=msg,
                config=types.GenerateContentConfig(
                    system_instruction=CHECK_PROMPT,
                    response_mime_type="application/json",
                    temperature=0,
                ),
            )
            items = _parse(r.text)["results"]
            by_i = {int(x["i"]): bool(x["adds_info"]) for x in items}
            if set(by_i) != set(range(len(suggestions))):
                raise ValueError("checker returned wrong number of results")
            return [by_i[i] for i in range(len(suggestions))]
        except Exception as e:   # noqa: BLE001
            last = e
            time.sleep(1)
    raise last


def apply(result: dict, text: str, symbols: list) -> dict:
    """Filter result['suggestions'] in place and return it."""
    if result.get("status") != "ok" or not result.get("suggestions"):
        return result
    t0 = time.time()
    clean = normalize_ar(" ".join([text, *symbols]))
    try:
        flags = check(clean, result["suggestions"])
        kept = [s for s, adds in zip(result["suggestions"], flags) if not adds]
        if kept:
            result["suggestions"] = kept
        else:
            result.update(status="unclear", suggestions=[],
                          clarify_options=list(engine.DEFAULT_CLARIFY),
                          debug="faithfulness: all suggestions rejected")
    except Exception as e:   # noqa: BLE001
        result["debug"] = f"faithfulness check skipped: {type(e).__name__}"
    result["latency_ms"] = int(result.get("latency_ms", 0) + (time.time() - t0) * 1000)
    return result
