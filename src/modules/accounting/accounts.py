"""General accounts (``IBOCompteG3`` / ``IBOCompteGFactory3``)."""

from __future__ import annotations

from typing import TYPE_CHECKING

from sage100.modules.accounting.enums import CompteGReportType, CompteGType
from sage100.objects import (
    BoolField,
    DateField,
    EnumField,
    Factory,
    IntField,
    PersistentObject,
    RefField,
    SageCollection,
    StrField,
)

if TYPE_CHECKING:
    from sage100.modules.accounting.currencies import Currency
    from sage100.modules.accounting.taxes import Tax

__all__ = ["GeneralAccount", "GeneralAccountFactory"]


def _currency() -> type[Currency]:
    from sage100.modules.accounting.currencies import Currency

    return Currency


def _tax() -> type[Tax]:
    from sage100.modules.accounting.taxes import Tax

    return Tax


class GeneralAccount(PersistentObject):
    """A general ledger account (``IBOCompteG3``)."""

    __sage_interface__ = "IBOCompteG3"
    __sage_key__ = "cg_num"
    __slots__ = ()

    cg_num = StrField("CG_Num", "Account number.", writable=True)
    cg_intitule = StrField("CG_Intitule", "Title.", writable=True)
    cg_classement = StrField("CG_Classement", "Sort key.", writable=True)
    cg_raccourci = StrField("CG_Raccourci", "Shortcut.", writable=True)
    cg_type = EnumField("CG_Type", CompteGType, "Account type.", writable=True)
    cg_report = EnumField("CG_Report", CompteGReportType, "Carry-forward mode.", writable=True)
    cg_analytique = BoolField("CG_Analytique", "Analytical entry.", writable=True)
    cg_devise = BoolField("CG_Devise", "Currency entry.", writable=True)
    cg_echeance = BoolField("CG_Echeance", "Due-date entry.", writable=True)
    cg_lettrage = BoolField("CG_Lettrage", "Automatic matching.", writable=True)
    cg_lettragesaisie = BoolField("CG_LettrageSaisie", "Matching during entry.", writable=True)
    cg_quantite = BoolField("CG_Quantite", "Quantity entry.", writable=True)
    cg_regroup = BoolField("CG_Regroup", "Grouping.", writable=True)
    cg_sautpage = BoolField("CG_SautPage", "Page break (else line break).", writable=True)
    cg_sautligne = IntField("CG_SautLigne", "Number of lines to skip.", writable=True)
    cg_sommeil = BoolField("CG_Sommeil", "Dormant (inactive).", writable=True)
    cg_tiers = BoolField("CG_Tiers", "Third-party entry.", writable=True)
    cg_datecreate = DateField("CG_DateCreate", "Creation date.")
    devise = RefField("Devise", _currency, "Currency.", writable=True)
    taxe = RefField("Taxe", _tax, "Associated tax.", writable=True)


class GeneralAccountFactory(Factory[GeneralAccount]):
    """General accounts of an accounting company (``IBOCompteGFactory3``)."""

    __sage_interface__ = "IBOCompteGFactory3"
    item_type = GeneralAccount
    __slots__ = ()

    def exists(self, number: str) -> bool:
        """Whether account ``number`` exists (``ExistNumero``)."""
        return self._exists("ExistNumero", number)

    def read(self, number: str) -> GeneralAccount:
        """Read account ``number`` (``ReadNumero``)."""
        return self._read("ReadNumero", number)

    def list_order_classement(self) -> SageCollection[GeneralAccount]:
        """All accounts sorted by sort key (``ListOrderClassement``)."""
        return self._collection("ListOrderClassement")

    def list_order_type(self) -> SageCollection[GeneralAccount]:
        """All accounts sorted by type (``ListOrderType``)."""
        return self._collection("ListOrderType")

    def query_actif_order_classement(self) -> SageCollection[GeneralAccount]:
        """Active accounts sorted by sort key (``QueryActifOrderClassement``)."""
        return self._collection("QueryActifOrderClassement")

    def query_actif_order_numero(self) -> SageCollection[GeneralAccount]:
        """Active accounts sorted by number (``QueryActifOrderNumero``)."""
        return self._collection("QueryActifOrderNumero")

    def query_actif_order_type(self) -> SageCollection[GeneralAccount]:
        """Active accounts sorted by type (``QueryActifOrderType``)."""
        return self._collection("QueryActifOrderType")

    def query_type_numero_order_numero(
        self, account_type: CompteGType | int, number_from: str, number_to: str
    ) -> SageCollection[GeneralAccount]:
        """Accounts of ``account_type`` between two numbers (``QueryTypeNumeroOrderNumero``)."""
        return self._collection("QueryTypeNumeroOrderNumero", account_type, number_from, number_to)
