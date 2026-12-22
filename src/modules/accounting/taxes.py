"""Taxes (``IBOTaxe3`` / ``IBOTaxeFactory3``)."""

from __future__ import annotations

from typing import TYPE_CHECKING

from sage100.modules.accounting.enums import (
    TaxeProvenanceType,
    TaxeSensType,
    TaxeTauxType,
    TaxeType,
)
from sage100.objects import (
    BoolField,
    EnumField,
    Factory,
    FloatField,
    PersistentObject,
    RefField,
    StrField,
)

if TYPE_CHECKING:
    from sage100.modules.accounting.accounts import GeneralAccount

__all__ = ["Tax", "TaxFactory"]


def _general_account() -> type[GeneralAccount]:
    from sage100.modules.accounting.accounts import GeneralAccount

    return GeneralAccount


class Tax(PersistentObject):
    """A tax rate (``IBOTaxe3``)."""

    __sage_interface__ = "IBOTaxe3"
    __sage_key__ = "ta_code"
    __slots__ = ()

    ta_code = StrField("TA_Code", "Tax code.", writable=True)
    ta_intitule = StrField("TA_Intitule", "Title.", writable=True)
    ta_taux = FloatField("TA_Taux", "Rate.", writable=True)
    ta_ttaux = EnumField("TA_TTaux", TaxeTauxType, "Rate type.", writable=True)
    ta_type = EnumField("TA_Type", TaxeType, "Tax type.", writable=True)
    ta_sens = EnumField("TA_Sens", TaxeSensType, "Collected or deductible.", writable=True)
    ta_provenance = EnumField("TA_Provenance", TaxeProvenanceType, "Origin.", writable=True)
    ta_np = BoolField("TA_NP", "Tax not collected.", writable=True)
    ta_assujet = FloatField("TA_Assujet", "Liability percentage.", writable=True)
    ta_regroup = StrField("TA_Regroup", "Grouping code.", writable=True)
    ta_grillebase = StrField("TA_GrilleBase", "Base grid (Belgian accounting).", writable=True)
    ta_grilletaxe = StrField("TA_GrilleTaxe", "Tax grid (Belgian accounting).", writable=True)
    compteg = RefField("CompteG", _general_account, "Tax general account.", writable=True)


class TaxFactory(Factory[Tax]):
    """Taxes of an accounting company (``IBOTaxeFactory3``).

    Note the Sage interface pairs ``ExistCode`` with ``ReadNumero``; both
    take the tax code.
    """

    __sage_interface__ = "IBOTaxeFactory3"
    item_type = Tax
    __slots__ = ()

    def exists(self, code: str) -> bool:
        """Whether tax ``code`` exists (``ExistCode``)."""
        return self._exists("ExistCode", code)

    def read(self, code: str) -> Tax:
        """Read tax ``code`` (``ReadNumero``)."""
        return self._read("ReadNumero", code)
