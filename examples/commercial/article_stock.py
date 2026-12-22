"""Print stock figures for the articles of one family.

    set SAGE100_GCM=C:\\Sage\\Data\\BIJOU.gcm
    set SAGE100_MAE=C:\\Sage\\Data\\BIJOU.mae
    py -3.12-32 examples/commercial/article_stock.py BIJOUX

Status: illustrative until verified on a real installation.
"""

import os
import sys
from datetime import date

from sage100 import Credentials, Sage100Error, open_commercial
from sage100.modules.commercial import FamilleType

gcm, mae = os.environ.get("SAGE100_GCM"), os.environ.get("SAGE100_MAE")
if not gcm or not mae or len(sys.argv) != 2:
    sys.exit("Set SAGE100_GCM and SAGE100_MAE and pass a family code.")
family_code = sys.argv[1]

try:
    with open_commercial(gcm, accounting_path=mae, credentials=Credentials.from_env()) as cial:
        if not cial.families.exists(FamilleType.DETAIL, family_code):
            sys.exit(f"No detail family {family_code!r}.")
        family = cial.families.read(FamilleType.DETAIL, family_code)
        today = date.today()
        for article in cial.articles.query_famille(family):
            print(
                f"{article.ar_ref:<19} {article.ar_design:<35} "
                f"real={article.stock_reel():>8.2f} available={article.stock_dispo():>8.2f} "
                f"value={article.stock_valeur(today):>10.2f}"
            )
except Sage100Error as exc:
    sys.exit(f"Failed: {exc}")
