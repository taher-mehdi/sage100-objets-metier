"""Read-only checks of the business wrappers against a real Sage test company.

These tests make no assumption about the data beyond "the company has at
least one record of each kind"; they read objects back by their own keys and
read **every declared field**, so a run lists precisely which members work on
the installed Sage version. Attach the output to a compatibility report.
"""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any

import pytest

from sage100 import (
    AccountingApplication,
    CommercialApplication,
    Credentials,
    Sage100Error,
    open_accounting,
    open_commercial,
)
from sage100.com.typelib import TypeLibEnum
from sage100.modules.accounting import CompteGType, TiersType
from sage100.objects import ComWrapper, SageCollection

pytestmark = pytest.mark.integration


@pytest.fixture(scope="module")
def cpta(mae_path: str, credentials: Credentials) -> Iterator[AccountingApplication]:
    with open_accounting(mae_path, credentials=credentials) as app:
        yield app


@pytest.fixture(scope="module")
def cial(mae_path: str, gcm_path: str, credentials: Credentials) -> Iterator[CommercialApplication]:
    with open_commercial(gcm_path, accounting_path=mae_path, credentials=credentials) as app:
        yield app


def first(collection: SageCollection[Any]) -> Any:
    if len(collection) == 0:
        pytest.skip("no record of this kind in the test company")
    return collection[0]


def read_all_fields(obj: ComWrapper) -> dict[str, str]:
    """Read every declared field; return {field: error} for the ones that fail."""
    failures: dict[str, str] = {}
    for name in type(obj).sage_fields():
        try:
            value = getattr(obj, name)
            if isinstance(value, ComWrapper):
                value.release()
        except Sage100Error as exc:
            failures[name] = f"{type(exc).__name__}: {exc.message}"
    return failures


def check_fields(obj: ComWrapper) -> None:
    failures = read_all_fields(obj)
    assert not failures, f"{type(obj).__name__}: {failures}"


# ------------------------------------------------------------------ accounting
def test_journal_round_trip(cpta: AccountingApplication) -> None:
    journal = first(cpta.journals.list())
    assert cpta.journals.exists(journal.jo_num)
    again = cpta.journals.read(journal.jo_num)
    assert again.jo_intitule == journal.jo_intitule
    assert isinstance(again.jo_type, TypeLibEnum)  # resolved from the real type library
    check_fields(again)


def test_general_accounts(cpta: AccountingApplication) -> None:
    account = first(cpta.accounts.list())
    assert cpta.accounts.read(account.cg_num).cg_num == account.cg_num
    check_fields(account)
    details = cpta.accounts.query_type_numero_order_numero(CompteGType.DETAIL, "0", "99999999")
    for item in details[:5]:
        assert item.cg_type is CompteGType.DETAIL


def test_third_parties(cpta: AccountingApplication) -> None:
    tiers = first(cpta.third_parties.list_order_numero())
    check_fields(tiers)
    assert isinstance(tiers.solde(), float)
    same_type = cpta.third_parties.query_type_numero_order_numero(
        tiers.ct_type, tiers.ct_num, tiers.ct_num
    )
    assert [t.ct_num for t in same_type] == [tiers.ct_num]


def test_customers(cpta: AccountingApplication) -> None:
    customers = cpta.third_parties.query_type_numero_order_numero(
        TiersType.CLIENT, "", "ZZZZZZZZZZ"
    )
    customer = cpta.customers.read(first(customers).ct_num)
    check_fields(customer)
    if customer.adresse is not None:
        check_fields(customer.adresse)
    customer.derniere_facture()
    customer.solde_non_echus()


def test_currencies_and_taxes(cpta: AccountingApplication) -> None:
    for collection in (cpta.currencies.list(), cpta.taxes.list()):
        for item in collection[:3]:
            check_fields(item)


# ------------------------------------------------------------------ commercial
def test_articles(cial: CommercialApplication) -> None:
    article = first(cial.articles.list_order_reference())
    assert cial.articles.exists(article.ar_ref)
    check_fields(cial.articles.read(article.ar_ref))
    assert isinstance(article.stock_reel(), float)


def test_family_lookup_with_enum_argument(cial: CommercialApplication) -> None:
    article = first(cial.articles.list_order_famille())
    family = article.famille
    if family is None:
        pytest.skip("article has no family")
    check_fields(family)
    assert cial.families.exists(family.fa_type, family.fa_codefamille)
    assert (
        cial.families.read(family.fa_type, family.fa_codefamille).fa_intitule == family.fa_intitule
    )


def test_depots(cial: CommercialApplication) -> None:
    depot = first(cial.depots.list())
    check_fields(depot)
    assert cial.depots.read(depot.de_intitule).compteur == depot.compteur
    assert cial.depots.exists_compteur(depot.compteur)
