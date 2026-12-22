"""Open an accounting company, print who is connected, and close it.

Configuration comes from environment variables so that no password is written
in source code:

    set SAGE100_MAE=C:\\Sage\\Data\\BIJOU.mae
    set SAGE100_USER=<Administrateur>
    set SAGE100_PASSWORD=
    py -3.12-32 examples/connect.py

Status: illustrative until verified on a real installation (see the
compatibility matrix in docs/compatibility.md).
"""

import os
import sys

from sage100 import Credentials, Sage100Error, open_accounting

path = os.environ.get("SAGE100_MAE")
if not path:
    sys.exit("Set SAGE100_MAE to the path of a .mae file.")

try:
    with open_accounting(path, credentials=Credentials.from_env()) as cpta:
        user = cpta.loggable
        print(f"Opened {cpta.name}")
        print(f"User: {user.user_name} (administrator: {user.is_administrator})")
except Sage100Error as exc:
    sys.exit(f"Failed: {exc}")
