"""Each wrapper method calls the documented Sage member with the right arguments.

The expected member names and argument orders come from the Sage 100 Objets
Métiers v12 reference (see docs/architecture/feature-parity.md).
"""

from __future__ import annotations

import datetime as dt
from typing import Any

import pytest

from sage100.com.dispatch import ComDispatch
from sage100.com.lifecycle import ComScope
from sage100.modules.accounting import (
    CompteGType,
    Currency,
    CurrencyFactory,
    Customer,
    CustomerFactory,
    GeneralAccountFactory,
    Supplier,
    SupplierFactory,
    TaxFactory,
    ThirdPartyFactory,
    TradingPartner,
)
from sage100.modules.commercial import Article, ArticleFactory, DepotFactory
from sage100.objects import ComWrapper

from fakes import SAGE_ENUMS, FakeBackend, FakeDispatch, make_collection, make_record

D = dt.date(2025, 6, 30)
DT = dt.datetime(2025, 6, 30)


def auto_result(name: str, *args: Any) -> Any:
    if name.startswith(("Exist", "Is")):
        return True
    if name.startswith(("List", "Query")):
        return make_collection([])
    if name.startswith("Read"):
        return make_record("IBORecord")
    if name.endswith("_Stat"):
        return "stat"
    if name in {"DerniereFacture", "DernierReglement"}:
        return DT
    return 1.5


CASES: list[tuple[type[ComWrapper], str, tuple[Any, ...], str, tuple[Any, ...]]] = [
    (GeneralAccountFactory, "list_order_classement", (), "ListOrderClassement", ()),
    (GeneralAccountFactory, "list_order_type", (), "ListOrderType", ()),
    (GeneralAccountFactory, "query_actif_order_classement", (), "QueryActifOrderClassement", ()),
    (GeneralAccountFactory, "query_actif_order_numero", (), "QueryActifOrderNumero", ()),
    (GeneralAccountFactory, "query_actif_order_type", (), "QueryActifOrderType", ()),
    (GeneralAccountFactory, "exists", ("401",), "ExistNumero", ("401",)),
    (
        GeneralAccountFactory,
        "query_type_numero_order_numero",
        (CompteGType.TOTAL, "1", "9"),
        "QueryTypeNumeroOrderNumero",
        (31, "1", "9"),
    ),
    (ThirdPartyFactory, "list_order_classement", (), "ListOrderClassement", ()),
    (ThirdPartyFactory, "list_order_numero", (), "ListOrderNumero", ()),
    (ThirdPartyFactory, "list_order_type", (), "ListOrderType", ()),
    (ThirdPartyFactory, "query_actif_order_numero", (), "QueryActifOrderNumero", ()),
    (ThirdPartyFactory, "query_mouvemente_order_numero", (), "QueryMouvementeOrderNumero", ()),
    (ThirdPartyFactory, "exists", ("X",), "ExistNumero", ("X",)),
    (ThirdPartyFactory, "read", ("X",), "ReadNumero", ("X",)),
    (CustomerFactory, "list_order_classement", (), "ListOrderClassement", ()),
    (SupplierFactory, "list_order_classement", (), "ListOrderClassement", ()),
    (SupplierFactory, "read", ("F1",), "ReadNumero", ("F1",)),
    (CurrencyFactory, "exists_intitule", ("Euro",), "ExistIntitule", ("Euro",)),
    (CurrencyFactory, "read_intitule", ("Euro",), "ReadIntitule", ("Euro",)),
    (CurrencyFactory, "exists_code_iso", ("EUR",), "ExistCodeISO", ("EUR",)),
    (TaxFactory, "read", ("C20",), "ReadNumero", ("C20",)),
    (TradingPartner, "depassement_encours", (), "DepassementEncours", ()),
    (TradingPartner, "depassement_encours2", (), "DepassementEncours2", ()),
    (TradingPartner, "dernier_reglement", (), "DernierReglement", ()),
    (TradingPartner, "solde_echus1", (), "SoldeEchus1", ()),
    (TradingPartner, "solde_echus2", (), "SoldeEchus2", ()),
    (TradingPartner, "solde_echus3", (), "SoldeEchus3", ()),
    (TradingPartner, "solde_non_echus", (), "SoldeNonEchus", ()),
    (TradingPartner, "portefeuille", (), "Portefeuille", ()),
    (TradingPartner, "portefeuille_commande", (), "PortefeuilleCommande", ()),
    (TradingPartner, "total_reglement", (), "TotalReglement", ()),
    (Customer, "risque_reel", (), "RisqueReel", ()),
    (Article, "ar_stat", (1,), "AR_Stat", (1,)),
    (Article, "stock_reserve", (), "StockReserve", ()),
    (Article, "stock_commande", (), "StockCommande", ()),
    (Article, "stock_dispo", (), "StockDispo", ()),
    (Article, "stock_prepare", (), "StockPrepare", ()),
    (Article, "stock_a_terme", (), "StockATerme", ()),
    (Article, "stock_commande_contremarque", (), "StockCommandeContremarque", ()),
    (Article, "stock_reserve_contremarque", (), "StockReserveContremarque", ()),
    (Article, "stock_valeur", (D,), "StockValeur", (DT,)),
    (ArticleFactory, "exists_code_barre", ("123",), "ExistCodeBarre", ("123",)),
    (ArticleFactory, "read_code_barre", ("123",), "ReadCodeBarre", ("123",)),
    (ArticleFactory, "list_order_reference", (), "ListOrderReference", ()),
    (ArticleFactory, "list_order_designation", (), "ListOrderDesignation", ()),
    (ArticleFactory, "list_order_famille", (), "ListOrderFamille", ()),
    (ArticleFactory, "query_actif_order_reference", (), "QueryActifOrderReference", ()),
    (ArticleFactory, "query_mouvemente_order_reference", (), "QueryMouvementeOrderReference", ()),
    (ArticleFactory, "query_publie_order_reference", (), "QueryPublieOrderReference", ()),
    (
        ArticleFactory,
        "query_reference_order_reference",
        ("A", "B"),
        "QueryReferenceOrderReference",
        ("A", "B"),
    ),
    (DepotFactory, "exists", ("Main",), "ExistIntitule", ("Main",)),
    (DepotFactory, "exists_compteur", (3,), "ExistCompteur", (3,)),
    (DepotFactory, "read_compteur", (3,), "ReadCompteur", (3,)),
]


@pytest.mark.parametrize(
    ("cls", "method", "args", "member", "sent"),
    CASES,
    ids=[f"{c[0].__name__}.{c[1]}" for c in CASES],
)
def test_member_mapping(
    backend: FakeBackend,
    scope: ComScope,
    cls: type[ComWrapper],
    method: str,
    args: tuple[Any, ...],
    member: str,
    sent: tuple[Any, ...],
) -> None:
    backend.enums["{LIB-OBJETS100C}"] = SAGE_ENUMS
    raw = FakeDispatch(type_name=cls.__sage_interface__, auto=auto_result)
    obj = cls(ComDispatch(raw, scope, cls.__sage_interface__))
    getattr(obj, method)(*args)
    assert raw.log[-1][0] == member
    assert raw.log[-1][2] == sent


def test_unwrapped_types_are_importable() -> None:
    # Sanity: classes referenced in docs exist.
    assert Currency.__sage_interface__ == "IBPDevise2"
    assert Supplier.__sage_interface__ == "IBOFournisseur3"
