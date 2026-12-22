"""Commercial enumerations (Objets Métiers ``Objets100c.CIAL``).

Members carry the Sage constant *name*; numeric values are read from the
installed type library (see :mod:`sage100.com.typelib`).
"""

from __future__ import annotations

from sage100.com.typelib import TypeLibEnum

__all__ = [
    "ArticleType",
    "FamilleNatureType",
    "FamilleType",
    "NomenclatureType",
    "SuiviStockType",
    "UnitePoidsType",
]


class ArticleType(TypeLibEnum):
    """Type of article."""

    GAMME = "ArticleTypeGamme"
    RESSOURCE_UNITAIRE = "ArticleTypeRessourceUnitaire"
    RESSOURCE_MULTIPLE = "ArticleTypeRessourceMultiple"
    STANDARD = "ArticleTypeStandard"


class FamilleType(TypeLibEnum):
    """Type of article family."""

    CENTRAL = "FamilleTypeCentral"
    DETAIL = "FamilleTypeDetail"
    TOTAL = "FamilleTypeTotal"


class FamilleNatureType(TypeLibEnum):
    """Nature of an article or family."""

    COMPOSANT = "FamilleNatureTypeComposant"
    PIECE_DETACHEE = "FamilleNatureTypePieceDetachee"
    PRODUIT_FINI = "FamilleNatureTypeProduitFini"
    PRODUIT_SEMI_FINI = "FamilleNatureTypeProduitSemiFini"
    NON_GEREE = "FamilleNatureTypeNonGeree"


class SuiviStockType(TypeLibEnum):
    """Stock valuation / tracking method."""

    AUCUN = "SuiviStockTypeAucun"
    CMUP = "SuiviStockTypeCmup"
    FIFO = "SuiviStockTypeFifo"
    LIFO = "SuiviStockTypeLifo"
    LOT = "SuiviStockTypeLot"
    SERIE = "SuiviStockTypeSerie"


class NomenclatureType(TypeLibEnum):
    """Bill-of-materials role of an article."""

    AUCUN = "NomenclatureTypeAucun"
    COMPOSANT = "NomenclatureTypeComposant"
    COMPOSE = "NomenclatureTypeCompose"
    FABRICATION = "NomenclatureTypeFabrication"
    LIES = "NomenclatureTypeLies"


class UnitePoidsType(TypeLibEnum):
    """Weight unit."""

    GRAMME = "UnitePoidsTypeGramme"
    KILOGRAMME = "UnitePoidsTypeKilogramme"
    MILLIGRAMME = "UnitePoidsTypeMilligramme"
    QUINTAL = "UnitePoidsTypeQuintal"
    TONNE = "UnitePoidsTypeTonne"
