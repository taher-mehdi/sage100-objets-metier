"""Accounting (Comptabilité) business objects, read-only in this version.

Obtain the factories from an open :class:`~sage100.AccountingApplication`::

    with open_accounting(path) as cpta:
        cpta.journals  # JournalFactory
        cpta.accounts  # GeneralAccountFactory
        cpta.third_parties  # ThirdPartyFactory
        cpta.customers  # CustomerFactory
        cpta.suppliers  # SupplierFactory
        cpta.currencies  # CurrencyFactory
        cpta.taxes  # TaxFactory
"""

from sage100.modules.accounting.accounts import GeneralAccount, GeneralAccountFactory
from sage100.modules.accounting.currencies import Currency, CurrencyFactory
from sage100.modules.accounting.enums import (
    ClientEncoursCtrlType,
    CompteGReportType,
    CompteGType,
    DeviseMode,
    JournalNumPieceType,
    JournalRapproType,
    JournalType,
    TaxeProvenanceType,
    TaxeSensType,
    TaxeTauxType,
    TaxeType,
    TiersType,
)
from sage100.modules.accounting.journals import Journal, JournalFactory
from sage100.modules.accounting.taxes import Tax, TaxFactory
from sage100.modules.accounting.third_parties import (
    Customer,
    CustomerFactory,
    Supplier,
    SupplierFactory,
    ThirdParty,
    ThirdPartyFactory,
    TradingPartner,
)

__all__ = [
    "ClientEncoursCtrlType",
    "CompteGReportType",
    "CompteGType",
    "Currency",
    "CurrencyFactory",
    "Customer",
    "CustomerFactory",
    "DeviseMode",
    "GeneralAccount",
    "GeneralAccountFactory",
    "Journal",
    "JournalFactory",
    "JournalNumPieceType",
    "JournalRapproType",
    "JournalType",
    "Supplier",
    "SupplierFactory",
    "Tax",
    "TaxFactory",
    "TaxeProvenanceType",
    "TaxeSensType",
    "TaxeTauxType",
    "TaxeType",
    "ThirdParty",
    "ThirdPartyFactory",
    "TiersType",
    "TradingPartner",
]
