"""List active customers with their balance.

    set SAGE100_MAE=C:\\Sage\\Data\\BIJOU.mae
    py -3.12-32 examples/accounting/list_customers.py

Status: illustrative until verified on a real installation.
"""

import os
import sys

from sage100 import Credentials, Sage100Error, open_accounting
from sage100.modules.accounting import TiersType

path = os.environ.get("SAGE100_MAE")
if not path:
    sys.exit("Set SAGE100_MAE to the path of a .mae file.")

try:
    with open_accounting(path, credentials=Credentials.from_env()) as cpta:
        customers = cpta.third_parties.query_type_numero_order_numero(
            TiersType.CLIENT, "", "ZZZZZZZZZZZZZZZZZ"
        )
        print(f"{len(customers)} customers")
        for tiers in customers:
            if tiers.ct_sommeil:
                continue
            customer = cpta.customers.read(tiers.ct_num)
            city = customer.adresse.ville if customer.adresse else ""
            name = customer.ct_intitule
            print(f"{customer.ct_num:<17} {name:<35} {city:<20} {customer.solde():>12.2f}")
except Sage100Error as exc:
    sys.exit(f"Failed: {exc}")
