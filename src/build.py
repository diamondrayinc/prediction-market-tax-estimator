#!/usr/bin/env python3
"""Static site builder for Prediction Tax Estimator (traffic build #10). Output: ../dist. No Functions, no env vars at runtime."""
import json, os, shutil, html as H
from content import *
import calc as C

ROOT = os.path.dirname(os.path.abspath(__file__))
DIST = os.path.join(ROOT, "..", "dist")
BASE = os.environ.get("SITE_BASE", "https://prediction-tax.pages.dev").rstrip("/")
SITE = "Prediction Tax Estimator"
UPDATED, UPDATED_TXT = CHECKED, CHECKED_TXT
e = H.escape
PAGES = []
ORG = {"@type": "Organization", "name": OPERATOR, "email": EMAIL, "url": BASE + "/"}
HOOK = "Made money on Kalshi or Polymarket? Estimate the federal tax before you file."
CALC_SCRIPTS = ("/assets/tax-data.js", "/assets/calc.js")

def write(path, content):
    fp = os.path.join(DIST, path.lstrip("/"))
    if path.endswith("/"): fp = os.path.join(fp, "index.html")
    os.makedirs(os.path.dirname(fp), exist_ok=True)
    open(fp, "w", encoding="utf-8").write(content)

def ld(o): return '<script type="application/ld+json">' + json.dumps(o, ensure_ascii=False).replace("</", "<\\/") + "</script>"
def crumbs_ld(c):
    return {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": n, "item": BASE + p} for i, (n, p) in enumerate(c)]}
def faq_ld(qas):
    return {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in qas]}
def article_ld(path, title, desc, cites=()):
    o = {"@context": "https://schema.org", "@type": "Article", "headline": title, "description": desc, "mainEntityOfPage": BASE + path,
         "datePublished": UPDATED, "dateModified": UPDATED, "author": ORG, "publisher": ORG, "image": BASE + "/og/og-default.png", "inLanguage": "en-US"}
    if cites: o["citation"] = sorted(set(cites))
    return o
def howto_ld(name, desc, steps, path):
    return {"@context": "https://schema.org", "@type": "HowTo", "name": name, "description": desc, "url": BASE + path, "inLanguage": "en-US",
            "step": [{"@type": "HowToStep", "position": i + 1, "name": n, "text": t} for i, (n, t) in enumerate(steps)]}
def app_ld(path, name, desc):
    return {"@context": "https://schema.org", "@type": "WebApplication", "name": name, "description": desc, "url": BASE + path,
            "applicationCategory": "FinanceApplication", "operatingSystem": "Any (runs in the browser)", "browserRequirements": "Requires JavaScript",
            "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"}, "publisher": ORG}

def faq_html(qas): return "<h2>Questions</h2>" + "".join(f"<h3>{e(q)}</h3><p>{e(a)}</p>" for q, a in qas)
def honest(): return f'<p class="note"><strong>Please read:</strong> {e(DISCLAIMER)}</p><p class="small">{e(AGE)} {e(NO_PROMO)} {e(TRADEMARKS)}</p>'
def checked(): return f'<p class="small">Facts and figures checked against the linked official sources on {UPDATED_TXT}. Tax rules and venue policies change; follow the links for the current text.</p>'
def link(sid): return f'<a href="{e(SRC[sid][1])}" rel="noopener">{e(SRC[sid][0])}</a>'
def cite(ids): return '<span class="src">Source: ' + "; ".join(f"{link(i)} ({e(SRC[i][2])})" for i in ids) + "</span>"
def srcline(sid): return f'<span class="src">{link(sid)}, {e(SRC[sid][2])}. Checked {UPDATED_TXT}.</span>'
def facts(lst): return '<ul class="facts">' + "".join(f"<li>{e(t)} {cite(ids)}</li>" for t, ids in lst) + "</ul>"
def m(v): return C.money(v)

DESC_TAILS = [" Free, runs in your browser.", " Free."]
def pad_desc(desc, path):
    if path == "/404.html" or len(desc) >= 120: return desc
    for tail in DESC_TAILS:
        if len(desc) + len(tail) <= 160: return desc + tail
    return desc

def page(path, title, desc, body, crumbs=None, schema=None, priority="0.6", scripts=(), ogtype="article"):
    desc = pad_desc(desc, path)
    crumbs = crumbs or [("Home", "/")]
    PAGES.append((path, priority))
    url = BASE + path
    blocks = ([crumbs_ld(crumbs)] if len(crumbs) > 1 else []) + (schema or [])
    ch = ""
    if len(crumbs) > 1:
        ch = '<nav class="crumbs" aria-label="Breadcrumb">' + " &rsaquo; ".join(
            (f'<a href="{p}">{e(n)}</a>' if i < len(crumbs) - 1 else e(n)) for i, (n, p) in enumerate(crumbs)) + "</nav>"
    sc = "".join(f'<script src="{s}" defer></script>' for s in scripts)
    full = title if (SITE in title or len(title) + len(SITE) + 3 > 65) else f"{title} | {SITE}"
    og = BASE + "/og/og-default.png"
    write(path, f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(full)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{url}">
<meta name="robots" content="index,follow,max-image-preview:large">
<meta property="og:site_name" content="{SITE}">
<meta property="og:type" content="{ogtype}">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{og}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{e(title)}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{e(title)}">
<meta name="twitter:description" content="{e(desc)}">
<meta name="twitter:image" content="{og}">
<meta name="theme-color" content="#23343f">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="/assets/style.css">
{"".join(ld(b) for b in blocks)}
{sc}
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header class="site"><div class="wrap">
<a class="brand" href="/">Prediction <span>Tax</span> Estimator</a>
<nav class="top" aria-label="Main"><a href="/#estimator">Estimator</a><a href="/tax-treatment/">Treatment options</a><a href="/kalshi-taxes/">Kalshi</a><a href="/polymarket-taxes/">Polymarket</a><a href="/2026-tax-brackets/">2026 brackets</a><a href="/state-tax/">State rates</a></nav>
</div></header>
<div class="banner" role="note"><div class="wrap"><strong>Estimates only.</strong> Not tax, legal or financial advice. Confirm with a CPA or enrolled agent.</div></div>
<main id="main"><div class="wrap">
{ch}
{body}
</div></main>
<footer class="site"><div class="wrap">
<p><a href="/about/">About</a><a href="/privacy/">Privacy</a><a href="/terms/">Terms</a><a href="/disclosure/">Disclosure</a><a href="/how-we-check/">How we check facts</a><a href="/csv-help/">CSV help</a><a href="mailto:{EMAIL}">{EMAIL}</a></p>
<p>&copy; 2026 {OPERATOR}. {SITE} is run by {OPERATOR}. {e(DISCLAIMER)} {e(AGE)} {e(TRADEMARKS)} No cookies, no tracking; calculations and CSV files stay in your browser.</p>
</div></footer>
</body>
</html>
""")

# ------------------------------------------------------------------ helpers
def m(v): return C.money(v)
def link(sid): return f'<a href="{e(SRC[sid][1])}" rel="noopener">{e(SRC[sid][0])}</a>'
def cite(ids): return '<span class="src">Source: ' + "; ".join(f"{link(i)} ({e(SRC[i][2])}, checked {UPDATED_TXT})" for i in ids) + "</span>"
def facts(lst): return '<ul class="facts">' + "".join(f"<li>{t} {cite(ids)}</li>" for t, ids in lst) + "</ul>"
def opts(items, sel): return "".join(f'<option value="{e(v)}"{" selected" if v == sel else ""}>{e(l)}</option>' for v, l in items)
STATUS_OPTS = [(k, v["label"]) for k, v in DATA["statuses"].items()]
TREAT_OPTS = list(C.TREAT.items())
PRESET_OPTS = opts([("auto", "Automatic guess (default)")] + [(k, v["label"]) for k, v in DATA["csvPresets"].items()], "auto")
LASTMOD = {}
STATES = DATA["stateRates"]
STATE_SLUG = {"az": "arizona", "fl": "florida", "il": "illinois", "in": "indiana", "nc": "north-carolina", "pa": "pennsylvania"}
def spath(code): return f"/state-tax/{STATE_SLUG[code]}/"
def scite(sid): return f'<span class="src">Source: {link(sid)} ({e(SRC[sid][2])}, checked {STATE_CHECKED_TXT})</span>'
def state_checked(): return f'<p class="small">Checked {STATE_CHECKED_TXT}: state rates were read from the linked official pages. Rates change; follow the links for the current text.</p>'
def rate_txt(v): return f"{v:g}%"

def estimator():
    d = C.DEFAULTS; r = C.compute(d)
    def inp(id_, label, val, ph, hint=""):
        return f'<label for="{id_}">{label}</label><input type="text" inputmode="decimal" id="{id_}" autocomplete="off" value="{e(val)}" placeholder="{e(ph)}">' + (f'<span class="hint">{hint}</span>' if hint else "")
    notes = "".join(f"<li>{e(n)}</li>" for n in r["notes"])
    return f"""<section class="calc" id="estimator" data-calc="tax" aria-labelledby="calc-h">
<h2 id="calc-h">Estimate your 2026 federal tax on prediction-market results</h2>
<p class="small">Runs in your browser. Nothing you type or load is sent anywhere or saved. 2026 federal brackets and standard deductions from IRS Rev. Proc. 2025-32, checked {UPDATED_TXT}.</p>
<noscript><p class="note">The estimator needs JavaScript. The example below shows the default numbers.</p></noscript>
<div class="calcopts">
<div><label for="t-status">Filing status</label><select id="t-status">{opts(STATUS_OPTS, d['status'])}</select>
{inp("t-other", "Other 2026 income, before deductions ($)", d['other'], "e.g. 60000", "Wages, interest and so on, not counting prediction markets.")}
{inp("t-itemized", "Other itemized deductions, if you itemize ($)", d['itemized'], "optional", "Leave blank to use the standard deduction.")}</div>
<div>{inp("t-gains", "Gains from winning positions ($)", d['gains'], "e.g. 5000")}
{inp("t-losses", "Losses from losing positions ($)", d['losses'], "e.g. 2000", "Enter as a positive number.")}
{inp("t-fees", "Fees not already included above ($)", d['fees'], "optional")}</div>
<div><label for="t-treatment">Treatment assumption</label><select id="t-treatment">{opts(TREAT_OPTS, d['treatment'])}</select>
<span class="hint">The sources don't settle which applies. <a href="/tax-treatment/">Compare the options</a>.</span>
{inp("t-state", "Optional state rate (%)", d['stateRate'], "e.g. 5", 'Optional. <a href="/state-tax/">Official state-rate pages</a> fill this in. <span id="state-note" aria-live="polite"></span>')}
{inp("t-paid", "Already paid or withheld for this ($)", d['paid'], "optional")}</div>
</div>
<details class="csv"><summary>Load a CSV statement instead (optional, stays on your device)</summary>
<p class="small">Choose a CSV with a header row and one row per trade or settlement. We read it in this browser tab only: it is never uploaded, stored or sent anywhere. You pick the column that holds each row's profit or loss (positive for a gain, negative for a loss), and optionally a fee column. See <a href="/csv-help/">CSV help</a>.</p>
<label for="csv-preset">Column preset</label><select id="csv-preset">{PRESET_OPTS}</select>
<span class="hint">A preset only tells us which header names to look for. Kalshi's help center names "PnL with fees" and "PnL without fees" but doesn't publish the column list of its CSV files, so check the columns we pick. See <a href="/csv-help/">CSV help</a>.</span>
<label for="csv-file">CSV file</label><input type="file" id="csv-file" accept=".csv,text/csv">
<div id="csv-map" hidden><label for="csv-col">Profit or loss column</label><select id="csv-col"></select><label for="csv-fee">Fee column</label><select id="csv-fee"></select></div>
<p class="small" id="csv-status" aria-live="polite"></p>
</details>
<div class="results" aria-live="polite">
<p class="big">Estimated extra federal tax: <strong id="o-fed">{m(r['fed'])}</strong></p>
<div class="tablewrap"><table><tbody>
<tr><th scope="row">Assumption</th><td id="o-treat">{e(r['treatment'])}</td></tr>
<tr><th scope="row">Taxable income without / with prediction markets</th><td id="o-ti">{m(r['ti0'])} / {m(r['ti1'])}</td></tr>
<tr><th scope="row">Federal income tax without / with</th><td id="o-tax">{m(r['tax0'])} / {m(r['tax1'])}</td></tr>
<tr><th scope="row">Estimated state tax (your rate &times; net gain)</th><td id="o-state">{m(r['state'])}</td></tr>
<tr><th scope="row">Estimated total</th><td id="o-total">{m(r['total'])}</td></tr>
<tr><th scope="row">Estimated remaining after amounts paid</th><td id="o-remaining">{m(r['remaining'])}</td></tr>
</tbody></table></div>
<ul class="cnotes" id="o-notes">{notes}</ul>
</div>
<h3>Summary for your CPA or enrolled agent</h3>
<p class="small">Select and copy the text, or print this page. It lists your inputs, the assumption you chose and what the estimate leaves out.</p>
<pre class="summary" id="o-summary">{e(C.summary(r, UPDATED_TXT))}</pre>
<p><button type="button" class="btn" id="btn-download">Download summary (.txt)</button> <button type="button" class="btn" id="btn-print">Print this page</button></p>
<p class="small">The download is made in your browser from the text above. Nothing is uploaded or saved.</p>
<p class="small">Not included: credits, AMT, the net investment income tax, self-employment tax, phase-outs, carryovers and state-specific rules.</p>
</section>"""

KEY_FACTS = [
    ("Under the 2026 tax tables, the standard deduction is $16,100 (single or married filing separately), $32,200 (married filing jointly) and $24,150 (head of household).", ["irs_news", "revproc"]),
    ("The IRS says gambling winnings are fully taxable, and gambling losses are deductible only if you itemize on Schedule A, up to the gambling income you report.", ["tc419"]),
    ("For tax years beginning after December 31, 2025, the deduction for wagering losses is 90 percent of those losses, still limited to wagering gains.", ["usc165", "irb2619"]),
    ("Kalshi's help center lists four 1099 forms it may send when IRS thresholds are met: 1099-INT (interest), 1099-MISC (credits and rewards), 1099-B (crypto transfers) and 1099-DA (digital asset, or crypto, transaction reporting). It says some forms arrive electronically from Zenwork, its tax form provider, and it also offers a profit and loss statement.", ["kalshi_tax"]),
    ("Polymarket's terms for polymarket.com say trading there isn't permitted for people who reside in or are located in the United States, and that users alone are responsible for any tax consequences.", ["pm_tos"]),
]
HOME_QAS = [
    ("Is this tax advice?", "No. It's a rough federal estimate from totals you enter and a treatment you choose. Confirm everything with a CPA or enrolled agent."),
    ("Which treatment is correct?", "We don't say. We found no IRS guidance written specifically for prediction-market event contracts, so the estimator lets you compare three assumptions and shows the official rules behind each."),
    ("Does Kalshi withhold tax?", "Kalshi's tax documentation page lists the forms it may send and doesn't mention withholding. We don't state either way. Ask Kalshi or your tax professional."),
    ("Is my CSV uploaded?", "No. The file is read by your browser with no network request, and nothing is saved. Closing the tab discards it."),
]

def build_home():
    body = f"""<h1>Prediction-market tax estimator for Kalshi and Polymarket results</h1>
<p class="hook">{e(HOOK)}</p>
<p class="lede">Enter your totals, or load a CSV that stays on your device, pick a treatment assumption, and get a rough 2026 federal estimate with a summary you can hand to a tax professional.</p>
{honest()}
{estimator()}
<h2>What official sources say</h2>{facts(KEY_FACTS)}
<p>More: <a href="/tax-treatment/">the three treatment assumptions</a>, <a href="/gambling-loss-limit-2026/">the 2026 gambling loss limit</a>, <a href="/2026-tax-brackets/">2026 brackets</a>, <a href="/kalshi-taxes/">Kalshi tax documents</a>, <a href="/polymarket-taxes/">Polymarket and US users</a>.</p>
{faq_html(HOME_QAS)}{checked()}"""
    page("/", "Prediction Market Tax Estimator (Kalshi, Polymarket)", "Rough 2026 federal tax estimate for Kalshi or Polymarket gains under the treatment you choose, with a summary for your CPA. CSV stays on your device.", body, None,
         [{"@context": "https://schema.org", "@type": "WebSite", "name": SITE, "url": BASE + "/", "publisher": ORG, "inLanguage": "en-US"},
          {"@context": "https://schema.org", **ORG}, app_ld("/", "Prediction market tax estimator", "Rough 2026 federal tax estimate for prediction-market results."), faq_ld(HOME_QAS)],
         priority="1.0", scripts=CALC_SCRIPTS, ogtype="website")

def build_treatment():
    body = f"""<h1>How prediction-market gains might be taxed: three assumptions</h1>
<p class="lede">We found no IRS guidance written specifically for event contracts traded on prediction markets as of {UPDATED_TXT}. The estimator lets you choose one of three assumptions. We don't say which is correct; that's a question for a CPA or enrolled agent.</p>
{honest()}
<h2>What regulators and venues say</h2>
{facts([("On March 12, 2026, the CFTC's Division of Market Oversight issued a prediction markets staff advisory about designated contract markets listing event contracts for trading.", ["cftc_pm"]),
        ("Kalshi says it is regulated by the CFTC as a Designated Contract Market (DCM).", ["kalshi_reg"]),
        ("Polymarket describes Polymarket US as a CFTC-regulated derivatives exchange and clearing organization.", ["pm_us"]),
        ("Kalshi says its tax information is not tax advice and that members should consult a tax professional.", ["kalshi_tax"]),
        ("Polymarket's terms say using its site may have tax consequences and that determining them is the user's responsibility.", ["pm_tos"])])}
<p>None of these pages say how event-contract gains are taxed.</p>
<h2>1. Treated as ordinary income</h2>
{facts([("IRS Publication 525 says an amount included in your income is generally taxable unless it is specifically exempted by law.", ["p525"])])}
<p><strong>What the estimator does:</strong> adds your net gain (gains minus losses and fees) to your other income and applies the 2026 brackets. A net loss is counted as $0, because the sources we cite don't say how it would offset other income under this assumption.</p>
<h2>2. Treated as gambling winnings and losses</h2>
{facts([("The IRS says gambling winnings are fully taxable and must be reported.", ["tc419"]),
        ("Gambling losses are deductible only if you itemize on Schedule A and keep records, and can't exceed the gambling income you report.", ["tc419"]),
        ("For tax years beginning after December 31, 2025, the wagering loss deduction equals 90 percent of the losses, limited to wagering gains.", ["usc165", "irb2619"])])}
<p><strong>What the estimator does:</strong> counts all gains as winnings; allows 90% of losses plus fees, capped at winnings; and uses the larger of your standard deduction or your itemized total. See <a href="/gambling-loss-limit-2026/">the 2026 loss limit</a>.</p>
<h2>3. Treated as Section 1256 contracts (60/40)</h2>
{facts([("IRS Form 6781 reports gains and losses on section 1256 contracts and splits the net amount 40% short-term and 60% long-term.", ["f6781"]),
        ("If capital losses exceed capital gains, the IRS lets you deduct up to $3,000 ($1,500 if married filing separately) against other income and carry the rest forward.", ["tc409"])])}
<p>The sources we read don't say whether any prediction-market contract is a section 1256 contract.</p>
<p><strong>What the estimator does:</strong> taxes 40% of a net gain as ordinary income and 60% at the 2026 long-term capital gain rates (0%, 15%, 20% thresholds from Rev. Proc. 2025-32). A net loss reduces other income by up to $3,000 ($1,500 if married filing separately). Carryovers and the Section 1256 loss carryback aren't modeled.</p>
<p><a class="btn" href="/#estimator">Compare the three in the estimator</a></p>{checked()}"""
    page("/tax-treatment/", "Prediction Market Tax Treatment: 3 Assumptions", "Ordinary income, gambling winnings or Section 1256? What IRS, CFTC and venue pages say, and how the estimator handles each assumption.", body,
         [("Home", "/"), ("Treatment options", "/tax-treatment/")], [article_ld("/tax-treatment/", "How prediction-market gains might be taxed: three assumptions", "Official sources behind each assumption.", [SRC[k][1] for k in ("cftc_pm", "kalshi_reg", "pm_us", "p525", "tc419", "usc165", "irb2619", "f6781", "tc409")])], priority="0.9")

def build_loss_limit():
    ex = C.compute({"status": "single", "other": "80000", "itemized": "20000", "gains": "10000", "losses": "10000", "fees": "", "treatment": "gambling", "stateRate": "", "paid": ""})
    ex2 = C.compute({"status": "single", "other": "80000", "itemized": "", "gains": "10000", "losses": "10000", "fees": "", "treatment": "gambling", "stateRate": "", "paid": ""})
    body = f"""<h1>The 2026 gambling loss limit: 90% of losses, only if you itemize</h1>
<p class="lede">If you choose the gambling treatment, these official rules drive the estimate.</p>
{honest()}
{facts([("Gambling winnings are fully taxable and must be reported, including winnings not reported on a Form W-2G.", ["tc419"]),
        ("You may deduct gambling losses only if you itemize on Schedule A and keep a record of winnings and losses; the deduction can't be more than the gambling income you report.", ["tc419"]),
        ("Section 165(d), as amended, makes the wagering loss deduction equal to 90 percent of the losses for the year, allowed only to the extent of the gains. The change applies to taxable years beginning after December 31, 2025.", ["usc165", "irb2619"]),
        ("Proposed IRS regulations (REG-113229-25) would update the wagering loss regulation to the 90 percent rule, including for spouses filing jointly.", ["irb2619"]),
        ("The IRS says you may need to pay estimated tax when you have gambling winnings.", ["tc419"])])}
<h2>Worked example (single filer, estimator output)</h2>
<p>$10,000 of winnings and $10,000 of losses, $80,000 of other income:</p>
<ul><li>With $20,000 of other itemized deductions: {m(ex['allowed'])} of losses allowed, estimated extra federal tax {m(ex['fed'])}.</li>
<li>Taking the standard deduction: losses don't count, estimated extra federal tax {m(ex2['fed'])}.</li></ul>
<p class="small">Whether prediction-market results are gambling winnings at all isn't settled by these sources. See <a href="/tax-treatment/">the three assumptions</a>.</p>
<p><a class="btn" href="/#estimator">Run your own numbers</a></p>{checked()}"""
    page("/gambling-loss-limit-2026/", "2026 Gambling Loss Limit: 90% Rule Explained", "From 2026, wagering losses are deductible at 90%, capped at winnings, and only if you itemize. IRS and U.S. Code sources, plus a worked example.", body,
         [("Home", "/"), ("2026 gambling loss limit", "/gambling-loss-limit-2026/")], [article_ld("/gambling-loss-limit-2026/", "The 2026 gambling loss limit", "90% of wagering losses, capped at gains, if itemizing.", [SRC[k][1] for k in ("tc419", "usc165", "irb2619")])], priority="0.8")

def build_brackets():
    tabs = ""
    for k, st in DATA["statuses"].items():
        b = st["brackets"]; rows = ""
        for i, (lo, rate) in enumerate(b):
            hi = b[i + 1][0] if i + 1 < len(b) else None
            rows += f'<tr><td>{int(rate * 100)}%</td><td>{m(lo)}</td><td>{m(hi) if hi else "and up"}</td><td>{m(C.r2(C.bracket(st, lo)))}</td></tr>'
        tabs += f'<h2>{e(st["label"])}</h2><p>Standard deduction: <strong>{m(st["std"])}</strong>. Long-term capital gain 0% rate up to {m(st["cg"][0])} of taxable income; 15% up to {m(st["cg"][1])}; 20% above.</p><div class="tablewrap"><table><thead><tr><th>Rate</th><th>Taxable income over</th><th>Up to</th><th>Tax on income below this bracket</th></tr></thead><tbody>{rows}</tbody></table></div>'
    body = f"""<h1>2026 federal tax brackets and standard deductions</h1>
<p class="lede">The figures the estimator uses, from IRS Revenue Procedure 2025-32 and IRS news release IR-2025-103. They apply to tax year 2026 returns, generally filed in 2027.</p>
{honest()}{tabs}
<p>{cite(["revproc", "irs_news"])}</p>{checked()}"""
    page("/2026-tax-brackets/", "2026 Federal Tax Brackets and Standard Deduction", "2026 federal income tax brackets, standard deductions and capital gain thresholds for all filing statuses, from IRS Rev. Proc. 2025-32.", body,
         [("Home", "/"), ("2026 brackets", "/2026-tax-brackets/")], [article_ld("/2026-tax-brackets/", "2026 federal tax brackets and standard deductions", "From IRS Rev. Proc. 2025-32.", [SRC["revproc"][1], SRC["irs_news"][1]])], priority="0.7")

def build_kalshi():
    qas = [("Does Kalshi send a 1099 for my trading profit?", "Kalshi's tax page lists 1099-INT, 1099-MISC, 1099-B (crypto transfers) and 1099-DA. It doesn't list a form described as reporting event-contract trading profit. Kalshi also offers a yearly profit and loss statement."),
           ("Does Kalshi withhold tax?", "Kalshi's tax documentation page doesn't mention withholding. Ask Kalshi or your tax professional.")]
    body = f"""<h1>Kalshi taxes: which documents Kalshi says it provides</h1>
<p class="lede">What Kalshi's own help center says about tax forms and records, and how to estimate your federal tax from them.</p>
{honest()}
{facts([("Kalshi lists these forms for users who hit IRS reporting thresholds: 1099-INT for interest, 1099-MISC for credits and rewards, 1099-B for transaction proceeds from broker transactions (crypto transfers), and 1099-DA for digital asset (crypto) transaction reporting. Kalshi says some tax forms are delivered electronically by Zenwork, its tax form provider.", ["kalshi_tax"]),
        ("Kalshi says it uses first-in, first-out (FIFO) to compute profits and losses, offers a yearly Profit and Loss statement under Account, Tax Info, and updates it on the first of each month.", ["kalshi_tax"]),
        ("Kalshi says its tax information is not tax advice and that each member should consult a tax professional.", ["kalshi_tax"]),
        ("Kalshi says its Documents page shows yearly PnL with and without fees, and that you can download a yearly transactions CSV (in a ZIP file) or export activity as CSV.", ["kalshi_history"]),
        ("Kalshi names reporting thresholds of more than $10 in interest and more than $600 in incentive credits in a calendar year.", ["kalshi_ssn"]),
        ("Kalshi says you must be 18 or older to open an account.", ["kalshi_signup"]),
        ("Kalshi says it is regulated by the CFTC as a Designated Contract Market.", ["kalshi_reg"])])}
<h2>Estimate from your Kalshi records</h2>
<p>Use your yearly PnL figures or a CSV export in the <a href="/#estimator">estimator</a>. If you use "PnL with fees", leave the fee box empty so fees aren't counted twice. <a href="/csv-help/">CSV help</a>.</p>
{faq_html(qas)}{checked()}"""
    page("/kalshi-taxes/", "Kalshi Taxes: 1099 Forms, PnL and a Tax Estimate", "Which 1099 forms Kalshi says it sends, where its PnL statement and CSV exports are, and a rough 2026 federal estimate. From Kalshi's own help center.", body,
         [("Home", "/"), ("Kalshi", "/kalshi-taxes/")], [article_ld("/kalshi-taxes/", "Kalshi taxes: documents Kalshi provides", "From Kalshi's help center.", [SRC[k][1] for k in ("kalshi_tax", "kalshi_history", "kalshi_ssn", "kalshi_signup", "kalshi_reg")]), faq_ld(qas)], priority="0.8")

def build_polymarket():
    body = f"""<h1>Polymarket taxes and US users: what Polymarket's pages say</h1>
<p class="lede">Polymarket runs the international polymarket.com and a separate US offering. Here's what its pages we could read say.</p>
{honest()}
{facts([("Polymarket's terms for polymarket.com say trading through the site isn't permitted for people who reside in or are located in the United States, among other places.", ["pm_tos"]),
        ("Polymarket's help center lists the United States among the countries where Polymarket is blocked.", ["pm_geo"]),
        ("Polymarket describes Polymarket US as a CFTC-regulated derivatives exchange and clearing organization.", ["pm_us"]),
        ("The polymarket.com terms say the site is intended only for users 18 or older, and that users alone are responsible for determining tax consequences.", ["pm_tos"])])}
<h2>What we couldn't confirm</h2>
<p>The Polymarket US terms page needs JavaScript and couldn't be read with a normal page request, so we don't state its age limit or any tax-form policy. The Polymarket pages we read don't say which tax forms, if any, Polymarket sends. Keep your own records of every trade, settlement and fee.</p>
<p><a class="btn" href="/#estimator">Estimate from your totals</a> <a class="btn ghost" href="/csv-help/">CSV help</a></p>{checked()}"""
    page("/polymarket-taxes/", "Polymarket Taxes for US Users: What Polymarket Says", "What Polymarket's terms and help pages say about US users, age limits and tax responsibility, plus a rough 2026 federal tax estimate.", body,
         [("Home", "/"), ("Polymarket", "/polymarket-taxes/")], [article_ld("/polymarket-taxes/", "Polymarket taxes and US users", "From Polymarket's pages.", [SRC[k][1] for k in ("pm_tos", "pm_geo", "pm_us")])], priority="0.8")

def build_csv():
    sample = "date,market,realized_pnl,fees\n2026-03-02,Example market A,125.00,1.20\n2026-03-09,Example market B,-40.00,0.80\n2026-04-15,Example market C,(15.50),0.35"
    body = f"""<h1>CSV help: what the estimator expects</h1>
<p class="lede">The CSV loader is optional. It adds up a profit-or-loss column for you so you don't have to.</p>
{honest()}
<h2>Your file never leaves your device</h2><ul>
<li>The file is read by your browser with the standard FileReader feature. It is not uploaded, stored or sent anywhere, and the site makes no network requests with it.</li>
<li>Nothing is saved: no cookies, no local storage. Closing or reloading the tab discards it.</li>
<li>The site's security policy blocks connections to any other server.</li></ul>
<h2>Expected format</h2><ul>
<li>Comma-separated, with a header row, then one row per trade, closed position or settlement.</li>
<li>One column with each row's realized profit or loss: positive for a gain, negative (or in parentheses) for a loss. "$" and thousands commas are fine.</li>
<li>Optional: a fee column. Fees are added up as positive amounts.</li>
<li>We guess the profit column from headers containing "pnl", "profit", "realized", "gain" or "net", and the fee column from "fee". You can change both.</li>
<li>Rows without a number in the chosen column are skipped and counted.</li></ul>
<h2>Column presets (optional)</h2><ul>
<li>The "Column preset" menu picks columns by header name. Kalshi's help center refers to "PnL with fees" and "PnL without fees". With the "with fees" preset the fee column is left off, because those profits already subtract fees. With the "without fees" preset we also look for a column with "fee" in its name.</li>
<li>Kalshi's help pages don't publish the column list of its CSV files, so a preset is a hint, not a guarantee. If no matching header is found we fall back to the automatic guess and say so. There is no Polymarket preset.</li>
<li>Whatever the preset picks, you can change both columns before using the totals.</li></ul>
<h2>Download the summary</h2><p>After you run the estimator you can download the summary text as a .txt file. It is made in your browser from the text on the page; nothing is uploaded, stored or sent anywhere.</p>
<h2>Example</h2><pre class="summary">{e(sample)}</pre>
<p>That file gives gains of $125, losses of $55.50 and fees of $2.35.</p>
<h2>Where the venue exports are</h2>
{facts([("Kalshi says you can download a yearly transactions CSV (in a ZIP) from its Documents page, or export activity as CSV from \"Your activity\".", ["kalshi_history"])])}
<p>Venue export columns vary and can change. If an export doesn't have a per-row profit or loss column, use the venue's yearly totals and type them in instead. If your profit figures already subtract fees, don't pick a fee column.</p>
<p><a class="btn" href="/#estimator">Go to the estimator</a></p>{checked()}"""
    page("/csv-help/", "CSV Help: Load a Statement Without Uploading It", "The CSV format the prediction-market tax estimator expects, and how your file stays on your device: no upload, no storage.", body,
         [("Home", "/"), ("CSV help", "/csv-help/")], [howto_ld("Load a prediction-market CSV into the estimator", "Read a CSV locally and total gains, losses and fees.", [("Export", "Export a CSV from your venue."), ("Choose the file", "Open the CSV loader and choose the file; it stays in your browser."), ("Pick columns", "Confirm the profit-or-loss and fee columns."), ("Check", "Compare the totals with your statement.")], "/csv-help/")], priority="0.6")

def build_states():
    order = sorted(STATES, key=lambda c: STATES[c]["name"])
    rows = "".join(f'<tr><td><a href="{spath(c)}">{e(STATES[c]["name"])}</a></td><td>{e(rate_txt(STATES[c]["rate"]))}</td><td>{link(STATES[c]["source"])}</td></tr>' for c in order)
    body = f"""<h1>State income tax rates for the estimator</h1>
<p class="lede">An optional way to fill the estimator's state-rate field from a state's own revenue department page.</p>
{honest()}
<p>Each page below quotes one official state page and links to it. The estimator multiplies the rate you pick by your net prediction-market gain. That is a rough add-on, not a state return: states differ on deductions, residency and how they classify this kind of income, and the pages don't say how prediction-market gains are treated.</p>
<div class="tablewrap"><table><thead><tr><th>State</th><th>Rate on the page</th><th>Official source</th></tr></thead><tbody>{rows}</tbody></table></div>
<p>Only states whose official page we could read and confirm are listed. For any other state, type your rate into the estimator's optional field or leave it blank, and ask your tax professional.</p>
<p><a class="btn" href="/#estimator">Go to the estimator</a></p>{state_checked()}"""
    page("/state-tax/", "State Income Tax Rates for the Prediction Tax Estimator", "Official state income tax rates for six states that fill the estimator's optional state-rate field, each linked to the state's own revenue page.", body,
         [("Home", "/"), ("State rates", "/state-tax/")], [article_ld("/state-tax/", "State income tax rates for the estimator", "Rates quoted from state revenue department pages.", [SRC[STATES[c]["source"]][1] for c in order])], priority="0.6")
    LASTMOD["/state-tax/"] = STATE_CHECKED
    for c in order:
        d = STATES[c]; sid = d["source"]; path = spath(c); nm = d["name"]
        others = " &middot; ".join(f'<a href="{spath(o)}">{e(STATES[o]["name"])}</a>' for o in order if o != c)
        flat = "no state income tax rate" if d["kind"] == "none" else f"a rate of {rate_txt(d['rate'])}"
        body = f"""<h1>{e(nm)} state income tax rate for the estimator</h1>
<p class="lede">What {e(nm)}'s own revenue department page says, and how the estimator uses it.</p>
{honest()}
<ul class="facts"><li>{e(d["fact"])} {scite(sid)}</li></ul>
<h2>What the estimator does with it</h2>
<p>The button below fills the estimator's optional state-rate field with {e(rate_txt(d["rate"]))}. The estimator then multiplies that rate by your net prediction-market gain (never below zero) and adds it to the total. You can change or clear the field at any time.</p>
<h2>What it leaves out</h2>
<p>{e(d["limit"])} The estimate is not a {e(nm)} return, and it doesn't model {e(nm)}'s deductions, credits or residency rules. Ask your tax professional how {e(nm)} treats your results.</p>
<p><a class="btn" href="/?state={c}#estimator">Use {e(rate_txt(d["rate"]))} in the estimator</a></p>
<h2>Other state pages</h2><p>{others} &middot; <a href="/state-tax/">All states</a></p>{state_checked()}"""
        page(path, f"{nm} State Income Tax Rate for Estimates", f"{nm}'s revenue department page lists {flat}. See what it says, how the estimator uses it, and what it leaves out.", body,
             [("Home", "/"), ("State rates", "/state-tax/"), (nm, path)], [article_ld(path, f"{nm} state income tax rate for the estimator", f"What {nm}'s revenue department page says.", [SRC[sid][1]])], priority="0.5")
        LASTMOD[path] = STATE_CHECKED

def build_method():
    rows = "".join(f'<tr><td><a href="{e(SRC[k][1])}" rel="noopener">{e(SRC[k][0])}</a></td><td>{e(SRC[k][2])}</td><td>{STATE_CHECKED_TXT if k.startswith("st_") else UPDATED_TXT}</td></tr>' for k in SRC)
    body = f"""<h1>How we check facts</h1><ul>
<li>Tax figures come only from the IRS (Rev. Proc. 2025-32, the IRS newsroom, tax topics, forms and the Internal Revenue Bulletin) and the U.S. Code as published by the Office of the Law Revision Counsel.</li>
<li>State income tax rates come only from each state's own revenue department page, read on {STATE_CHECKED_TXT}. We list a state only when its page was readable and the quoted text matched.</li>
<li>Venue facts come only from Kalshi's and Polymarket's own help and terms pages; regulatory context from the CFTC.</li>
<li>Each page was read once with a normal request. If a page was blocked or needed JavaScript, we left its facts out.</li>
<li>Where the sources don't settle a question, such as how event contracts are taxed, we say so and let you choose an assumption. We never say which one is correct.</li>
<li>A script re-reads each source and confirms the quoted text still appears before we update the check date. The figures are in <a href="/data/tax.json">tax.json</a>.</li>
<li>Found an error? Email <a href="mailto:{EMAIL}">{EMAIL}</a> with the official link.</li></ul>
<h2>Sources</h2><div class="tablewrap"><table><thead><tr><th>Source</th><th>Publisher</th><th>Checked</th></tr></thead><tbody>{rows}</tbody></table></div>{honest()}{checked()}"""
    page("/how-we-check/", "How We Check Tax Facts and Sources", f"How {SITE} sources 2026 IRS figures and Kalshi and Polymarket facts, and how it handles unsettled questions.", body,
         [("Home", "/"), ("How we check facts", "/how-we-check/")], None, priority="0.3")

def build_about():
    body = f"""<h1>About {SITE}</h1><p>{SITE} gives a rough 2026 federal tax estimate for prediction-market results under a treatment assumption you choose, with official sources for each rule. It's run by {OPERATOR}.</p>
<h2>What it isn't</h2><p>{e(DISCLAIMER)} It doesn't promote trading: {e(NO_PROMO)}</p>
<h2>Independence</h2><p>{e(TRADEMARKS)} No venue pays us and there are no affiliate links. See our <a href="/disclosure/">disclosure</a>.</p>
<h2>Adults only</h2><p>{e(AGE)}</p><h2>Contact</h2><p><a href="mailto:{EMAIL}">{EMAIL}</a></p>"""
    page("/about/", "About", f"About {SITE}: rough prediction-market tax estimates with official sources, run by {OPERATOR}.", body, [("Home", "/"), ("About", "/about/")],
         [{"@context": "https://schema.org", "@type": "AboutPage", "name": "About", "url": BASE + "/about/", "publisher": ORG}], priority="0.3", ogtype="website")

def build_disclosure():
    body = f"""<h1>Disclosure</h1><p class="small">Effective {UPDATED_TXT}.</p>
<p>{SITE} is run by {OPERATOR}.</p><ul>
<li>We have no relationship with Kalshi, Polymarket, any tax preparer or any tax software company. No one pays us for anything on this site.</li>
<li>There are no affiliate or referral links, no referral codes and no links to sign-up pages.</li>
<li>We don't show odds, picks or trading suggestions.</li>
<li>We don't run ads or collect emails.</li></ul><p>Questions: <a href="mailto:{EMAIL}">{EMAIL}</a>.</p>"""
    page("/disclosure/", "Disclosure", f"{SITE} has no affiliate or referral links and no relationship with any prediction market or tax company.", body, [("Home", "/"), ("Disclosure", "/disclosure/")], None, priority="0.2", ogtype="website")

def build_privacy():
    body = f"""<h1>Privacy Policy</h1><p class="small">Effective {UPDATED_TXT}.</p>
<p>This policy covers {SITE} (the "site"), run by {OPERATOR} ("we", "us"). It is written to meet the California Consumer Privacy Act (as amended by the CPRA) and the California Online Privacy Protection Act.</p>
<h2>The short version</h2><ul><li>No accounts, no forms, no email collection.</li><li><strong>No cookies</strong>, no analytics, no ad pixels, no tracking. That's why there's no cookie banner.</li>
<li>The estimator runs entirely in your browser. The numbers you type are not sent to us or stored.</li>
<li>If you load a CSV file, your browser reads it locally. It is never uploaded, stored or sent anywhere, and it's discarded when you close or reload the page.</li>
<li>We don't sell or share personal information or use it for targeted ads.</li></ul>
<h2>What is collected</h2><p>Our host (Cloudflare) receives standard technical data whenever any website is visited, such as IP address, browser type, the page requested and the time, to deliver pages and protect against abuse. We don't use it to identify or profile you. CCPA categories: identifiers (IP address) and internet activity (pages requested), for security and operating the site only. Your financial figures and files are not part of this data.</p>
<h2>Email</h2><p>We don't collect emails. If you email us, we use your message only to reply. Please don't email us tax documents.</p>
<h2>Links</h2><p>Pages link to official IRS, CFTC, U.S. Code, Kalshi and Polymarket pages, which have their own privacy policies.</p>
<h2>Children</h2><p>The site is for adults and is not directed to children under 13. We don't knowingly collect personal information from children under 13 (COPPA). If you believe a child has sent us personal information, email us and we'll delete it.</p>
<h2>Your California rights</h2><p>California residents may ask to know, delete or correct personal information we hold, and to opt out of sale or sharing (we do neither). We won't treat you differently for asking. Email <a href="mailto:{EMAIL}">{EMAIL}</a>; an authorized agent may ask for you, and we may need to verify the request. We don't track, so Do Not Track and Global Privacy Control signals have nothing to switch off.</p>
<h2>Changes</h2><p>We'll post changes here with a new effective date.</p><h2>Contact</h2><p>{OPERATOR}, <a href="mailto:{EMAIL}">{EMAIL}</a>.</p>"""
    page("/privacy/", "Privacy Policy", f"Privacy policy for {SITE}: no forms, cookies or tracking; the estimator and CSV loader run only in your browser. CCPA and COPPA details.", body, [("Home", "/"), ("Privacy", "/privacy/")], None, priority="0.2", ogtype="website")

def build_terms():
    body = f"""<h1>Terms of Use</h1><p class="small">Effective {UPDATED_TXT}.</p>
<p>These terms apply to {SITE} (the "site"), run by {OPERATOR}. By using the site you agree to them.</p>
<h2>Not advice; no reliance</h2><p>Everything on the site, including the estimator, summaries and explanations, is general information and a rough estimate, not tax, legal or financial advice. {e(DISCLAIMER)} Don't rely on the site to prepare or file a return, make a payment, or decide how any income is treated; you are responsible for your tax filings and decisions. No CPA, enrolled agent or attorney relationship is created by using the site.</p>
<h2>Estimates and sources</h2><p>Estimates depend on the figures you enter and the treatment assumption you choose, and leave out many rules (including credits, AMT, net investment income tax, self-employment tax, phase-outs, carryovers and state rules). Tax law, IRS guidance and venue policies can change. We make no promise that any figure, rule summary or calculation is complete, current or error-free, and we may change or remove content at any time.</p>
<h2>No gambling or trading promotion</h2><p>The site doesn't promote, recommend or facilitate trading or betting. {e(NO_PROMO)} {e(AGE)}</p>
<h2>Trademarks and no affiliation</h2><p>{e(TRADEMARKS)}</p>
<h2>Acceptable use</h2><p>Don't scrape the site in bulk, overload it, or present its content as IRS, CFTC or venue guidance. Content is &copy; {OPERATOR}.</p>
<h2>Disclaimer and limits</h2><p>The site is provided "as is" and "as available," without warranties of any kind, to the extent the law allows. To the extent the law allows, {OPERATOR} is not liable for any indirect, incidental or consequential loss, or any tax, penalty, interest or other loss arising from reliance on site content or estimates. Our total liability for any claim about this free site is limited to $0, or the lowest amount the law allows.</p>
<h2>Law</h2><p>These terms are governed by the laws of the State of California, without regard to conflict-of-law rules.</p><h2>Contact</h2><p><a href="mailto:{EMAIL}">{EMAIL}</a>.</p>"""
    page("/terms/", "Terms of Use", f"Terms of use for {SITE}: estimates only, not tax, legal or financial advice, no reliance, no affiliation with any venue.", body, [("Home", "/"), ("Terms", "/terms/")], None, priority="0.2", ogtype="website")

def build_404():
    global PAGES
    keep = list(PAGES)
    page("/404.html", "Page not found", "This page could not be found.", '<h1>Page not found</h1><p>Try the <a href="/#estimator">estimator</a> or the <a href="/tax-treatment/">treatment options</a>.</p>')
    PAGES = keep
    fp = os.path.join(DIST, "404.html"); s = open(fp).read().replace('content="index,follow,max-image-preview:large"', 'content="noindex"'); open(fp, "w").write(s)

HEADERS = """/*
  Content-Security-Policy: default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; font-src 'self'; connect-src 'self'; manifest-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'; object-src 'none'; upgrade-insecure-requests
  Strict-Transport-Security: max-age=31536000; includeSubDomains
  X-Content-Type-Options: nosniff
  X-Frame-Options: DENY
  Referrer-Policy: strict-origin-when-cross-origin
  Permissions-Policy: accelerometer=(), camera=(), geolocation=(), gyroscope=(), magnetometer=(), microphone=(), payment=(), usb=(), browsing-topics=(), interest-cohort=()
  Cross-Origin-Opener-Policy: same-origin

/404.html
  X-Robots-Tag: noindex

/404
  X-Robots-Tag: noindex

/assets/*
  Cache-Control: public, max-age=3600

/data/*
  Cache-Control: public, max-age=3600

/og/*
  Cache-Control: public, max-age=86400

/llms.txt
  Content-Type: text/plain; charset=utf-8

https://:version.{proj}.pages.dev/*
  X-Robots-Tag: noindex
"""

HEADERS = HEADERS

def build_static():
    os.makedirs(os.path.join(DIST, "assets"), exist_ok=True); os.makedirs(os.path.join(DIST, "data"), exist_ok=True)
    for f in ("style.css", "calc.js"):
        shutil.copy(os.path.join(ROOT, "assets", f), os.path.join(DIST, "assets", f))
    pub = {k: v for k, v in DATA.items() if k != "_readme"}
    open(os.path.join(DIST, "assets", "tax-data.js"), "w", encoding="utf-8").write("window.PT_TAX = " + json.dumps(pub, ensure_ascii=False) + ";\n")
    json.dump(pub, open(os.path.join(DIST, "data", "tax.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    open(os.path.join(DIST, "favicon.svg"), "w").write('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="14" fill="#23343f"/><path d="M18 46h28M22 40V28M32 40V20M42 40V32" stroke="#f2c14e" stroke-width="5" stroke-linecap="round"/></svg>')
    proj = BASE.split("//")[1].split(".")[0]
    open(os.path.join(DIST, "_headers"), "w").write(HEADERS.replace("{proj}", proj))
    open(os.path.join(DIST, "robots.txt"), "w").write(f"User-agent: *\nAllow: /\n\nSitemap: {BASE}/sitemap.xml\n")
    urls = "".join(f"<url><loc>{BASE}{p}</loc><lastmod>{LASTMOD.get(p, UPDATED)}</lastmod><priority>{pr}</priority></url>\n" for p, pr in PAGES)
    open(os.path.join(DIST, "sitemap.xml"), "w").write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + urls + "</urlset>\n")
    llms = [f"# {SITE}", "", f"> Rough 2026 US federal tax estimates for prediction-market (Kalshi, Polymarket) results under a user-chosen treatment assumption (ordinary income, gambling winnings and losses, or Section 1256 60/40), with IRS, CFTC and venue sources checked {UPDATED_TXT}. Not tax advice. Run by {OPERATOR}; not affiliated with any venue.", "",
            "## Pages", "", f"- [Estimator]({BASE}/)", f"- [Treatment assumptions]({BASE}/tax-treatment/)", f"- [2026 gambling loss limit]({BASE}/gambling-loss-limit-2026/)", f"- [2026 brackets]({BASE}/2026-tax-brackets/)",
            f"- [Kalshi tax documents]({BASE}/kalshi-taxes/)", f"- [Polymarket and US users]({BASE}/polymarket-taxes/)", f"- [State income tax rates]({BASE}/state-tax/)", f"- [CSV help]({BASE}/csv-help/)", f"- [Figures (JSON)]({BASE}/data/tax.json)",
            "", "## Optional", "", f"- [How we check facts]({BASE}/how-we-check/)", f"- [About]({BASE}/about/)", f"- [Privacy]({BASE}/privacy/)", f"- [Terms]({BASE}/terms/)", ""]
    open(os.path.join(DIST, "llms.txt"), "w").write("\n".join(llms))

def main():
    if os.path.isdir(DIST): shutil.rmtree(DIST)
    os.makedirs(DIST)
    build_home(); build_treatment(); build_loss_limit(); build_brackets(); build_kalshi(); build_polymarket(); build_csv(); build_states()
    LASTMOD.update({"/": STATE_CHECKED, "/csv-help/": STATE_CHECKED, "/how-we-check/": STATE_CHECKED})
    build_method(); build_about(); build_disclosure(); build_privacy(); build_terms(); build_404(); build_static()
    print(f"built {len(PAGES)} pages into {os.path.abspath(DIST)}")

if __name__ == "__main__":
    main()
