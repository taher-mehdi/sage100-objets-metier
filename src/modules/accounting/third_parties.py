"""Third parties: generic tiers, customers and suppliers.

Interfaces: ``IBOTiers3`` (all third parties), ``IBOTiersPart3`` (customers and
suppliers), ``IBOClient3``, ``IBOFournisseur3`` and their factories
``IBOTiersFactory3``, ``IBOClientFactory3``, ``IBOFournisseurFactory3``.

Members the Sage reference marks with ``*`` are only meaningful when the
commercial module (Gestion commerciale) is in use; they are flagged in their
docstrings.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from sage100.modules.accounting.enums import ClientEncoursCtrlType, TiersType
from sage100.objects import (
    Address,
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
    Telecom,
)

if TYPE_CHECKING:
    import datetime as dt

    from sage100.modules.accounting.accounts import GeneralAccount
    from sage100.modules.accounting.currencies import Currency

__all__ = [
    "Customer",
    "CustomerFactory",
    "Supplier",
    "SupplierFactory",
    "ThirdParty",
    "ThirdPartyFactory",
    "TradingPartner",
]


def _general_account() -> type[GeneralAccount]:
    from sage100.modules.accounting.accounts import GeneralAccount

    return GeneralAccount


def _currency() -> type[Currency]:
    from sage100.modules.accounting.currencies import Currency

    return Currency


_CT_STAT = StrField("CT_Stat")
_SOLDE = FloatField("Solde")


class ThirdParty(PersistentObject):
    """Any third party: customer, supplier, employee or other (``IBOTiers3``)."""

    __sage_interface__ = "IBOTiers3"
    __sage_key__ = "ct_num"
    __slots__ = ()

    ct_num = StrField("CT_Num", "Account number.", writable=True)
    ct_intitule = StrField("CT_Intitule", "Name.", writable=True)
    ct_type = EnumField("CT_Type", TiersType, "Third-party type.")
    ct_classement = StrField("CT_Classement", "Sort key.", writable=True)
    ct_contact = StrField("CT_Contact", "Contact.", writable=True)
    ct_qualite = StrField("CT_Qualite", "Quality.", writable=True)
    ct_raccourci = StrField("CT_Raccourci", "Shortcut.", writable=True)
    ct_siret = StrField("CT_Siret", "SIRET number.", writable=True)
    ct_identifiant = StrField("CT_Identifiant", "Identification number.", writable=True)
    ct_ape = StrField("CT_Ape", "APE (NAF) code.", writable=True)
    ct_email = StrField("CT_EMail", "E-mail.", writable=True)
    ct_commentaire = StrField("CT_Commentaire", "Comment.", writable=True)
    ct_edicode = StrField("CT_EdiCode", "EDI code.", writable=True)
    ct_lettrage = BoolField("CT_Lettrage", "Automatic matching.", writable=True)
    ct_notrappel = BoolField("CT_NotRappel", "Excluded from reminders.", writable=True)
    ct_sautpage = BoolField("CT_SautPage", "Page break (else line break).", writable=True)
    ct_sautligne = IntField("CT_SautLigne", "Number of lines to skip.", writable=True)
    ct_sommeil = BoolField("CT_Sommeil", "Dormant (inactive).", writable=True)
    ct_validech = BoolField("CT_ValidEch", "Automatic payment validation.", writable=True)
    ct_datecreate = DateField("CT_DateCreate", "Creation date.")
    adresse = RefField("Adresse", Address, "Postal address.", writable=True)
    telecom = RefField("Telecom", Telecom, "Telephone, e-mail, web site.", writable=True)
    comptegprinc = RefField(
        "CompteGPrinc", _general_account, "Main general account.", writable=True
    )
    devise = RefField("Devise", _currency, "Currency.", writable=True)

    def ct_stat(self, index: int) -> str:
        """Value of statistical field number ``index`` (``CT_Stat``)."""
        return self._call_as(_CT_STAT, index)

    def solde(self) -> float:
        """Balance (``Solde()``)."""
        return self._call_as(_SOLDE)


_DATE_FACTURE = DateField("DerniereFacture")
_DATE_REGLEMENT = DateField("DernierReglement")


class TradingPartner(ThirdParty):
    """Shared members of customers and suppliers (``IBOTiersPart3``)."""

    __sage_interface__ = "IBOTiersPart3"
    __slots__ = ()

    ct_coface = StrField("CT_Coface", "Coface SCRL number.", writable=True)
    ct_encours = FloatField("CT_Encours", "Maximum authorised outstanding.", writable=True)
    ct_surveillance = BoolField("CT_Surveillance", "Under watch.", writable=True)
    ct_svca = FloatField("CT_SvCA", "Turnover (solvency data).")
    ct_svresultat = FloatField("CT_SvResultat", "Net result (solvency data).")
    ct_svcotation = StrField("CT_SvCotation", "Solvency rating.")
    ct_sveffectif = StrField("CT_SvEffectif", "Head count.")
    ct_svformejuri = StrField("CT_SvFormeJuri", "Legal form.")
    ct_svregul = StrField("CT_SvRegul", "Payment regularity.")
    ct_svobjetmaj = StrField("CT_SvObjetMaj", "Subject of the last update.")
    ct_svincident = IntField("CT_SvIncident", "Payment incidents.")
    ct_svnbmoisbilan = IntField("CT_SvNbMoisBilan", "Months in the balance sheet.")
    ct_svprivil = IntField("CT_SvPrivil", "Privileges.")
    ct_svdatebilan = DateField("CT_SvDateBilan", "Balance sheet date.")
    ct_svdatecreate = DateField("CT_SvDateCreate", "Company creation date.")
    ct_svdateincid = DateField("CT_SvDateIncid", "Last payment incident date.")
    ct_svdatemaj = DateField("CT_SvDateMaj", "Last update date.")
    tauxescompte = FloatField("TauxEscompte", "Discount rate.", writable=True)
    tauxremise = FloatField("TauxRemise", "Rebate rate.", writable=True)
    tauxreleve = FloatField("TauxReleve", "Statement rate.", writable=True)
    tauxrfa = FloatField("TauxRFA", "Year-end rebate rate.", writable=True)
    tierspayeur = RefField("TiersPayeur", ThirdParty, "Paying third party.", writable=True)

    def depassement_encours(self) -> float:
        """Amount over the credit limit (``DepassementEncours()``)."""
        return self._call_as(FloatField("DepassementEncours"))

    def depassement_encours2(self) -> float:
        """Amount over the limit including delivery notes, invoices, payments.

        Sage ``DepassementEncours2()``.
        """
        return self._call_as(FloatField("DepassementEncours2"))

    def derniere_facture(self) -> dt.datetime | None:
        """Date of the last invoice (``DerniereFacture()``)."""
        return self._call_as(_DATE_FACTURE)

    def dernier_reglement(self) -> dt.datetime | None:
        """Date of the last payment (``DernierReglement()``)."""
        return self._call_as(_DATE_REGLEMENT)

    def solde_echus1(self) -> float:
        """Balance overdue by one month (``SoldeEchus1()``)."""
        return self._call_as(FloatField("SoldeEchus1"))

    def solde_echus2(self) -> float:
        """Balance overdue by two months (``SoldeEchus2()``)."""
        return self._call_as(FloatField("SoldeEchus2"))

    def solde_echus3(self) -> float:
        """Balance overdue by three months (``SoldeEchus3()``)."""
        return self._call_as(FloatField("SoldeEchus3"))

    def solde_non_echus(self) -> float:
        """Balance not yet due (``SoldeNonEchus()``)."""
        return self._call_as(FloatField("SoldeNonEchus"))

    def portefeuille(self) -> float:
        """Open delivery notes and invoices (``Portefeuille()``); commercial module."""
        return self._call_as(FloatField("Portefeuille"))

    def portefeuille_commande(self) -> float:
        """Open orders (``PortefeuilleCommande()``); commercial module."""
        return self._call_as(FloatField("PortefeuilleCommande"))

    def total_reglement(self) -> float:
        """Total payments (``TotalReglement()``); commercial module."""
        return self._call_as(FloatField("TotalReglement"))


class Customer(TradingPartner):
    """A customer (``IBOClient3``)."""

    __sage_interface__ = "IBOClient3"
    __slots__ = ()

    ct_assurance = FloatField("CT_Assurance", "Credit insurance ceiling.", writable=True)
    ct_blfact = BoolField("CT_BLFact", "One invoice per delivery note.", writable=True)
    ct_controlenc = EnumField(
        "CT_ControlEnc", ClientEncoursCtrlType, "Credit limit control.", writable=True
    )
    ct_delaitransport = IntField(
        "CT_DelaiTransport", "Transport lead time; commercial module.", writable=True
    )
    ct_livrpartielle = BoolField("CT_LivrPartielle", "Partial delivery allowed.", writable=True)
    ct_prioritelivr = IntField("CT_PrioriteLivr", "Delivery priority.", writable=True)
    ct_facture = IntField("CT_Facture", "Number of invoice copies.", writable=True)
    ct_prospect = BoolField("CT_Prospect", "Prospect rather than customer.")
    centraleachat = RefField(
        "CentraleAchat", lambda: Customer, "Purchasing centre customer.", writable=True
    )

    def risque_reel(self) -> float:
        """Actual risk amount (``RisqueReel()``)."""
        return self._call_as(FloatField("RisqueReel"))


class Supplier(TradingPartner):
    """A supplier (``IBOFournisseur3``)."""

    __sage_interface__ = "IBOFournisseur3"
    __slots__ = ()

    ct_delaiappro = IntField("CT_DelaiAppro", "Supply lead time; commercial module.", writable=True)


class ThirdPartyFactory(Factory[ThirdParty]):
    """All third parties regardless of type (``IBOTiersFactory3``)."""

    __sage_interface__ = "IBOTiersFactory3"
    item_type = ThirdParty
    __slots__ = ()

    def exists(self, number: str) -> bool:
        """Whether third party ``number`` exists (``ExistNumero``)."""
        return self._exists("ExistNumero", number)

    def read(self, number: str) -> ThirdParty:
        """Read third party ``number`` (``ReadNumero``)."""
        return self._read("ReadNumero", number)

    def list_order_classement(self) -> SageCollection[ThirdParty]:
        """All third parties sorted by sort key (``ListOrderClassement``)."""
        return self._collection("ListOrderClassement")

    def list_order_numero(self) -> SageCollection[ThirdParty]:
        """All third parties sorted by number (``ListOrderNumero``)."""
        return self._collection("ListOrderNumero")

    def list_order_type(self) -> SageCollection[ThirdParty]:
        """All third parties sorted by type (``ListOrderType``)."""
        return self._collection("ListOrderType")

    def query_actif_order_numero(self) -> SageCollection[ThirdParty]:
        """Active third parties sorted by number (``QueryActifOrderNumero``)."""
        return self._collection("QueryActifOrderNumero")

    def query_mouvemente_order_numero(self) -> SageCollection[ThirdParty]:
        """Third parties with movements, by number (``QueryMouvementeOrderNumero``)."""
        return self._collection("QueryMouvementeOrderNumero")

    def query_type_numero_order_numero(
        self, tiers_type: TiersType | int, number_from: str, number_to: str
    ) -> SageCollection[ThirdParty]:
        """Third parties of a type within a number range (``QueryTypeNumeroOrderNumero``)."""
        return self._collection("QueryTypeNumeroOrderNumero", tiers_type, number_from, number_to)


class CustomerFactory(Factory[Customer]):
    """Customers (``IBOClientFactory3``)."""

    __sage_interface__ = "IBOClientFactory3"
    item_type = Customer
    __slots__ = ()

    def exists(self, number: str) -> bool:
        """Whether customer ``number`` exists (``ExistNumero``)."""
        return self._exists("ExistNumero", number)

    def read(self, number: str) -> Customer:
        """Read customer ``number`` (``ReadNumero``)."""
        return self._read("ReadNumero", number)

    def list_order_classement(self) -> SageCollection[Customer]:
        """All customers sorted by sort key (``ListOrderClassement``)."""
        return self._collection("ListOrderClassement")


class SupplierFactory(Factory[Supplier]):
    """Suppliers (``IBOFournisseurFactory3``)."""

    __sage_interface__ = "IBOFournisseurFactory3"
    item_type = Supplier
    __slots__ = ()

    def exists(self, number: str) -> bool:
        """Whether supplier ``number`` exists (``ExistNumero``)."""
        return self._exists("ExistNumero", number)

    def read(self, number: str) -> Supplier:
        """Read supplier ``number`` (``ReadNumero``)."""
        return self._read("ReadNumero", number)

    def list_order_classement(self) -> SageCollection[Supplier]:
        """All suppliers sorted by sort key (``ListOrderClassement``)."""
        return self._collection("ListOrderClassement")
