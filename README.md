# Prediction Market Tax Estimator

A rough 2026 US federal tax estimator for prediction-market results. Enter totals or load a CSV that is read only in your browser, pick a treatment assumption, and get an estimate plus a plain-text summary for a tax professional.

A free tool from [Diamond Ray Inc](mailto:support@liteflow.app). Questions and corrections: support@liteflow.app.

## Local Rules API

The rules data behind several Diamond Ray tools comes from **[Local Rules API](https://local-rules.vercel.app/)**, a citation-backed lookup of local business rules from official government sources (read-only public endpoint: `https://local-rules.vercel.app/v1/`). This repository links back to it so you can look up the same kind of records for your own city.

## Disclaimer: accuracy and no reliance

This tool gives general, informational estimates only. It is not tax, legal or accounting advice. Tax rules change and depend on your facts. Verify with the official sources linked in the app and a qualified tax professional before relying on any result.

Everything here is provided "as is", without warranty of any kind (see the LICENSE). Diamond Ray Inc and the contributors are not liable for decisions made using this software or its data.

## Trademarks and affiliation

Company, product and brand names are the property of their owners and are used only to identify the things being discussed. This project is not affiliated with, endorsed by or sponsored by Kalshi, Polymarket, the IRS or the CFTC. No third-party logos or trademarked artwork are included.

## Data and sources

| File | What it is |
|---|---|
| `src/tax.json` | 2026 US federal tax parameters and state-treatment notes from IRS, CFTC, US Code and state revenue department pages, plus Kalshi and Polymarket help pages for how they report. |

Licensing of the data: US federal government works are in the public domain. State pages are cited by link and summarized in our own words. Prices and terms are facts read from each company's public pages on the dates shown in the data. Descriptions are written in our own words. No company logos, images, screenshots or marketing copy are included.

## Run it

Needs Python 3.10+ and (for the tests only) Node 18+. The build uses the Python standard library only.

```bash
cd src && python3 build.py      # writes the static site to dist/
cd .. && python3 -m http.server 8000 --directory dist   # open http://127.0.0.1:8000
```

Optional:
- `cd src && python3 pdfgen.py` renders the PDF downloads and social image (needs `pip install playwright` and a Chrome/Chromium install).

## Tests

- browser checks such as `python3 tests/calc_check.py http://127.0.0.1:8000` or `tests/e2e_check.py` (need `pip install playwright`, a running local server, and the build above; each file's header shows its default port)
- `python3 tests/check.py http://127.0.0.1:PORT` crawls the built site (headers, SEO, links, banned-string scan). It expects Cloudflare Pages-style `_headers`, so run it against `npx wrangler pages dev dist --port PORT`; some checks also request third-party sites.

## Data refresh scripts

`scripts/` has manual helpers that re-read the cited public pages and report differences. Run them by hand; nothing here runs on a schedule.

## License

MIT. See [LICENSE](LICENSE). Copyright (c) 2026 Diamond Ray Inc.
