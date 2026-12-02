"""Content constants for Prediction Tax Estimator (traffic build #10). Facts live in tax.json with their sources."""
import json, os
DATA = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "tax.json")))
CHECKED = DATA["checked"]
CHECKED_TXT = "November 30, 2026"
DATA["checkedText"] = CHECKED_TXT
STATE_CHECKED = DATA["stateRatesChecked"]
STATE_CHECKED_TXT = "November 26, 2026"
OPERATOR = "Diamond Ray Inc"
EMAIL = "support@liteflow.app"
SRC = {k: (v["title"], v["url"], v["publisher"]) for k, v in DATA["sources"].items()}
DISCLAIMER = ("Estimates only. This is not tax, legal or financial advice. Results are rough federal estimates based on totals you enter and an assumption you choose; "
              "they leave out many rules. Confirm with a CPA or enrolled agent before you file or pay.")
TRADEMARKS = ("Kalshi and Polymarket are trademarks of their respective owners and are named only to identify them. "
              "We're not affiliated with, endorsed by or sponsored by Kalshi, Polymarket, the IRS or the CFTC.")
AGE = ("For adults only. Kalshi's help center says you must be 18 or older to open an account, and Polymarket's terms for polymarket.com say it is "
       "intended only for users 18 or older.")
NO_PROMO = "We don't link to sign-ups, use referral codes, or show odds or picks."
