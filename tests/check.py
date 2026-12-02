#!/usr/bin/env python3
"""Checks for Prediction Tax Estimator: crawl + headers + SEO + JSON-LD + CSP-safety + banned-term/secret/promo scan +
official-source reachability (and nothing else external) + disclaimers + fact sourcing. Browser test: tests/calc_check.py.
Usage: python3 tests/check.py [base_url] [--prod https://<project>.pages.dev]
Default base http://127.0.0.1:8798 (npx wrangler pages dev dist --port 8798, which applies _headers)."""
import glob, json, os, re, sys, time, urllib.request, urllib.error
from html.parser import HTMLParser
from urllib.parse import urljoin, urlparse
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from content import DATA, CHECKED_TXT, STATE_CHECKED_TXT
SOURCE_URLS = {v["url"] for v in DATA["sources"].values()}
# Hosts that sometimes rate-limit (429) or block scripted link checks; their pages were read with a normal fetch on the check date.
BOT_BLOCKED_HOSTS = {"polymarket.com", "help.polymarket.com", "help.kalshi.com", "www.cftc.gov"}

args = [a for a in sys.argv[1:] if not a.startswith("--")]
BASE = (args[0] if args else "http://127.0.0.1:8798").rstrip("/")
PROD = os.environ.get("SITE_BASE", "https://prediction-tax.pages.dev").rstrip("/")
DIST = os.path.join(os.path.dirname(__file__), "..", "dist")
fails, notes = [], []
def fail(m): fails.append(m)

def get(url, method="GET"):
    req = urllib.request.Request(url, method=method, headers={"User-Agent": "Mozilla/5.0 (prediction-tax linkcheck; support@liteflow.app)"})
    try:
        with urllib.request.urlopen(req, timeout=25) as r:
            return r.status, dict((k.lower(), v) for k, v in r.headers.items()), (r.read() if method == "GET" else b"")
    except urllib.error.HTTPError as ex:
        return ex.code, dict((k.lower(), v) for k, v in ex.headers.items()), b""

class P(HTMLParser):
    def __init__(s):
        super().__init__(); s.links = []; s.scripts = []; s.meta = {}; s.canon = None; s.title = ""; s._t = False; s._ld = False; s.ld = []; s.styleattr = 0; s.handlers = 0; s.h1 = 0; s.forms = 0
    def handle_starttag(s, tag, a):
        a = dict(a)
        if "style" in a: s.styleattr += 1
        if any(k.startswith("on") for k in a): s.handlers += 1
        if tag == "form": s.forms += 1
        if tag == "a" and a.get("href"): s.links.append(a["href"])
        if tag == "link" and a.get("href"):
            s.links.append(a["href"])
            if a.get("rel") == "canonical": s.canon = a["href"]
        if tag == "script":
            if a.get("type") == "application/ld+json": s._ld = True
            elif a.get("src"): s.links.append(a["src"])
            else: s.scripts.append("inline")
        if tag == "img" and a.get("src"): s.links.append(a["src"])
        if tag == "meta": s.meta[a.get("property") or a.get("name")] = a.get("content")
        if tag == "title": s._t = True
        if tag == "h1": s.h1 += 1
    def handle_endtag(s, tag):
        if tag == "title": s._t = False
        if tag == "script": s._ld = False
    def handle_data(s, d):
        if s._t: s.title += d
        if s._ld: s.ld.append(d)

REQ_HEADERS = {"content-security-policy": "frame-ancestors 'none'", "strict-transport-security": "max-age=31536000; includeSubDomains",
               "x-content-type-options": "nosniff", "referrer-policy": "strict-origin-when-cross-origin", "permissions-policy": "camera=()",
               "x-frame-options": "DENY", "cross-origin-opener-policy": "same-origin"}

# 1. sitemap + robots
st, h, body = get(BASE + "/sitemap.xml")
locs = re.findall(r"<loc>([^<]+)</loc>", body.decode())
if st != 200 or not locs: fail("sitemap missing")
if any(not l.startswith(PROD + "/") for l in locs): fail("sitemap has URLs outside " + PROD)
st, h, rb = get(BASE + "/robots.txt"); rb = rb.decode()
if [l for l in rb.splitlines() if l.lower().startswith("disallow") and l.strip() != "Disallow:"]: fail("robots has a Disallow (should list no private paths)")
if f"Sitemap: {PROD}/sitemap.xml" not in rb: fail("robots sitemap line")

pages = [l.replace(PROD, BASE) for l in locs]
seen, ext, titles, checked = set(), set(), {}, 0
queue = list(pages)
while queue:
    u = queue.pop(0)
    if u in seen: continue
    seen.add(u)
    st, h, b = get(u)
    checked += 1
    if st != 200: fail(f"{st} {u}"); continue
    for k, must in REQ_HEADERS.items():
        if must not in h.get(k, ""): fail(f"header {k} missing/weak on {u}")
    if "x-powered-by" in h: fail(f"x-powered-by on {u}")
    if "set-cookie" in h: fail(f"cookie set on {u}")
    ctype = h.get("content-type", "")
    if "text/html" not in ctype: continue
    p = P(); p.feed(b.decode("utf-8"))
    path = urlparse(u).path
    if p.scripts: fail(f"inline script on {path}")
    if p.styleattr: fail(f"style attr on {path}")
    if p.handlers: fail(f"inline handler on {path}")
    if p.forms: fail(f"<form> on {path}")
    if p.h1 != 1: fail(f"h1 count {p.h1} on {path}")
    for m in ("description", "og:title", "og:description", "og:image", "og:url", "twitter:card"):
        if not p.meta.get(m): fail(f"missing meta {m} on {path}")
    if p.meta.get("og:image") != PROD + "/og/og-default.png": fail(f"og:image base on {path}")
    if p.canon != PROD + path: fail(f"canonical {p.canon} on {path}")
    if not (20 <= len(p.title) <= 65): notes.append(f"title length {len(p.title)} on {path}: {p.title}")
    if p.title in titles: fail(f"duplicate title {p.title}: {path} & {titles[p.title]}")
    titles[p.title] = path
    if len(p.meta.get("description", "")) > 170: notes.append(f"description {len(p.meta['description'])} chars on {path}")
    for blk in p.ld:
        try: json.loads(blk)
        except Exception as ex: fail(f"bad JSON-LD on {path}: {ex}")
    if path != "/" and not any('"BreadcrumbList"' in x for x in p.ld): fail(f"no breadcrumb LD on {path}")
    for l in p.links:
        if l.startswith(("mailto:", "#", "data:")): continue
        full = urljoin(u, l)
        if full.startswith(PROD): full = full.replace(PROD, BASE)
        if full.startswith(BASE):
            full = full.split("#")[0].split("?")[0]
            if full not in seen: queue.append(full)
        else:
            ext.add(full)

for a in ("/og/og-default.png", "/favicon.svg", "/assets/style.css", "/assets/calc.js", "/assets/tax-data.js", "/data/tax.json", "/llms.txt"):
    st, h, b = get(BASE + a)
    if st != 200: fail(f"{st} {a}")

# 2. external links: official sources + the Local Rules funnel must answer 200 (bot-blocking boards noted)
ext_ok = {}
def get_ext(x):
    last = None
    for i in range(3):
        try:
            st = get(x)[0]
            if st == 200: return st
            last = st
        except Exception as ex: last = f"error {ex}"
        time.sleep(2 * (i + 1))
    return last
for x in sorted({u.split("#")[0] for u in ext}):
    st = get_ext(x); ext_ok[x] = st
    if st != 200:
        if st in (403, 429, 500) and urlparse(x).hostname in BOT_BLOCKED_HOSTS: notes.append(f"external {st} (board blocks scripts; read via fetcher on check date) {x}")
        else: fail(f"external {st} {x}")
for x in ext:
    if x.split("#")[0] not in SOURCE_URLS: fail(f"external link not in the official source list: {x}")
if any("rules.liteflow.app" in x for x in ext): fail("links to rules.liteflow.app (no public DNS)")

# 3. 404s and exposed files
for pth in ("/nope-does-not-exist/", "/.git/HEAD", "/.git/config", "/package.json", "/package-lock.json", "/.env", "/.env.local", "/.dev.vars", "/wrangler.toml",
            "/src/build.py", "/src/content.py", "/src/tax.json", "/src/calc.py", "/src/pdfgen.py", "/scripts/check_sources.py", "/tests/calc_check.py", "/tests/check.py", "/research/notes.md", "/research/raw/", "/REPORT.md", "/marketing/", "/marketing/social-drafts.md", "/assets/calc.js.map", "/node_modules/"):
    st, h, b = get(BASE + pth)
    if st != 404: fail(f"{pth} returned {st}")
st, h, b = get(BASE + "/404.html")
if "noindex" not in h.get("x-robots-tag", ""): fail("no X-Robots-Tag noindex on /404.html")

# 4. static scans of dist
bad_words = [r"sk_live_", r"sk_test_", r"whsec_", r"sb_secret_", r"service_role", r"eyJhbGci", r"rules\.liteflow\.app",
             r"google-analytics", r"gtag\(", r"document\.cookie", r"localstorage", r"sessionstorage", r"innerhtml", r"fetch\(", r"xmlhttprequest", r"sourcemappingurl",
             r"guaranteed", r"<img", r"\?ref=", r"utm_", r"[?&]tag=", r"affiliate_id", r"/signup", r"/sign-up", r"kalshi\.com/(sign|ref|invite)", r"polymarket\.com/(\?|sign|ref|invite)", r"polymarket\.us",
             r"\bbet (more|now|big)", r"sign up (now|today|here)", r"promo code", r"use code\b", r"referral code[:\s]+[a-z0-9]", r"free bet", r"deposit (bonus|match)", r"\bbest odds", r"\bour picks\b", r"\bsure thing", r"\block of the",
             r"\byou owe\b", r"\byou will owe\b", r"(does not|doesn't|do not|don't) withhold", r"irs (approved|endorsed)", r"(kalshi|polymarket)[- ](approved|endorsed|partner)", r"official (kalshi|polymarket|irs) (site|partner|calculator)",
             r"is (definitely|clearly) (taxed|treated) as", r"the correct treatment is", r"buckfix", r"tinsel", r"hearthside"]
for root, _, files in os.walk(DIST):
    for f in files:
        fp = os.path.join(root, f)
        if f.endswith((".png",)): continue
        try: t = open(fp, encoding="utf-8").read().lower()
        except UnicodeDecodeError: t = open(fp, "rb").read().decode("latin-1").lower()
        for w in bad_words:
            if re.search(w, t): fail(f"banned term /{w}/ in {os.path.relpath(fp, DIST)}")
        if f.endswith(".map"): fail(f"source map shipped: {f}")

# 5. disclaimers + funnel + honesty copy
for fp in glob.glob(os.path.join(DIST, "**", "*.html"), recursive=True):
    t = open(fp, encoding="utf-8").read(); rel = os.path.relpath(fp, DIST)
    if "Diamond Ray Inc" not in t: fail(f"no operator on {rel}")
    if "support@liteflow.app" not in t: fail(f"no contact on {rel}")
    if "not affiliated with, endorsed by or sponsored by Kalshi, Polymarket, the IRS or the CFTC" not in t: fail(f"no trademark/affiliation line in {rel}")
    if "Not tax, legal or financial advice" not in t or "CPA or enrolled agent" not in t: fail(f"no prominent not-advice banner in {rel}")
    if "18 or older" not in t: fail(f"no adults-only line in {rel}")
    if 'type="email"' in t: fail(f"email input on {rel}")
    if "data-calc" in t and ("/assets/calc.js" not in t or "/assets/tax-data.js" not in t): fail(f"estimator without scripts on {rel}")
    if rel not in ("404.html", "privacy/index.html", "terms/index.html", "disclosure/index.html", "about/index.html") and f"hecked {CHECKED_TXT}" not in t and f"sources on {CHECKED_TXT}" not in t and not (rel.startswith("state-tax/") and f"hecked {STATE_CHECKED_TXT}" in t):
        fail(f"no checked date on {rel}")
    if re.search(r"\$\d", t) and 'class="src"' not in t and rel not in ("404.html", "privacy/index.html", "terms/index.html", "disclosure/index.html", "about/index.html", "how-we-check/index.html"): fail(f"dollar figures without sources on {rel}")
home = open(os.path.join(DIST, "index.html"), encoding="utf-8").read()
for w in ('id="estimator"', 'id="csv-file"', 'id="o-summary"', "never uploaded, stored or sent anywhere", "Treated as gambling winnings and losses", "Treated as Section 1256 contracts (60/40)", "Treated as ordinary income (net gain)"):
    if w not in home: fail(f"home missing {w}")
tr = open(os.path.join(DIST, "tax-treatment", "index.html"), encoding="utf-8").read()
for w in ("We found no IRS guidance written specifically for event contracts", "We don't say which is correct", "don't say whether any prediction-market contract is a section 1256 contract"):
    if w not in tr: fail(f"treatment page missing: {w}")
for k, v in DATA["sources"].items():
    if not any(v["url"].replace("&", "&amp;") in open(fp, encoding="utf-8").read() for fp in glob.glob(os.path.join(DIST, "**", "*.html"), recursive=True)): fail(f"source {k} not cited anywhere")
br = open(os.path.join(DIST, "2026-tax-brackets", "index.html"), encoding="utf-8").read()
for w in ("$16,100", "$32,200", "$24,150", "$640,600", "$768,700", "$384,350", "$192,979.25", "$206,583.50", "$191,171", "$103,291.75"):
    if w not in br: fail(f"brackets page missing {w}")
ch = open(os.path.join(DIST, "csv-help", "index.html"), encoding="utf-8").read()
for w in ("never leaves your device", "not uploaded, stored or sent anywhere", "header row"):
    if w not in ch: fail(f"csv-help missing {w}")
pv = open(os.path.join(DIST, "privacy", "index.html"), encoding="utf-8").read()
for w in ("No cookies", "COPPA", "California Consumer Privacy Act", "under 13", "never uploaded, stored or sent anywhere"):
    if w not in pv: fail(f"privacy page missing {w}")
tm = open(os.path.join(DIST, "terms", "index.html"), encoding="utf-8").read()
for w in ("no reliance", "not tax, legal or financial advice", "Don't rely on the site", "No gambling or trading promotion", "Trademarks and no affiliation", "18 or older"):
    if w not in tm: fail(f"terms page missing {w}")
dc = open(os.path.join(DIST, "disclosure", "index.html")).read()
for w in ("no affiliate or referral links", "no referral codes", "odds, picks", "Diamond Ray Inc"):
    if w not in dc: fail(f"disclosure page missing {w}")
# 6. state-rate pages, CSV presets, summary download (upgrade of 2026-11-26)
sp = os.path.join(DIST, "state-tax")
idx = open(os.path.join(sp, "index.html"), encoding="utf-8").read()
slugs = {"az": "arizona", "fl": "florida", "il": "illinois", "in": "indiana", "nc": "north-carolina", "pa": "pennsylvania"}
if set(DATA["stateRates"]) != set(slugs): fail("stateRates keys differ from the tested slugs")
for code, d in DATA["stateRates"].items():
    pg = open(os.path.join(sp, slugs[code], "index.html"), encoding="utf-8").read()
    src = DATA["sources"][d["source"]]
    if src["url"] not in pg: fail(f"state page {code} missing its official source link")
    if f'href="/?state={code}#estimator"' not in pg: fail(f"state page {code} missing the estimator pre-fill link")
    if f"Use {d['rate']:g}% in the estimator" not in pg: fail(f"state page {code} missing rate button text")
    if f"checked {STATE_CHECKED_TXT}" not in pg: fail(f"state page {code} missing its check date")
    if "not a" not in pg or "return" not in pg: fail(f"state page {code} missing the not-a-state-return caveat")
    if f"/state-tax/{slugs[code]}/" not in idx: fail(f"state index missing {code}")
if "county" not in open(os.path.join(sp, "indiana", "index.html"), encoding="utf-8").read().lower(): fail("Indiana page must mention county income taxes are not included")
for pat in (r"sportsbook", r"draftkings", r"fanduel", r"betmgm", r"\bodds\b.*\bbet\b"):
    if re.search(pat, idx.lower()): fail(f"banned sportsbook term on state index: {pat}")
if sum(1 for l in locs if "/state-tax/" in l) != 7: fail("sitemap should list 7 state-tax URLs")
if "/state-tax/" not in open(os.path.join(DIST, "llms.txt")).read(): fail("llms.txt missing state-tax")
for w in ('id="csv-preset"', 'id="btn-download"', 'href="/state-tax/"', 'id="state-note"'):
    if w not in home: fail(f"home missing {w}")
for k in DATA["csvPresets"]:
    if f'value="{k}"' not in home: fail(f"home missing preset {k}")
for w in ("Column presets (optional)", "no Polymarket preset", "Download the summary", "don't publish the column list"):
    if w.lower() not in ch.lower(): fail(f"csv-help missing {w}")
hw = open(os.path.join(DIST, "how-we-check", "index.html"), encoding="utf-8").read()
if "State income tax rates come only from each state" not in hw or STATE_CHECKED_TXT not in hw: fail("how-we-check missing state sourcing")
cj = open(os.path.join(DIST, "assets", "calc.js"), encoding="utf-8").read()
if re.search(r"localstorage|sessionstorage|document\.cookie|fetch\(|xmlhttprequest|sendbeacon", cj.lower()): fail("calc.js uses network/storage APIs")

hd = open(os.path.join(DIST, "_headers")).read()
if "https://:version." not in hd or "X-Robots-Tag: noindex" not in hd: fail("_headers missing preview noindex")
if os.path.isdir(os.path.join(DIST, "functions")) or os.path.exists(os.path.join(DIST, "_worker.js")): fail("Functions/worker present; site must be static")

print(f"checked {checked} internal URLs ({len(pages)} in sitemap), {len(ext)} external links")
for x, s in ext_ok.items(): print(f"  ext {s} {x}")
for n in notes: print("  note:", n)
if fails:
    print(f"FAIL ({len(fails)})"); [print("  -", f) for f in fails]; sys.exit(1)
print("PASS")

