"""Accounting journals (``IBOJournal3`` / ``IBOJournalFactory3``)."""

from __future__ import annotations

import datetime as dt
from typing import TYPE_CHECKING

from sage100.modules.accounting.enums import JournalNumPieceType, JournalRapproType, JournalType
from sage100.objects import (
    BoolField,
    EnumField,
    Factory,
    PersistentObject,
    RefField,
    StrField,
)

if TYPE_CHECKING:
    from sage100.modules.accounting.accounts import GeneralAccount

__all__ = ["Journal", "JournalFactory"]


def _general_account() -> type[GeneralAccount]:
    from sage100.modules.accounting.accounts import GeneralAccount

    return GeneralAccount


_NEXT_PIECE = StrField("NextEC_Piece")


class Journal(PersistentObject):
    """An accounting journal (``IBOJournal3``)."""

    __sage_interface__ = "IBOJournal3"
    __sage_key__ = "jo_num"
    __slots__ = ()

    jo_num = StrField("JO_Num", "Journal code.", writable=True)
    jo_intitule = StrField("JO_Intitule", "Title.", writable=True)
    jo_type = EnumField("JO_Type", JournalType, "Journal type.", writable=True)
    jo_numpiece = EnumField(
        "JO_NumPiece", JournalNumPieceType, "Piece numbering mode.", writable=True
    )
    jo_rappro = EnumField("JO_Rappro", JournalRapproType, "Reconciliation mode.", writable=True)
    jo_contrepartie = BoolField(
        "JO_Contrepartie", "Counterpart on each line (else monthly).", writable=True
    )
    jo_ifrs = BoolField("JO_IFRS", "Reserved for IFRS.", writable=True)
    jo_lettragesaisie = BoolField("JO_LettrageSaisie", "Matching during entry.", writable=True)
    jo_notcalctot = BoolField("JO_NotCalcTot", "Hide totals.", writable=True)
    jo_reglement = BoolField("JO_Reglement", "Definitive payment.", writable=True)
    jo_saisanal = BoolField("JO_SaisAnal", "Analytical entry.", writable=True)
    jo_sommeil = BoolField("JO_Sommeil", "Dormant (inactive).", writable=True)
    compteg = RefField("CompteG", _general_account, "General account.", writable=True)

    def next_ec_piece(self, period: dt.date) -> str:
        """Next entry piece number for the period containing ``period`` (``NextEC_Piece``)."""
        return self._call_as(_NEXT_PIECE, period)


class JournalFactory(Factory[Journal]):
    """Journals of an accounting company (``IBOJournalFactory3``)."""

    __sage_interface__ = "IBOJournalFactory3"
    item_type = Journal
    __slots__ = ()

    def exists(self, code: str) -> bool:
        """Whether journal ``code`` exists (``ExistNumero``)."""
        return self._exists("ExistNumero", code)

    def read(self, code: str) -> Journal:
        """Read journal ``code`` (``ReadNumero``)."""
        return self._read("ReadNumero", code)
