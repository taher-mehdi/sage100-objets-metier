"""Warehouses / depots (``IBODepot3`` / ``IBODepotFactory2``)."""

from __future__ import annotations

from sage100.objects import (
    Address,
    BoolField,
    Factory,
    IntField,
    PersistentObject,
    RefField,
    StrField,
    Telecom,
)

__all__ = ["Depot", "DepotFactory"]


class Depot(PersistentObject):
    """A storage depot (``IBODepot3``)."""

    __sage_interface__ = "IBODepot3"
    __sage_key__ = "de_intitule"
    __slots__ = ()

    de_code = StrField("DE_Code", "Depot code.", writable=True)
    de_intitule = StrField("DE_Intitule", "Title.", writable=True)
    de_contact = StrField("DE_Contact", "Manager.", writable=True)
    de_exclure = BoolField("DE_Exclure", "Excluded from replenishment.", writable=True)
    compteur = IntField("Compteur", "Internal depot number (DE_No).")
    adresse = RefField("Adresse", Address, "Postal address.", writable=True)
    telecom = RefField("Telecom", Telecom, "Telephone, e-mail, web site.", writable=True)


class DepotFactory(Factory[Depot]):
    """Depots of a commercial company (``IBODepotFactory2``)."""

    __sage_interface__ = "IBODepotFactory2"
    item_type = Depot
    __slots__ = ()

    def exists(self, title: str) -> bool:
        """Whether a depot titled ``title`` exists (``ExistIntitule``)."""
        return self._exists("ExistIntitule", title)

    def read(self, title: str) -> Depot:
        """Read the depot titled ``title`` (``ReadIntitule``)."""
        return self._read("ReadIntitule", title)

    def exists_compteur(self, number: int) -> bool:
        """Whether a depot with internal number ``number`` exists (``ExistCompteur``)."""
        return self._exists("ExistCompteur", number)

    def read_compteur(self, number: int) -> Depot:
        """Read the depot with internal number ``number`` (``ReadCompteur``)."""
        return self._read("ReadCompteur", number)
