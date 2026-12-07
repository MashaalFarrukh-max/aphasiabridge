"""Day 4: verify B's submission artifacts the way a juror would meet them (no cookies, no login).

    python check_submission.py --video "https://..." --deck deck.pdf          # local PDF
    python check_submission.py --video "https://..." --deck "https://...pdf"  # PDF link

Still do by hand: open the video link in an incognito window on a phone, and confirm the email arrived.
"""
import argparse
import io
import sys
import requests

LOGIN_HINTS = ("accounts.google.com", "login", "signin", "sign-in", "auth")


def check_video(url):
    ok = True
    try:
        r = requests.get(url, timeout=30, allow_redirects=True, stream=True,
                         headers={"User-Agent": "Mozilla/5.0"})
    except Exception as e:   # noqa: BLE001
        print("FAIL video: cannot reach", e); return False
    print(f"video: HTTP {r.status_code}, final URL {r.url}")
    if r.status_code != 200:
        ok = False; print("FAIL video: not HTTP 200")
    if any(h in r.url.lower() for h in LOGIN_HINTS):
        ok = False; print("FAIL video: redirected to a login page -> link is NOT public. Set sharing to 'Anyone with the link'.")
    ctype = r.headers.get("content-type", "")
    print("content-type:", ctype)
    if ok:
        print("PASS video link opens without login (still confirm in incognito + playback)")
    return ok


def check_deck(src):
    from pypdf import PdfReader
    try:
        if src.startswith("http"):
            r = requests.get(src, timeout=60, headers={"User-Agent": "Mozilla/5.0"})
            if r.status_code != 200:
                print(f"FAIL deck: HTTP {r.status_code}"); return False
            data = io.BytesIO(r.content)
        else:
            data = open(src, "rb")
        pdf = PdfReader(data)
        n = len(pdf.pages)
        first = (pdf.pages[0].extract_text() or "").strip()[:80].replace("\n", " ")
        print(f"deck: {n} pages | page 1 text: {first!r}")
        if n == 0:
            print("FAIL deck: no pages"); return False
        if not first:
            print("WARN deck: page 1 has no text layer (images only?) - open it visually")
        print("PASS deck opens")
        return True
    except Exception as e:   # noqa: BLE001
        print("FAIL deck:", type(e).__name__, str(e)[:100]); return False


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--video"); ap.add_argument("--deck")
    a = ap.parse_args()
    results = []
    if a.video: results.append(check_video(a.video))
    if a.deck: results.append(check_deck(a.deck))
    if not results: sys.exit("give --video and/or --deck")
    sys.exit(0 if all(results) else 1)
