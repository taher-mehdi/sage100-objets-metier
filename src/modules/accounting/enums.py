"""Accounting enumerations (Objets Métiers ``Objets100c.CPTA``).

Members carry the Sage constant *name*; numeric values are read from the
installed type library (see :mod:`sage100.com.typelib`).
"""

from __future__ import annotations

from sage100.com.typelib import TypeLibEnum

__all__ = [
    "ClientEncoursCtrlType",
    "CompteGReportType",
    "CompteGType",
    "DeviseMode",
    "JournalNumPieceType",
    "JournalRapproType",
    "JournalType",
    "TaxeProvenanceType",
    "TaxeSensType",
    "TaxeTauxType",
    "TaxeType",
    "TiersType",
]


class JournalType(TypeLibEnum):
    """Type of accounting journal."""

    ACHAT = "JournalTypeAchat"
    GENERAL = "JournalTypeGeneral"
    SITUATION = "JournalTypeSituation"
    TRESORERIE = "JournalTypeTresorerie"
    VENTE = "JournalTypeVente"


class JournalNumPieceType(TypeLibEnum):
    """Numbering of journal entry pieces."""

    CONT_FILE = "JournalNumPieceTypeContFile"
    CONT_JRNL = "JournalNumPieceTypeContJrnl"
    MANUELLE = "JournalNumPieceTypeManuelle"
    MENSUELLE = "JournalNumPieceTypeMensuelle"


class JournalRapproType(TypeLibEnum):
    """Bank reconciliation mode of a journal."""

    AUCUN = "JournalRapproTypeAucun"
    CONTREPARTIE = "JournalRapproTypeContrepartie"
    TRESORERIE = "JournalRapproTypeTresorerie"


class CompteGType(TypeLibEnum):
    """Type of general account."""

    DETAIL = "CompteGTypeDetail"
    TOTAL = "CompteGTypeTotal"


class CompteGReportType(TypeLibEnum):
    """Carry-forward mode of a general account."""

    AUCUN = "CompteGReportTypeAucun"
    DETAIL = "CompteGReportTypeDetail"
    SOLDE = "CompteGReportTypeSolde"


class TiersType(TypeLibEnum):
    """Type of third party."""

    AUTRE = "TiersTypeAutre"
    CLIENT = "TiersTypeClient"
    FOURNISSEUR = "TiersTypeFournisseur"
    SALARIE = "TiersTypeSalarie"


class ClientEncoursCtrlType(TypeLibEnum):
    """Credit limit control of a customer."""

    AUTO = "ClientEncoursCtrlTypeAuto"
    BLOQUE = "ClientEncoursCtrlTypeBloque"
    CODE_RISQUE = "ClientEncoursCtrlTypeCodeRisque"


class DeviseMode(TypeLibEnum):
    """Exchange-rate quotation mode."""

    CERTAIN = "DeviseModeCertain"
    INCERTAIN = "DeviseModeIncertain"


class TaxeType(TypeLibEnum):
    """Type of tax."""

    AGRAIRE = "TaxeTypeAgraire"
    CEE = "TaxeTypeCEE"
    IGIC = "TaxeTypeIGIC"
    IRPF = "TaxeTypeIRPF"
    SURTAXE = "TaxeTypeSurtaxe"
    TP_HT = "TaxeTypeTPHT"
    TP_POIDS = "TaxeTypeTPPoids"
    TP_TTC = "TaxeTypeTPTTC"
    TVA_DEBIT = "TaxeTypeTVADebit"
    TVA_ENCAISS = "TaxeTypeTVAEncaiss"


class TaxeSensType(TypeLibEnum):
    """Direction of a tax (collected or deductible)."""

    COLLECTE = "TaxeSensTypeCollecte"
    DEDUCTIBLE = "TaxeSensTypeDeductible"


class TaxeTauxType(TypeLibEnum):
    """How a tax rate is expressed."""

    MONTANT = "TaxeTauxTypeMontant"
    POURCENT = "TaxeTauxTypePourcent"
    QUANTITE = "TaxeTauxTypeQuantite"


class TaxeProvenanceType(TypeLibEnum):
    """Origin of a tax."""

    DIVERS1 = "TaxeProvenanceTypeDivers1"
    DIVERS2 = "TaxeProvenanceTypeDivers2"
    DIVERS3 = "TaxeProvenanceTypeDivers3"
    DIVERS4 = "TaxeProvenanceTypeDivers4"
    DIVERS5 = "TaxeProvenanceTypeDivers5"
    EXPORT = "TaxeProvenanceTypeExport"
    INTRACOM = "TaxeProvenanceTypeIntracom"
    NATIONAL = "TaxeProvenanceTypeNational"
    CANARIES = "TaxeProvenanceTypeCanaries"
    CEUTA = "TaxeProvenanceTypeCeuta"
