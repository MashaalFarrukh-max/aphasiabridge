"""Run the dev (31) and holdout (10) suites against a running backend and save CSVs for the evidence table.

    from run_eval import run_suite
    run_suite("http://localhost:8000", "dev",     "test_results_final.csv")
    run_suite("http://localhost:8000", "holdout", "holdout_results_final.csv")

The three scoring columns are left blank on purpose: fill them by hand (ideally an Arabic speaker).
"""
import time
import requests
import pandas as pd

# dev set: used while tuning the prompt  (text, symbols, intent, expected_status)
DEV = [
 ("ماء", ["من فضلك"], "wants water", "ok"), ("ألم", ["رأس"], "headache", "ok"),
 ("حمام", [], "needs bathroom", "ok"), ("اتصل", ["ابني"], "call my son", "ok"),
 ("تعب", [], "feels tired", "ok"), ("جوع", ["أكل"], "hungry, wants food", "ok"),
 ("برد", [], "feels cold", "ok"), ("حار", [], "feels hot", "ok"),
 ("دواء", ["الآن"], "wants medicine now", "ok"), ("نوم", [], "wants to sleep", "ok"),
 ("ألم", ["بطن"], "stomach pain", "ok"), ("ألم", ["ظهر"], "back pain", "ok"),
 ("ساعدني", [], "needs help", "ok"), ("شكرا", [], "thank you", "ok"),
 ("بيت", ["اذهب"], "wants to go home", "ok"), ("طبيب", [], "wants a doctor", "ok"),
 ("تلفاز", [], "wants the TV", "ok"), ("خروج", ["حديقة"], "wants to go to the garden", "ok"),
 ("ماما", ["أين"], "where is mom", "ok"), ("زوجتي", ["اتصل"], "call my wife", "ok"),
 ("قهوة", [], "wants coffee", "ok"), ("صلاة", [], "wants to pray", "ok"),
 ("اجلس", [], "wants to sit", "ok"), ("نافذة", ["افتح"], "open the window", "ok"),
 ("حزين", [], "feels sad", "ok"), ("سعيد", [], "feels happy", "ok"),
 ("شيء", [], "VAGUE", "unclear"), ("ذاك", [], "VAGUE", "unclear"),
 ("هناك", [], "VAGUE", "unclear"), ("أريد", [], "VAGUE", "unclear"), ("هو", [], "VAGUE", "unclear"),
]

# holdout: never used to tune the prompt
HOLDOUT = [
 ("مفتاح", ["أين"], "where is the key", "ok"), ("هاتف", ["أعطني"], "give me the phone", "ok"),
 ("ألم", ["قدم"], "foot pain", "ok"), ("خبز", [], "wants bread", "ok"),
 ("غضب", [], "feels angry", "ok"), ("أخي", ["اتصل"], "call my brother", "ok"),
 ("شاي", [], "wants tea", "ok"), ("نظارة", ["أعطني"], "give me my glasses", "ok"),
 ("ذلك", [], "VAGUE", "unclear"), ("هنا", [], "VAGUE", "unclear"),
]

# profile checks (names + casual politeness); judge these by eye
PROFILE_CASES = [
 ("اتصل", ["أحمد"], {"names": ["أحمد"], "politeness": "casual"}),
 ("اتصل", ["أحمد"], {"names": ["أحمد"], "politeness": "polite"}),
 ("اتصل", ["ابني"], {"names": ["أحمد", "سارة"], "politeness": "polite"}),
 ("ماء", [], {"names": [], "politeness": "casual"}),
]


def run_suite(base_url, suite="dev", out_csv=None, pause=3.0):
    tests = {"dev": DEV, "holdout": HOLDOUT}[suite]
    out_csv = out_csv or f"{suite}_results.csv"
    rows = []
    for i, (text, syms, intent, exp) in enumerate(tests, 1):
        try:
            r = requests.post(f"{base_url}/suggest", json={"text": text, "symbols": syms}, timeout=60).json()
        except Exception as e:
            r = {"status": "error", "suggestions": [], "clarify_options": [], "latency_ms": 0, "debug": str(e)[:80]}
        rows.append({
            "id": i, "input": " + ".join([text, *syms]), "expected_intent": intent,
            "expected_status": exp, "got_status": r.get("status", "error"),
            "suggestions": " | ".join(r.get("suggestions", [])) or " | ".join(r.get("clarify_options", [])),
            "latency_ms": r.get("latency_ms", 0), "debug": r.get("debug", ""),
            "correct_Y_N": "", "no_invented_facts_Y_N": "", "msa_quality_1to5": "",
        })
        print(f'{i}/{len(tests)} | {rows[-1]["input"]} -> {rows[-1]["got_status"]} | {rows[-1]["latency_ms"]} ms | {rows[-1]["debug"]}', flush=True)
        pd.DataFrame(rows).to_csv(out_csv, index=False, encoding="utf-8-sig")
        time.sleep(pause)
    df = pd.DataFrame(rows)
    ok_lat = df[df.debug == ""].latency_ms
    print(f"\n[{suite}] status matches expected: {(df.expected_status == df.got_status).sum()} of {len(df)}")
    print(f"[{suite}] API/fallback errors: {(df.debug != '').sum()}")
    print(f"[{suite}] latency ms (successful calls): mean {int(ok_lat.mean())} | median {int(ok_lat.median())} | p95 {int(ok_lat.quantile(.95))} | max {int(ok_lat.max())}")
    print(f"saved -> {out_csv}")
    return df


def run_profile_cases(base_url):
    for text, syms, prof in PROFILE_CASES:
        r = requests.post(f"{base_url}/suggest", json={"text": text, "symbols": syms, "profile": prof}, timeout=60).json()
        print(prof, "|", text, syms, "->", r["status"], r["suggestions"] or r["clarify_options"], "|", r.get("debug", ""))
