"""Run 30 minutes before your slot (and before the Day-4 phone test).

    python preflight.py https://your-url.ngrok-free.dev
In Colab:  from preflight import run; run(public_url)

Checks: health, /demo page, /log is NOT exposed, the 5 demo inputs + 1 vague input, latency,
and whether any call fell back because the LLM API failed (rate limit / credits).
Exit code 0 = all good, 1 = something to fix.
"""
import sys
import time
import requests

H = {"ngrok-skip-browser-warning": "1"}
DEMO = [("ماء", ["من فضلك"], "ok"), ("ألم", ["رأس"], "ok"), ("حمام", [], "ok"),
        ("اتصل", ["ابني"], "ok"), ("تعب", [], "ok"), ("شيء", [], "unclear")]
SLOW_MS = 8000


def run(base: str, pause: float = 2.0) -> bool:
    base = base.rstrip("/")
    bad = []

    def check(name, ok, detail=""):
        print(("PASS " if ok else "FAIL ") + name + (f"  [{detail}]" if detail else ""))
        if not ok:
            bad.append(name)

    try:
        check("health", requests.get(f"{base}/health", headers=H, timeout=20).json().get("ok") is True)
        check("demo page (/demo)", requests.get(f"{base}/demo", headers=H, timeout=20).status_code == 200)
        check("/log not exposed", requests.get(f"{base}/log", headers=H, timeout=20).status_code == 404)
    except Exception as e:   # noqa: BLE001
        check("server reachable", False, str(e)[:80])
        return False

    lat, api_errors = [], 0
    for text, syms, expected in DEMO:
        try:
            r = requests.post(f"{base}/suggest", json={"text": text, "symbols": syms}, headers=H, timeout=60).json()
        except Exception as e:   # noqa: BLE001
            check(f"{text} {syms}", False, str(e)[:60]); continue
        if r.get("debug", "").startswith("llm error"):
            api_errors += 1
        lat.append(r.get("latency_ms", 0))
        out = r.get("suggestions") or r.get("clarify_options")
        check(f"{text} {syms} -> {r.get('status')}", r.get("status") == expected, f"{r.get('latency_ms')} ms | {out}")
        time.sleep(pause)

    check("no LLM API errors (credits / rate limit)", api_errors == 0, f"{api_errors} failed")
    if lat:
        lat_sorted = sorted(lat)
        check(f"latency under {SLOW_MS} ms", max(lat) < SLOW_MS,
              f"median {lat_sorted[len(lat)//2]} ms, max {max(lat)} ms")
    print("\nREADY" if not bad else f"\nNOT READY: {bad}")
    return not bad


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("usage: python preflight.py <base-url>")
    sys.exit(0 if run(sys.argv[1]) else 1)
