"""Rough 2026 federal estimate engine. Mirrors assets/calc.js exactly (tests/calc_check.py compares them)."""
import json, math, os, re
D = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "tax.json")))
S = D["statuses"]
TREAT = {"ordinary": "Treated as ordinary income (net gain)", "gambling": "Treated as gambling winnings and losses", "s1256": "Treated as Section 1256 contracts (60/40)"}
DEFAULTS = {"status": "single", "other": "60000", "itemized": "", "gains": "5000", "losses": "2000", "fees": "", "treatment": "ordinary", "stateRate": "", "paid": ""}

def num(x):
    t = str("" if x is None else x).replace(",", "").replace("$", "").strip()
    if not re.fullmatch(r"[+-]?(\d+\.?\d*|\.\d+)", t): return None
    v = float(t)
    return v if v >= 0 else None
def r2(x): return math.floor(x * 100 + 1e-9 + 0.5) / 100
def money(v):
    if v is None: return "-"
    neg = v < 0; a = abs(v); whole = int(a + 1e-9); cents = math.floor((a - whole) * 100 + 0.5)
    if cents == 100: whole += 1; cents = 0
    return ("-$" if neg else "$") + f"{whole:,}" + (f".{cents:02d}" if cents else "")

def bracket(st, ti):
    b = st["brackets"]; tax = 0.0
    for i in range(len(b)):
        lo, rate = b[i]
        hi = b[i + 1][0] if i + 1 < len(b) else None
        if ti > lo: tax += ((ti if hi is None else min(ti, hi)) - lo) * rate
    return tax
def cgtax(st, ti, lt):
    z, f = st["cg"]; o = ti - lt
    a0 = min(lt, max(0.0, min(ti, z) - o))
    a15 = min(lt - a0, max(0.0, min(ti, f) - max(o, z)))
    a20 = lt - a0 - a15
    return min(bracket(st, o) + 0.15 * a15 + 0.2 * a20, bracket(st, ti))

def compute(s):
    notes = []
    sk = s.get("status") if s.get("status") in S else "single"; st = S[sk]
    tk = s.get("treatment") if s.get("treatment") in TREAT else "ordinary"
    other = num(s.get("other"))
    if other is None: notes.append("Enter your other income to make the estimate meaningful; we use $0."); other = 0.0
    g = num(s.get("gains")) or 0.0; l = num(s.get("losses")) or 0.0; fee = num(s.get("fees")) or 0.0
    item = num(s.get("itemized")) or 0.0
    rate = num(s.get("stateRate")) or 0.0
    if rate > 20: rate = 20.0; notes.append("State rate capped at 20% for this estimate.")
    paid = num(s.get("paid")) or 0.0
    std = st["std"]
    ded0 = max(std, item)
    ti0 = max(0.0, other - ded0); tax0 = bracket(st, ti0)
    net = g - l - fee
    ded1 = ded0; allowed = 0.0; income = 0.0
    if tk == "ordinary":
        income = max(0.0, net)
        if net < 0: notes.append(f"Your entries show a net loss of {money(r2(-net))}. The sources we cite don't settle whether or how that loss offsets other income under this assumption, so the estimate counts it as $0.")
        ti1 = max(0.0, other + income - ded1); tax1 = bracket(st, ti1)
    elif tk == "gambling":
        income = g
        allowed = min(D["wagerLossPct"] * (l + fee), g)
        ded1 = max(std, item + allowed)
        if item + allowed > std:
            notes.append(f"Itemizing: {money(r2(allowed))} of losses allowed (90% of {money(r2(l + fee))} in losses and fees, capped at winnings), plus {money(r2(item))} of other itemized deductions.")
        elif l + fee > 0:
            notes.append(f"Your standard deduction ({money(std)}) is larger than itemizing ({money(r2(item + allowed))}), so gambling losses don't reduce this estimate. The IRS says gambling losses are deductible only if you itemize.")
        ti1 = max(0.0, other + income - ded1); tax1 = bracket(st, ti1)
    else:
        if net >= 0:
            income = net
            ti1 = max(0.0, other + income - ded1)
            lt = min(D["s1256"]["long"] * net, ti1)
            tax1 = cgtax(st, ti1, lt)
        else:
            cap = st["capLoss"]; used = min(-net, cap)
            notes.append(f"Net loss of {money(r2(-net))}: the estimate deducts {money(used)} against other income (the capital loss limit in IRS Topic 409). Carryovers and the Section 1256 loss carryback aren't modeled.")
            income = -used
            ti1 = max(0.0, other - used - ded1); tax1 = bracket(st, ti1)
    fed = tax1 - tax0
    state = max(0.0, net) * rate / 100
    total = fed + state
    return {"status": st["label"], "treatment": TREAT[tk], "ti0": r2(ti0), "ti1": r2(ti1), "tax0": r2(tax0), "tax1": r2(tax1), "fed": r2(fed),
            "state": r2(state), "total": r2(total), "paid": r2(paid), "remaining": r2(max(0.0, total - paid)), "net": r2(net), "gains": r2(g), "losses": r2(l), "fees": r2(fee),
            "ded0": r2(ded0), "ded1": r2(ded1), "allowed": r2(allowed), "rate": r2(rate), "notes": notes}

def summary(r, checked):
    lines = ["ROUGH ESTIMATE FOR DISCUSSION WITH A TAX PROFESSIONAL (not tax advice)", f"Tax year 2026, federal (IRS Rev. Proc. 2025-32). Figures checked {checked}.", "",
             f"Filing status: {r['status']}", f"Treatment assumption chosen by the user: {r['treatment']}", "",
             "Prediction-market totals entered:", f"  Gains (winning positions): {money(r['gains'])}", f"  Losses (losing positions): {money(r['losses'])}",
             f"  Fees not already included: {money(r['fees'])}", f"  Net result: {money(r['net'])}", "",
             f"Deduction used without prediction markets: {money(r['ded0'])}", f"Deduction used with prediction markets: {money(r['ded1'])}",
             f"Taxable income without / with: {money(r['ti0'])} / {money(r['ti1'])}", f"Federal income tax without / with: {money(r['tax0'])} / {money(r['tax1'])}",
             f"Estimated extra federal tax: {money(r['fed'])}", f"Estimated state tax at {r['rate']:g}% of net gain: {money(r['state'])}",
             f"Estimated total: {money(r['total'])}", f"Already paid or withheld (user-entered): {money(r['paid'])}", f"Estimated remaining: {money(r['remaining'])}"]
    if r["notes"]: lines += ["", "Notes:"] + [f"  - {n}" for n in r["notes"]]
    lines += ["", "Not included: credits, AMT, net investment income tax, self-employment tax, phase-outs, other deductions,",
              "carryovers, and state-specific rules. We found no IRS guidance written specifically for prediction-market",
              "event contracts, so the treatment above is an assumption. Confirm it and every figure with a CPA or enrolled agent."]
    return "\n".join(lines)

def csv_num(x):
    t = str(x).strip().replace(",", "").replace("$", "").replace(" ", "")
    neg = False
    if len(t) > 2 and t[0] == "(" and t[-1] == ")": neg = True; t = t[1:-1]
    if not re.fullmatch(r"[+-]?(\d+\.?\d*|\.\d+)", t): return None
    v = float(t)
    return -v if neg else v
def parse_csv(text):
    if text.startswith("\ufeff"): text = text[1:]
    rows, row, field, q, i = [], [], "", False, 0
    while i < len(text):
        c = text[i]
        if q:
            if c == '"':
                if i + 1 < len(text) and text[i + 1] == '"': field += '"'; i += 1
                else: q = False
            else: field += c
        elif c == '"': q = True
        elif c == ",": row.append(field); field = ""
        elif c == "\n" or c == "\r":
            if c == "\r" and i + 1 < len(text) and text[i + 1] == "\n": i += 1
            row.append(field); field = ""
            if any(x.strip() for x in row): rows.append(row)
            row = []
        else: field += c
        i += 1
    row.append(field)
    if any(x.strip() for x in row): rows.append(row)
    return rows
GUESS = ["realized pnl", "realized_pnl", "pnl", "profit", "realized", "gain", "net"]
def guess(headers):
    h = [x.strip().lower() for x in headers]
    pnl = next((i for k in GUESS for i, x in enumerate(h) if k in x), -1)
    fee = next((i for i, x in enumerate(h) if "fee" in x), -1)
    return pnl, fee
def preset(headers, key):
    """Header-name hints for a CSV column preset. Returns (pnl, fee, matched); falls back to guess() when the header isn't found."""
    pr = D["csvPresets"].get(key)
    if not pr: return guess(headers) + (False,)
    h = [x.strip().lower() for x in headers]
    pnl = next((i for i, x in enumerate(h) if any(k in x for k in pr["pnl"])), -1)
    if pnl < 0: return guess(headers) + (False,)
    fee = next((i for i, x in enumerate(h) if i != pnl and "pnl" not in x and any(k in x for k in pr["fee"])), -1) if pr["fee"] else -1
    return pnl, fee, True
def sum_csv(rows, col, feecol):
    g = l = f = 0.0; used = skipped = 0
    for row in rows[1:]:
        v = csv_num(row[col]) if 0 <= col < len(row) else None
        if v is None: skipped += 1; continue
        used += 1
        if v > 0: g += v
        else: l += -v
        if 0 <= feecol < len(row):
            fv = csv_num(row[feecol])
            if fv is not None: f += abs(fv)
    return {"gains": r2(g), "losses": r2(l), "fees": r2(f), "used": used, "skipped": skipped}
