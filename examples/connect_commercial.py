"""Open a commercial company together with its accounting company.

    set SAGE100_GCM=C:\\Sage\\Data\\BIJOU.gcm
    set SAGE100_MAE=C:\\Sage\\Data\\BIJOU.mae
    py -3.12-32 examples/connect_commercial.py

Status: illustrative until verified on a real installation.
"""

import os
import sys

from sage100 import Credentials, Sage100Error, open_commercial

gcm, mae = os.environ.get("SAGE100_GCM"), os.environ.get("SAGE100_MAE")
if not gcm or not mae:
    sys.exit("Set SAGE100_GCM and SAGE100_MAE.")

try:
    with open_commercial(gcm, accounting_path=mae, credentials=Credentials.from_env()) as cial:
        print(f"Commercial open: {cial.is_open}; accounting open: {cial.accounting.is_open}")
except Sage100Error as exc:
    sys.exit(f"Failed: {exc}")
