"""Articles (``IBOArticle3`` / ``IBOArticleFactory3``)."""

from __future__ import annotations

import datetime as dt

from sage100.modules.commercial.enums import (
    ArticleType,
    FamilleNatureType,
    NomenclatureType,
    SuiviStockType,
    UnitePoidsType,
)
from sage100.modules.commercial.families import Family
from sage100.objects import (
    BoolField,
    DateField,
    EnumField,
    Factory,
    FloatField,
    IntField,
    PersistentObject,
    RefField,
    SageCollection,
    StrField,
)

__all__ = ["Article", "ArticleFactory"]

_AR_STAT = StrField("AR_Stat")


def _stock(member: str) -> FloatField:
    return FloatField(member)


class Article(PersistentObject):
    """An article (``IBOArticle3``).

    Stock methods return quantities for the whole article; the gamme-specific
    variants (``...MonoGamme``/``...DoubleGamme``) are not wrapped yet.
    """

    __sage_interface__ = "IBOArticle3"
    __sage_key__ = "ar_ref"
    __slots__ = ()

    ar_ref = StrField("AR_Ref", "Article reference.", writable=True)
    ar_design = StrField("AR_Design", "Description.", writable=True)
    ar_type = EnumField("AR_Type", ArticleType, "Article type.", writable=True)
    ar_nature = EnumField("AR_Nature", FamilleNatureType, "Nature.", writable=True)
    ar_nomencl = EnumField("AR_Nomencl", NomenclatureType, "Bill of materials.", writable=True)
    ar_suivistock = EnumField(
        "AR_SuiviStock", SuiviStockType, "Stock tracking method.", writable=True
    )
    ar_unitepoids = EnumField("AR_UnitePoids", UnitePoidsType, "Weight unit.", writable=True)
    ar_codebarre = StrField("AR_CodeBarre", "Barcode.", writable=True)
    ar_edicode = StrField("AR_EdiCode", "EDI code.", writable=True)
    ar_codefiscal = StrField("AR_CodeFiscal", "Tax code.", writable=True)
    ar_raccourci = StrField("AR_Raccourci", "Shortcut.", writable=True)
    ar_langue1 = StrField("AR_Langue1", "Description, language 1.", writable=True)
    ar_langue2 = StrField("AR_Langue2", "Description, language 2.", writable=True)
    ar_pays = StrField("AR_Pays", "Country.", writable=True)
    ar_photo = StrField("AR_Photo", "Photo path.", writable=True)
    ar_prixachat = FloatField("AR_PrixAchat", "Purchase price.", writable=True)
    ar_prixven = FloatField("AR_PrixVen", "Sale price.", writable=True)
    ar_punet = FloatField("AR_PUNet", "Last purchase price.", writable=True)
    ar_coef = FloatField("AR_Coef", "Coefficient.", writable=True)
    ar_coutstd = FloatField("AR_CoutStd", "Standard cost.", writable=True)
    ar_poidsbrut = FloatField("AR_PoidsBrut", "Gross weight.", writable=True)
    ar_poidsnet = FloatField("AR_PoidsNet", "Net weight.", writable=True)
    ar_qtecomp = FloatField("AR_QteComp", "Bill-of-materials batch size.", writable=True)
    ar_qteoperatoire = FloatField("AR_QteOperatoire", "Economic quantity.", writable=True)
    ar_delai = IntField("AR_Delai", "Delivery lead time (days).", writable=True)
    ar_delaifabrication = IntField(
        "AR_DelaiFabrication", "Manufacturing lead time (days).", writable=True
    )
    ar_delaiperemption = IntField("AR_DelaiPeremption", "Shelf life (days).", writable=True)
    ar_delaisecurite = IntField("AR_DelaiSecurite", "Safety lead time (days).", writable=True)
    ar_garantie = IntField("AR_Garantie", "Warranty (months).", writable=True)
    ar_nbcolis = IntField("AR_NbColis", "Number of parcels.", writable=True)
    ar_prixttc = BoolField("AR_PrixTTC", "Prices include tax.", writable=True)
    ar_sommeil = BoolField("AR_Sommeil", "Dormant (inactive).", writable=True)
    ar_publie = BoolField("AR_Publie", "Published on the web shop.", writable=True)
    ar_contremarque = BoolField("AR_Contremarque", "Back-to-back ordering.", writable=True)
    ar_escompte = BoolField("AR_Escompte", "Not subject to discount.", writable=True)
    ar_factforfait = BoolField("AR_FactForfait", "Flat-rate invoicing.", writable=True)
    ar_factpoids = BoolField("AR_FactPoids", "Invoicing by weight.", writable=True)
    ar_fictif = BoolField("AR_Fictif", "Managed as fictitious.", writable=True)
    ar_horsstat = BoolField("AR_HorsStat", "Statistics flag.", writable=True)
    ar_notimp = BoolField("AR_NotImp", "Not printed on documents.", writable=True)
    ar_prevision = BoolField("AR_Prevision", "Planned replenishment.", writable=True)
    ar_soustraitance = BoolField("AR_SousTraitance", "Reserved for subcontracting.", writable=True)
    ar_vtedebit = BoolField("AR_VteDebit", "Debit sale.", writable=True)
    ar_datecreation = DateField("AR_DateCreation", "Creation date.")
    ar_datemodif = DateField("AR_DateModif", "Last modification date.")
    famille = RefField("Famille", Family, "Family.", writable=True)
    articlesubstitution = RefField(
        "ArticleSubstitution", lambda: Article, "Substitute article.", writable=True
    )

    def ar_stat(self, index: int) -> str:
        """Value of statistical field number ``index`` (``AR_Stat``)."""
        return self._call_as(_AR_STAT, index)

    # -- stock (whole article) ----------------------------------------------
    def stock_reel(self) -> float:
        """Physical stock (``StockReel()``)."""
        return self._call_as(_stock("StockReel"))

    def stock_reserve(self) -> float:
        """Reserved stock (``StockReserve()``)."""
        return self._call_as(_stock("StockReserve"))

    def stock_commande(self) -> float:
        """Stock on order (``StockCommande()``)."""
        return self._call_as(_stock("StockCommande"))

    def stock_dispo(self) -> float:
        """Available stock (``StockDispo()``)."""
        return self._call_as(_stock("StockDispo"))

    def stock_prepare(self) -> float:
        """Prepared stock (``StockPrepare()``)."""
        return self._call_as(_stock("StockPrepare"))

    def stock_a_terme(self) -> float:
        """Forward stock (``StockATerme()``)."""
        return self._call_as(_stock("StockATerme"))

    def stock_commande_contremarque(self) -> float:
        """Back-to-back stock on order (``StockCommandeContremarque()``)."""
        return self._call_as(_stock("StockCommandeContremarque"))

    def stock_reserve_contremarque(self) -> float:
        """Back-to-back reserved stock (``StockReserveContremarque()``)."""
        return self._call_as(_stock("StockReserveContremarque"))

    def stock_qte(self, on: dt.date) -> float:
        """Quantity in stock on date ``on`` (``StockQte``)."""
        return self._call_as(_stock("StockQte"), on)

    def stock_valeur(self, on: dt.date) -> float:
        """Stock value on date ``on`` (``StockValeur``)."""
        return self._call_as(_stock("StockValeur"), on)


class ArticleFactory(Factory[Article]):
    """Articles of a commercial company (``IBOArticleFactory3``)."""

    __sage_interface__ = "IBOArticleFactory3"
    item_type = Article
    __slots__ = ()

    def exists(self, reference: str) -> bool:
        """Whether article ``reference`` exists (``ExistReference``)."""
        return self._exists("ExistReference", reference)

    def read(self, reference: str) -> Article:
        """Read article ``reference`` (``ReadReference``)."""
        return self._read("ReadReference", reference)

    def exists_code_barre(self, barcode: str) -> bool:
        """Whether an article has ``barcode`` (``ExistCodeBarre``)."""
        return self._exists("ExistCodeBarre", barcode)

    def read_code_barre(self, barcode: str) -> Article:
        """Read the article with ``barcode`` (``ReadCodeBarre``)."""
        return self._read("ReadCodeBarre", barcode)

    def list_order_reference(self) -> SageCollection[Article]:
        """All articles by reference (``ListOrderReference``)."""
        return self._collection("ListOrderReference")

    def list_order_designation(self) -> SageCollection[Article]:
        """All articles by description (``ListOrderDesignation``)."""
        return self._collection("ListOrderDesignation")

    def list_order_famille(self) -> SageCollection[Article]:
        """All articles by family (``ListOrderFamille``)."""
        return self._collection("ListOrderFamille")

    def query_actif_order_reference(self) -> SageCollection[Article]:
        """Active articles by reference (``QueryActifOrderReference``)."""
        return self._collection("QueryActifOrderReference")

    def query_mouvemente_order_reference(self) -> SageCollection[Article]:
        """Articles with movements, by reference (``QueryMouvementeOrderReference``)."""
        return self._collection("QueryMouvementeOrderReference")

    def query_publie_order_reference(self) -> SageCollection[Article]:
        """Articles published on the web shop (``QueryPublieOrderReference``)."""
        return self._collection("QueryPublieOrderReference")

    def query_reference_order_reference(
        self, reference_from: str, reference_to: str
    ) -> SageCollection[Article]:
        """Articles within a reference range (``QueryReferenceOrderReference``)."""
        return self._collection("QueryReferenceOrderReference", reference_from, reference_to)

    def query_famille(self, family: Family) -> SageCollection[Article]:
        """Articles of ``family`` (``QueryFamille``)."""
        return self._collection("QueryFamille", family)
