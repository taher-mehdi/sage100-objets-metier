"""Article families (``IBOFamille3`` / ``IBOFamilleFactory2``)."""

from __future__ import annotations

from sage100.modules.commercial.enums import (
    FamilleNatureType,
    FamilleType,
    SuiviStockType,
    UnitePoidsType,
)
from sage100.objects import (
    BoolField,
    EnumField,
    Factory,
    FloatField,
    IntField,
    PersistentObject,
    RefField,
    StrField,
)

__all__ = ["Family", "FamilyFactory"]

_FA_STAT = StrField("FA_Stat")


class Family(PersistentObject):
    """An article family (``IBOFamille3``)."""

    __sage_interface__ = "IBOFamille3"
    __sage_key__ = "fa_codefamille"
    __slots__ = ()

    fa_codefamille = StrField("FA_CodeFamille", "Family code.", writable=True)
    fa_intitule = StrField("FA_Intitule", "Title.", writable=True)
    fa_type = EnumField("FA_Type", FamilleType, "Family type.", writable=True)
    fa_nature = EnumField("FA_Nature", FamilleNatureType, "Nature.", writable=True)
    fa_suivistock = EnumField(
        "FA_SuiviStock", SuiviStockType, "Stock tracking method.", writable=True
    )
    fa_unitepoids = EnumField("FA_UnitePoids", UnitePoidsType, "Weight unit.", writable=True)
    fa_codefiscal = StrField("FA_CodeFiscal", "Tax code.", writable=True)
    fa_pays = StrField("FA_Pays", "Country.", writable=True)
    fa_coef = FloatField("FA_Coef", "Coefficient.", writable=True)
    fa_delai = IntField("FA_Delai", "Delivery lead time.", writable=True)
    fa_garantie = IntField("FA_Garantie", "Warranty (months).", writable=True)
    fa_nbcolis = IntField("FA_NbColis", "Number of parcels.", writable=True)
    fa_contremarque = BoolField("FA_Contremarque", "Back-to-back ordering.", writable=True)
    fa_escompte = BoolField("FA_Escompte", "Not subject to discount.", writable=True)
    fa_factforfait = BoolField("FA_FactForfait", "Flat-rate invoicing.", writable=True)
    fa_factpoids = BoolField("FA_FactPoids", "Invoicing by weight.", writable=True)
    fa_fictif = BoolField("FA_Fictif", "Managed as fictitious.", writable=True)
    fa_horsstat = BoolField("FA_HorsStat", "Excluded from statistics.", writable=True)
    fa_notimp = BoolField("FA_NotImp", "Not printed on documents.", writable=True)
    fa_publie = BoolField("FA_Publie", "Published on the web shop.", writable=True)
    fa_soustraitance = BoolField("FA_SousTraitance", "Reserved for subcontracting.", writable=True)
    fa_vtedebit = BoolField("FA_VteDebit", "Debit sale.", writable=True)
    famillecentral = RefField(
        "FamilleCentral", lambda: Family, "Centralising family.", writable=True
    )

    def fa_stat(self, index: int) -> str:
        """Value of statistical field number ``index`` (``FA_Stat``)."""
        return self._call_as(_FA_STAT, index)


class FamilyFactory(Factory[Family]):
    """Article families (``IBOFamilleFactory2``).

    Families are identified by their type *and* code.
    """

    __sage_interface__ = "IBOFamilleFactory2"
    item_type = Family
    __slots__ = ()

    def exists(self, family_type: FamilleType | int, code: str) -> bool:
        """Whether a family of ``family_type`` with ``code`` exists (``ExistCode``)."""
        return self._exists("ExistCode", family_type, code)

    def read(self, family_type: FamilleType | int, code: str) -> Family:
        """Read the family of ``family_type`` with ``code`` (``ReadCode``)."""
        return self._read("ReadCode", family_type, code)
