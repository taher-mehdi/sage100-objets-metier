"""Business wrappers against a simulated company.

Checks member names, argument order and conversions as sent to COM. Whether
the real Sage objects behave the same is covered by integration tests.
"""

from __future__ import annotations

import datetime as dt
import importlib
import inspect
import pkgutil

import pytest

import sage100.modules
from sage100 import SageConnectionError, open_accounting, open_commercial
from sage100.modules.accounting import (
    CompteGType,
    Customer,
    GeneralAccount,
    JournalType,
    ThirdParty,
    TiersType,
)
from sage100.modules.commercial import FamilleType, Family, SuiviStockType
from sage100.objects import ComWrapper, Factory

from fakes import (
    CIAL_CLSID,
    CPTA_CLSID,
    SAGE_ENUMS,
    FakeBackend,
    FakeDispatch,
    make_application,
    make_collection,
    make_factory,
    make_record,
)

MAE = r"C:\Sage\BIJOU.mae"
GCM = r"C:\Sage\BIJOU.gcm"


def cpta_world() -> FakeDispatch:
    app = make_application("BSCPTAApplication100c")
    account_411 = make_record(
        "IBOCompteG3", CG_Num="4110000", CG_Intitule="Clients", CG_Type=30, Taxe=None
    )
    account_706 = make_record("IBOCompteG3", CG_Num="7060000", CG_Intitule="Prestations")
    journal = make_record(
        "IBOJournal3",
        JO_Num="VTE",
        JO_Intitule="Ventes",
        JO_Type=10,
        JO_Sommeil=False,
        CompteG=account_706,
        NextEC_Piece=lambda period: f"VT{period:%Y%m}001",
    )
    customer = make_record(
        "IBOClient3",
        CT_Num="CARAT",
        CT_Intitule="Carat SARL",
        CT_Type=20,
        CT_Encours=15000.0,
        CT_Prospect=False,
        CT_DateCreate=dt.datetime(2020, 3, 1),
        DerniereFacture=lambda: dt.datetime(1899, 12, 30),
        Solde=lambda: 1234.5,
        CT_Stat=lambda n: f"stat{n}",
        Adresse=make_record("IAdresse", Ville="Metz", CodePostal="57000"),
        CompteGPrinc=account_411,
    )
    tiers_factory = make_factory(
        "IBOTiersFactory3",
        {"CARAT": customer},
        extra={
            "QueryTypeNumeroOrderNumero": lambda t, a, b: make_collection(
                [customer] if t == 20 and a <= "CARAT" <= b else []
            )
        },
    )
    app.prop("FactoryJournal", make_factory("IBOJournalFactory3", {"VTE": journal}), readonly=True)
    app.prop(
        "FactoryCompteG",
        make_factory(
            "IBOCompteGFactory3",
            {"4110000": account_411, "7060000": account_706},
            extra={
                "QueryTypeNumeroOrderNumero": lambda t, a, b: make_collection(
                    [account_411] if t == 30 else []
                )
            },
        ),
        readonly=True,
    )
    app.prop("FactoryTiers", tiers_factory, readonly=True)
    app.prop("FactoryClient", make_factory("IBOClientFactory3", {"CARAT": customer}), readonly=True)
    app.prop("FactoryFournisseur", make_factory("IBOFournisseurFactory3", {}), readonly=True)
    devise = make_record("IBPDevise2", D_Intitule="Dollar US", D_CodeISO="USD")
    devise.method("Convert", lambda target, amount: amount * 2)
    app.prop(
        "FactoryDevise",
        make_factory(
            "IBPDeviseFactory2", {"USD": devise}, exist="ExistCodeISO", read="ReadCodeISO"
        ),
        readonly=True,
    )
    tva = make_record("IBOTaxe3", TA_Code="C20", TA_Taux=20.0)
    app.prop(
        "FactoryTaxe",
        make_factory("IBOTaxeFactory3", {"C20": tva}, exist="ExistCode", read="ReadNumero"),
        readonly=True,
    )
    return app


@pytest.fixture
def cpta_backend(backend: FakeBackend) -> FakeBackend:
    backend.enums["{LIB-OBJETS100C}"] = SAGE_ENUMS
    backend.register(CPTA_CLSID, cpta_world)
    return backend


def test_journals(cpta_backend: FakeBackend) -> None:
    with open_accounting(MAE, clsid=CPTA_CLSID, backend=cpta_backend) as cpta:
        assert cpta.journals.exists("VTE")
        assert not cpta.journals.exists("XXX")
        journal = cpta.journals.read("VTE")
        assert journal.jo_num == "VTE"
        assert journal.jo_type is JournalType.VENTE
        assert journal.jo_sommeil is False
        assert isinstance(journal.compteg, GeneralAccount)
        assert journal.compteg.cg_num == "7060000"
        assert journal.next_ec_piece(dt.date(2025, 3, 15)) == "VT202503001"
        assert [j.jo_num for j in cpta.journals.list()] == ["VTE"]
        assert repr(journal) == "<Journal 'VTE'>"


def test_accounts_query_sends_enum_value_in_first_position(cpta_backend: FakeBackend) -> None:
    with open_accounting(MAE, clsid=CPTA_CLSID, backend=cpta_backend) as cpta:
        found = cpta.accounts.query_type_numero_order_numero(CompteGType.DETAIL, "4", "5")
        assert [a.cg_num for a in found] == ["4110000"]
        assert found[0].cg_type is CompteGType.DETAIL
        assert found[0].taxe is None


def test_customers_and_third_parties(cpta_backend: FakeBackend) -> None:
    with open_accounting(MAE, clsid=CPTA_CLSID, backend=cpta_backend) as cpta:
        carat = cpta.customers.read("CARAT")
        assert isinstance(carat, Customer)
        assert carat.ct_intitule == "Carat SARL"
        assert carat.ct_type is TiersType.CLIENT
        assert carat.ct_encours == 15000.0
        assert carat.ct_datecreate == dt.datetime(2020, 3, 1)
        assert carat.derniere_facture() is None  # COM day zero
        assert carat.solde() == 1234.5
        assert carat.ct_stat(2) == "stat2"
        assert carat.adresse is not None
        assert carat.adresse.ville == "Metz"
        assert carat.comptegprinc is not None
        assert carat.comptegprinc.cg_num == "4110000"
        found = cpta.third_parties.query_type_numero_order_numero(TiersType.CLIENT, "A", "Z")
        assert [t.ct_num for t in found] == ["CARAT"]
        assert isinstance(found[0], ThirdParty)
        assert (
            len(cpta.third_parties.query_type_numero_order_numero(TiersType.CLIENT, "X", "Z")) == 0
        )
        assert not cpta.suppliers.exists("CARAT")


def test_currencies_and_taxes(cpta_backend: FakeBackend) -> None:
    with open_accounting(MAE, clsid=CPTA_CLSID, backend=cpta_backend) as cpta:
        usd = cpta.currencies.read_code_iso("USD")
        assert usd.d_intitule == "Dollar US"
        assert usd.convert(usd, 10) == 20.0
        assert cpta.taxes.exists("C20")
        assert cpta.taxes.read("C20").ta_taux == 20.0


def test_factories_are_cached_and_released(cpta_backend: FakeBackend) -> None:
    cpta = open_accounting(MAE, clsid=CPTA_CLSID, backend=cpta_backend)
    first = cpta.journals
    assert cpta.journals is first
    journal = first.read("VTE")
    cpta.close()
    assert first.raw.released
    with pytest.raises(SageConnectionError, match="closed"):
        _ = journal.jo_num
    with pytest.raises(SageConnectionError, match="closed"):
        _ = cpta.journals


# ------------------------------------------------------------------ commercial
def cial_world() -> FakeDispatch:
    app = make_application("BSCIALApplication100c")
    family = make_record("IBOFamille3", FA_CodeFamille="BIJOUX", FA_Intitule="Bijoux", FA_Type=40)
    article = make_record(
        "IBOArticle3",
        AR_Ref="BAAR01",
        AR_Design="Bague argent",
        AR_SuiviStock=51,
        AR_PrixVen=99.9,
        Famille=family,
        StockReel=lambda: 12.0,
        StockQte=lambda when: 7.0 if when == dt.datetime(2025, 1, 31) else 0.0,
    )
    families = FakeDispatch(type_name="IBOFamilleFactory2")
    families.method("ExistCode", lambda t, code: t == 40 and code == "BIJOUX")
    families.method("ReadCode", lambda t, code: family)
    app.prop(
        "FactoryArticle",
        make_factory(
            "IBOArticleFactory3",
            {"BAAR01": article},
            exist="ExistReference",
            read="ReadReference",
            extra={"QueryFamille": lambda fam: make_collection([article] if fam is family else [])},
        ),
        readonly=True,
    )
    app.prop("FactoryFamille", families, readonly=True)
    depot = make_record("IBODepot3", DE_Intitule="Bijou SA", DE_Code="01", Compteur=1)
    app.prop(
        "FactoryDepot",
        make_factory(
            "IBODepotFactory2", {"Bijou SA": depot}, exist="ExistIntitule", read="ReadIntitule"
        ),
        readonly=True,
    )
    return app


def test_commercial_objects(backend: FakeBackend) -> None:
    backend.enums["{LIB-OBJETS100C}"] = SAGE_ENUMS
    backend.register(CPTA_CLSID, cpta_world)
    backend.register(CIAL_CLSID, cial_world)
    with open_commercial(
        GCM,
        accounting_path=MAE,
        accounting_clsid=CPTA_CLSID,
        commercial_clsid=CIAL_CLSID,
        backend=backend,
    ) as cial:
        # enum in first position, code second
        assert cial.families.exists(FamilleType.DETAIL, "BIJOUX")
        assert not cial.families.exists(FamilleType.TOTAL, "BIJOUX")
        family = cial.families.read(FamilleType.DETAIL, "BIJOUX")
        assert isinstance(family, Family)
        article = cial.articles.read("BAAR01")
        assert article.ar_design == "Bague argent"
        assert article.ar_suivistock is SuiviStockType.SERIE
        assert article.famille is not None
        assert article.famille.fa_codefamille == "BIJOUX"
        assert article.stock_reel() == 12.0
        assert article.stock_qte(dt.date(2025, 1, 31)) == 7.0  # date sent as datetime
        assert [a.ar_ref for a in cial.articles.query_famille(family)] == ["BAAR01"]
        depot = cial.depots.read("Bijou SA")
        assert depot.compteur == 1
        # accounting factories of the linked company
        assert cial.accounting.customers.exists("CARAT")


# ------------------------------------------------------------------ conventions
def _wrappers() -> list[type[ComWrapper]]:
    found: list[type[ComWrapper]] = []
    for info in pkgutil.walk_packages(sage100.modules.__path__, "sage100.modules."):
        module = importlib.import_module(info.name)
        for _, cls in inspect.getmembers(module, inspect.isclass):
            if issubclass(cls, ComWrapper) and cls.__module__ == module.__name__:
                found.append(cls)
    return found


def test_field_names_follow_the_lowercase_rule() -> None:
    wrappers = _wrappers()
    assert len(wrappers) >= 18
    for cls in wrappers:
        for attr, field in cls.sage_fields().items():
            assert attr == field.sage_name.lower(), f"{cls.__name__}.{attr} vs {field.sage_name}"


def test_every_wrapper_declares_its_sage_interface() -> None:
    for cls in _wrappers():
        assert cls.__sage_interface__.startswith(("IBO", "IBP")), cls
        if issubclass(cls, Factory):
            assert cls.__sage_interface__.endswith(("Factory", "Factory2", "Factory3")), cls
            assert cls.item_type is not ComWrapper, cls
