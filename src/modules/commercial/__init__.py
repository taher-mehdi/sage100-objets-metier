"""Commercial (Gestion commerciale) business objects, read-only in this version.

Obtain the factories from an open :class:`~sage100.CommercialApplication`::

    with open_commercial(gcm, accounting_path=mae) as cial:
        cial.articles  # ArticleFactory
        cial.families  # FamilyFactory
        cial.depots  # DepotFactory
        cial.accounting.customers  # accounting factories of the linked company
"""

from sage100.modules.commercial.articles import Article, ArticleFactory
from sage100.modules.commercial.depots import Depot, DepotFactory
from sage100.modules.commercial.enums import (
    ArticleType,
    FamilleNatureType,
    FamilleType,
    NomenclatureType,
    SuiviStockType,
    UnitePoidsType,
)
from sage100.modules.commercial.families import Family, FamilyFactory

__all__ = [
    "Article",
    "ArticleFactory",
    "ArticleType",
    "Depot",
    "DepotFactory",
    "FamilleNatureType",
    "FamilleType",
    "Family",
    "FamilyFactory",
    "NomenclatureType",
    "SuiviStockType",
    "UnitePoidsType",
]
