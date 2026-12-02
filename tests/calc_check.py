#!/usr/bin/env python3
"""Headless Chrome check of the estimator and CSV loader: window.PT_compute/PT_summary equal src/calc.py across many scenarios;
the CSV parser and column sums equal the Python mirror on varied files; the server-rendered default equals the JS render;
UI flows (typing, treatment switch, CSV load via the file input) match Python; no console errors, no requests to other hosts
(and no request at all while a CSV is loaded), no cookies or storage written.
Usage: python3 tests/calc_check.py [base_url]  (default http://127.0.0.1:8798)"""
import itertools, json, os, sys, tempfile
from urllib.parse import urlparse
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import calc as C
from playwright.sync_api import sync_playwright

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8798").rstrip("/")
host = urlparse(BASE).netloc
from content import CHECKED_TXT  # single source of truth (src/content.py)
fails = []
def norm(x): return json.loads(json.dumps(x))

def scenarios():
    out = []
    for st, other, (g, l), fee, tr, item in itertools.product(list(C.S), ["0", "45000", "120000", "700000"], [("5000", "2000"), ("2000", "9000"), ("250000", "40000"), ("0", "0"), ("12000", "12000")],
                                                          ["", "150"], list(C.TREAT), ["", "40000"]):
        out.append(dict(C.DEFAULTS, status=st, other=other, gains=g, losses=l, fees=fee, treatment=tr, itemized=item, stateRate="4.5", paid="300"))
    out += [dict(C.DEFAULTS, other=""), dict(C.DEFAULTS, other="abc", gains="-5", losses="1,234.56"), dict(C.DEFAULTS, stateRate="35"), dict(C.DEFAULTS, status="bogus", treatment="bogus"),
            dict(C.DEFAULTS, gains="$1,000,000", losses="0.01", treatment="s1256", status="mfj", other="900000"), dict(C.DEFAULTS, paid="99999")]
    return out

CSVS = {
    "basic.csv": "date,market,realized_pnl,fees\n2026-03-02,Example A,125.00,1.20\n2026-03-09,Example B,-40.00,0.80\n2026-04-15,Example C,(15.50),0.35\n",
    "quoted.csv": '\ufeffTicker,"Market, title",Profit,Fee\r\nA,"Will it ""rain""?, NYC","$1,250.40",$2.10\r\nB,"x\ny",-$300,\r\nC,z,n/a,1\r\n\r\n',
    "nofee.csv": "id,PnL\n1,10\n2,-2.5\n3,\n4,0\n5,.75",
    "empty.csv": "only,headers\n",
}

with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
    ctx = b.new_context(); pg = ctx.new_page()
    errs, foreign, reqs = [], [], []
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda ex: errs.append(str(ex)))
    pg.on("request", lambda r: (reqs.append(r.url), foreign.append(r.url) if urlparse(r.url).netloc != host else None))
    def wait_text(sel, needle, ms=10000):
        # Python-side polling: the live CSP forbids eval, which page.wait_for_function(string) needs.
        for _ in range(ms // 100):
            t = pg.text_content(sel) or ""
            if t and needle in t: return
            pg.wait_for_timeout(100)
        fails.append(f"timed out waiting for {sel} to contain {needle!r}")
    def out():
        return {k: pg.text_content(f"#{k}") for k in ("o-fed", "o-state", "o-total", "o-remaining", "o-ti", "o-tax", "o-treat", "o-summary")} | {"notes": pg.eval_on_selector_all("#o-notes li", "ls => ls.map(l => l.textContent)")}
    def want(r):
        m = C.money
        return {"o-fed": m(r["fed"]), "o-state": m(r["state"]), "o-total": m(r["total"]), "o-remaining": m(r["remaining"]), "o-ti": f"{m(r['ti0'])} / {m(r['ti1'])}",
                "o-tax": f"{m(r['tax0'])} / {m(r['tax1'])}", "o-treat": r["treatment"], "o-summary": C.summary(r, CHECKED_TXT), "notes": r["notes"]}

    pg.goto(BASE + "/", wait_until="domcontentloaded")
    server = out()
    pg.wait_for_selector("[data-calc][data-ready='1']")
    if out() != server: fails.append("server-rendered estimate differs from JS render")
    if server != want(C.compute(C.DEFAULTS)): fails.append("server render differs from Python defaults")
    n = 0
    for s in scenarios():
        js = pg.evaluate("s => window.PT_compute(s)", s); py = C.compute(s)
        if norm(js) != norm(py): fails.append(f"JS != Python for {s}: {js} vs {py}"); break
        if pg.evaluate("r => window.PT_summary(r)", js) != C.summary(py, CHECKED_TXT): fails.append(f"summary differs for {s}"); break
        n += 1
    for v in (0, 5, 1234.5, -20.004, 99999.999, 0.005, None):
        if pg.evaluate("v => window.PT_money(v)", v) != C.money(v): fails.append(f"money({v}) differs")
    for name, text in CSVS.items():
        rows_js = pg.evaluate("t => window.PT_parseCSV(t)", text); rows_py = C.parse_csv(text)
        if rows_js != rows_py: fails.append(f"CSV parse differs for {name}: {rows_js} vs {rows_py}"); continue
        if len(rows_py) >= 1:
            gj = pg.evaluate("h => window.PT_guess(h)", rows_py[0]); gp = list(C.guess(rows_py[0]))
            if gj != gp: fails.append(f"guess differs for {name}: {gj} vs {gp}")
            for col, fee in [tuple(gp), (0, -1), (len(rows_py[0]) - 1, 0)]:
                sj = pg.evaluate("([r,c,f]) => window.PT_sumCSV(r,c,f)", [rows_py, col, fee]); sp = C.sum_csv(rows_py, col, fee)
                if norm(sj) != norm(sp): fails.append(f"CSV sum differs for {name} col {col}/{fee}: {sj} vs {sp}")
    if C.sum_csv(C.parse_csv(CSVS["basic.csv"]), 2, 3) != {"gains": 125.0, "losses": 55.5, "fees": 2.35, "used": 3, "skipped": 0}: fails.append("basic CSV totals wrong")
    q = C.sum_csv(C.parse_csv(CSVS["quoted.csv"]), 2, 3)
    if (q["gains"], q["losses"], q["fees"], q["used"], q["skipped"]) != (1250.4, 300.0, 2.1, 2, 1): fails.append(f"quoted CSV totals wrong: {q}")

    # UI flow 1: type values, switch treatments
    pg.select_option("#t-status", "mfj"); pg.fill("#t-other", "150000"); pg.fill("#t-itemized", "35000"); pg.fill("#t-gains", "20000"); pg.fill("#t-losses", "18000")
    pg.fill("#t-fees", "250"); pg.fill("#t-state", "5"); pg.fill("#t-paid", "1000")
    for tr in C.TREAT:
        pg.select_option("#t-treatment", tr)
        s = {"status": "mfj", "other": "150000", "itemized": "35000", "gains": "20000", "losses": "18000", "fees": "250", "treatment": tr, "stateRate": "5", "paid": "1000"}
        if out() != want(C.compute(s)): fails.append(f"UI != Python for {tr}: {out()['o-fed']} vs {C.money(C.compute(s)['fed'])}")
    # UI flow 2: CSV via the file input; no request may happen while the file is read
    tmp = tempfile.mkdtemp(); fp = os.path.join(tmp, "statement.csv"); open(fp, "w", encoding="utf-8", newline="").write(CSVS["quoted.csv"])
    pg.click("details.csv summary")
    before = len(reqs)
    pg.set_input_files("#csv-file", fp)
    wait_text("#csv-status", "")
    if len(reqs) != before: fails.append(f"network request during CSV load: {reqs[before:]}")
    if (pg.input_value("#t-gains"), pg.input_value("#t-losses"), pg.input_value("#t-fees")) != ("1250.4", "300", "2.1"): fails.append(f"CSV didn't fill totals: {pg.input_value('#t-gains')}, {pg.input_value('#t-losses')}, {pg.input_value('#t-fees')}")
    if pg.is_hidden("#csv-map") or pg.input_value("#csv-col") != "2" or pg.input_value("#csv-fee") != "3": fails.append("CSV column mapping not shown/guessed")
    s = {"status": "mfj", "other": "150000", "itemized": "35000", "gains": "1250.4", "losses": "300", "fees": "2.1", "treatment": "s1256", "stateRate": "5", "paid": "1000"}
    if out() != want(C.compute(s)): fails.append("UI after CSV != Python")
    pg.select_option("#csv-fee", "-1")
    if pg.input_value("#t-fees") != "": fails.append("fee column (none) didn't clear fees")
    # empty CSV
    fp2 = os.path.join(tmp, "empty.csv"); open(fp2, "w").write(CSVS["empty.csv"]); pg.set_input_files("#csv-file", fp2)
    wait_text("#csv-status", "No data rows")
    if len(reqs) != before: fails.append(f"network request during CSV load: {reqs[before:]}")

    # Presets: JS equals Python, including fallbacks
    HDRS = {"kalshi_like": ["Market", "PnL with fees", "PnL without fees", "Fees paid"], "kalshi_without_only": ["id", "PnL without fees", "Trading fee"], "no_match": ["date", "net result", "fee"],
            "empty": [], "plain": ["a", "b"]}
    for hname, hdr in HDRS.items():
        for key in list(C.D["csvPresets"]) + ["bogus", "auto", "__proto__"]:
            pj = pg.evaluate("([h,k]) => window.PT_preset(h,k)", [hdr, key]); ppy = list(C.preset(hdr, key))
            if pj != ppy: fails.append(f"preset differs for {hname}/{key}: {pj} vs {ppy}")
    if list(C.preset(HDRS["kalshi_like"], "kalshi_with_fees")) != [1, -1, True]: fails.append("kalshi_with_fees preset should pick PnL with fees and no fee column")
    if list(C.preset(HDRS["kalshi_like"], "kalshi_without_fees")) != [2, 3, True]: fails.append("kalshi_without_fees preset wrong")
    if list(C.preset(["Market", "PnL with fees", "PnL without fees"], "kalshi_without_fees")) != [2, -1, True]: fails.append("fee search must skip pnl columns")
    if list(C.preset(HDRS["kalshi_without_only"], "kalshi_without_fees")) != [1, 2, True]: fails.append("fee column must skip the pnl column")
    if C.preset(HDRS["no_match"], "kalshi_with_fees")[2] is not False: fails.append("no-match preset must report matched=False")
    # Presets in the UI
    pg.goto(BASE + "/", wait_until="domcontentloaded"); pg.wait_for_selector("[data-calc][data-ready='1']")
    pg.click("details.csv summary")
    kp = os.path.join(tmp, "kalshi_like.csv"); open(kp, "w", encoding="utf-8", newline="").write("Market,PnL with fees,PnL without fees,Fees paid\nA,100,102,2\nB,-30,-29,1\n")
    pg.select_option("#csv-preset", "kalshi_without_fees"); pg.set_input_files("#csv-file", kp); wait_text("#csv-status", "Read 2 rows")
    if (pg.input_value("#csv-col"), pg.input_value("#csv-fee")) != ("2", "3"): fails.append("UI preset without-fees picked wrong columns")
    if (pg.input_value("#t-gains"), pg.input_value("#t-losses"), pg.input_value("#t-fees")) != ("102", "29", "3"): fails.append("UI preset without-fees totals wrong")
    pg.select_option("#csv-preset", "kalshi_with_fees")
    if (pg.input_value("#csv-col"), pg.input_value("#csv-fee")) != ("1", "-1"): fails.append("UI preset with-fees picked wrong columns")
    if (pg.input_value("#t-gains"), pg.input_value("#t-losses"), pg.input_value("#t-fees")) != ("100", "30", ""): fails.append("UI preset with-fees totals wrong")
    pg.select_option("#csv-preset", "auto")
    if pg.input_value("#csv-col") != "1": fails.append("auto guess should pick the first pnl-like column")
    nm = os.path.join(tmp, "nomatch.csv"); open(nm, "w").write("date,result,fee\n1,5,1\n"); pg.select_option("#csv-preset", "kalshi_with_fees"); pg.set_input_files("#csv-file", nm)
    wait_text("#csv-status", "automatic guess was used")
    # Summary download: a Blob made in the tab, equal to the on-page summary; no network request
    pre = len(reqs)
    with pg.expect_download() as dlinfo:
        pg.click("#btn-download")
    dlo = dlinfo.value
    if dlo.suggested_filename != "prediction-tax-estimate-summary.txt": fails.append(f"download name {dlo.suggested_filename}")
    dtxt = open(dlo.path(), encoding="utf-8").read()
    if dtxt != pg.text_content("#o-summary") + "\n": fails.append("downloaded text differs from the on-page summary")
    if "ROUGH ESTIMATE FOR DISCUSSION WITH A TAX PROFESSIONAL" not in dtxt or "you owe" in dtxt.lower(): fails.append("download text content")
    if [r for r in reqs[pre:] if not r.startswith("blob:")]: fails.append(f"network request during download: {reqs[pre:]}")
    # State pre-fill from ?state=
    SR = C.D["stateRates"]
    for code, d in SR.items():
        pg.goto(f"{BASE}/?state={code}", wait_until="domcontentloaded"); pg.wait_for_selector("[data-calc][data-ready='1']")
        if pg.input_value("#t-state") != f"{d['rate']:g}": fails.append(f"?state={code} filled {pg.input_value('#t-state')}")
        if d["name"] not in (pg.text_content("#state-note") or ""): fails.append(f"?state={code} note missing")
        r = C.compute(dict(C.DEFAULTS, stateRate=f"{d['rate']:g}"))
        if pg.text_content("#o-state") != C.money(r["state"]) or pg.text_content("#o-total") != C.money(r["total"]): fails.append(f"?state={code} estimate != Python")
    for bad in ("zz", "__proto__", "constructor", "PA", "pa%00", "tx"):
        pg.goto(f"{BASE}/?state={bad}", wait_until="domcontentloaded"); pg.wait_for_selector("[data-calc][data-ready='1']")
        if pg.input_value("#t-state") != "" or (pg.text_content("#state-note") or "") != "": fails.append(f"?state={bad} should not fill the field")
    # Reference page button leads to the pre-filled estimator
    pg.goto(BASE + "/state-tax/arizona/", wait_until="domcontentloaded"); pg.click("text=Use 2.5% in the estimator"); pg.wait_for_selector("[data-calc][data-ready='1']")
    if pg.input_value("#t-state") != "2.5" or "state=az" not in pg.url: fails.append("state page button didn't land on the pre-filled estimator")
    pg.fill("#t-state", "4"); pg.reload(wait_until="domcontentloaded"); pg.wait_for_selector("[data-calc][data-ready='1']")
    if pg.input_value("#t-state") != "2.5": fails.append("reload should re-read the address, not remembered input")
    if pg.evaluate("document.cookie") != "": fails.append("cookie written")
    if pg.evaluate("localStorage.length + sessionStorage.length") != 0: fails.append("storage written")
    pg.screenshot(path="/tmp/pt-calc.png", full_page=False)
    if errs: fails.append(f"console errors: {errs[:3]}")
    if foreign: fails.append(f"requests to other hosts: {foreign[:3]}")
    b.close()
print(f"calc_check: {n} estimator scenarios + {len(CSVS)} CSV files compared;", "PASS" if not fails else "FAIL"); [print("  -", f) for f in fails]
sys.exit(1 if fails else 0)
