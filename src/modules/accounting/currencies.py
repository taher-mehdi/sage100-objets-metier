"""Currencies (``IBPDevise2`` / ``IBPDeviseFactory2``)."""

from __future__ import annotations

from sage100.modules.accounting.enums import DeviseMode
from sage100.objects import (
    BoolField,
    DateField,
    EnumField,
    Factory,
    FloatField,
    PersistentObject,
    StrField,
)

__all__ = ["Currency", "CurrencyFactory"]

_CONVERT = FloatField("Convert")


class Currency(PersistentObject):
    """A currency and its exchange rates (``IBPDevise2``)."""

    __sage_interface__ = "IBPDevise2"
    __sage_key__ = "d_intitule"
    __slots__ = ()

    d_intitule = StrField("D_Intitule", "Title.", writable=True)
    d_codeiso = StrField("D_CodeISO", "ISO code.", writable=True)
    d_codeisonum = StrField("D_CodeISONum", "Numeric ISO code.", writable=True)
    d_format = StrField("D_Format", "Display format.", writable=True)
    d_monnaie = StrField("D_Monnaie", "Currency unit.", writable=True)
    d_sousmonnaie = StrField("D_SousMonnaie", "Sub-unit.", writable=True)
    d_sigle = StrField("D_Sigle", "Symbol.", writable=True)
    d_cours = FloatField("D_Cours", "Rate.", writable=True)
    d_coursclot = FloatField("D_CoursClot", "Closing rate.", writable=True)
    d_coursp = FloatField("D_CoursP", "Period rate.", writable=True)
    d_anccours = FloatField("D_AncCours", "Previous rate.", writable=True)
    d_ancdate = DateField("D_AncDate", "Limit date of the previous rate.", writable=True)
    d_mode = EnumField("D_Mode", DeviseMode, "Quotation mode.", writable=True)
    d_ancmode = EnumField("D_AncMode", DeviseMode, "Previous quotation mode.", writable=True)
    d_euro = BoolField("D_Euro", "Euro zone.", writable=True)

    def convert(self, target: Currency, amount: float) -> float:
        """Convert ``amount`` into ``target`` currency (``Convert``)."""
        return self._call_as(_CONVERT, target, float(amount))


class CurrencyFactory(Factory[Currency]):
    """Currencies of an accounting company (``IBPDeviseFactory2``)."""

    __sage_interface__ = "IBPDeviseFactory2"
    item_type = Currency
    __slots__ = ()

    def exists_code_iso(self, code: str) -> bool:
        """Whether a currency with ISO ``code`` exists (``ExistCodeISO``)."""
        return self._exists("ExistCodeISO", code)

    def read_code_iso(self, code: str) -> Currency:
        """Read the currency with ISO ``code`` (``ReadCodeISO``)."""
        return self._read("ReadCodeISO", code)

    def exists_intitule(self, title: str) -> bool:
        """Whether a currency titled ``title`` exists (``ExistIntitule``)."""
        return self._exists("ExistIntitule", title)

    def read_intitule(self, title: str) -> Currency:
        """Read the currency titled ``title`` (``ReadIntitule``)."""
        return self._read("ReadIntitule", title)
