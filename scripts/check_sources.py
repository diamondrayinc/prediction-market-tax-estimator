#!/usr/bin/env python3
"""Refresh helper: fetch each official source in src/tax.json once (normal document fetch, descriptive UA; PDFs via pdftotext)
and confirm every quoted evidence string still appears. Prints PASS/FAIL per string. It never edits tax.json: a person
reads the pages, updates figures and the 'checked' date. No routine runs this.
Usage: python3 scripts/check_sources.py"""
import html, json, re, subprocess, sys, tempfile, time, urllib.request, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
UA = "Mozilla/5.0 (prediction-tax source check; support@liteflow.app)"

def text_of(raw):
    s = re.sub(r'<(script|style|svg)\b.*?</\1>', ' ', raw, flags=re.S | re.I)
    return html.unescape(re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', s)))

def load(src):
    req = urllib.request.Request(src["url"], headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=40) as r: body = r.read()
    except Exception as e:
        print(f"UNREADABLE {src['url']}: {e}"); return ""
    finally: time.sleep(1)
    if src.get("pdf"):
        with tempfile.NamedTemporaryFile(suffix=".pdf") as f:
            f.write(body); f.flush()
            out = subprocess.run(["pdftotext", "-layout", f.name, "-"], capture_output=True, text=True).stdout
        return re.sub(r"\s+", " ", out)
    return text_of(body.decode("utf-8", "ignore"))

def main():
    d = json.loads((ROOT / "src/tax.json").read_text())
    fails = 0
    for sid, src in d["sources"].items():
        t = load(src)
        for ev in src["evidence"]:
            ok = re.search(ev, t) is not None
            if not ok:  # one polite re-read
                time.sleep(5); t = load(src); ok = re.search(ev, t) is not None
            fails += not ok
            print(("PASS " if ok else "FAIL ") + sid + ": " + ev)
    print(f"{'ALL PASS' if not fails else str(fails) + ' FAILED'} (tax.json checked {d['checked']})")
    sys.exit(1 if fails else 0)

if __name__ == "__main__":
    main()
