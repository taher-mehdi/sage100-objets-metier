# Accounting (Comptabilité)

!!! note "Status"
    Read-only. Members come from the Sage Objets Métiers v12 reference and
    are unit-tested; verification on a real installation is pending (see the
    [compatibility matrix](../compatibility.md)).

```python
from sage100 import Credentials, open_accounting
from sage100.modules.accounting import CompteGType, JournalType, TiersType

with open_accounting(r"C:\Sage\Data\BIJOU.mae", credentials=Credentials.from_env()) as cpta:
    ...
```

## Factories

| Property | Factory | Objects | Lookups |
|---|---|---|---|
| `cpta.journals` | `JournalFactory` (`IBOJournalFactory3`) | `Journal` | `exists(code)`, `read(code)` |
| `cpta.accounts` | `GeneralAccountFactory` (`IBOCompteGFactory3`) | `GeneralAccount` | `exists(num)`, `read(num)`, `list_order_*`, `query_actif_order_*`, `query_type_numero_order_numero(type, from, to)` |
| `cpta.third_parties` | `ThirdPartyFactory` (`IBOTiersFactory3`) | `ThirdParty` | `exists`, `read`, `list_order_*`, `query_actif_order_numero`, `query_mouvemente_order_numero`, `query_type_numero_order_numero` |
| `cpta.customers` | `CustomerFactory` (`IBOClientFactory3`) | `Customer` | `exists`, `read`, `list_order_classement` |
| `cpta.suppliers` | `SupplierFactory` (`IBOFournisseurFactory3`) | `Supplier` | `exists`, `read`, `list_order_classement` |
| `cpta.currencies` | `CurrencyFactory` (`IBPDeviseFactory2`) | `Currency` | `exists_code_iso`, `read_code_iso`, `exists_intitule`, `read_intitule` |
| `cpta.taxes` | `TaxFactory` (`IBOTaxeFactory3`) | `Tax` | `exists(code)` (`ExistCode`), `read(code)` (`ReadNumero`) |

Every factory also has `list()` and `list_forward()`.

## Examples

```python
# Journals
for journal in cpta.journals.list_forward():
    if journal.jo_type is JournalType.VENTE and not journal.jo_sommeil:
        print(journal.jo_num, journal.jo_intitule, journal.compteg.cg_num)

# Next piece number for a period
print(cpta.journals.read("VTE").next_ec_piece(date(2025, 3, 1)))

# Detail accounts in a range
for account in cpta.accounts.query_type_numero_order_numero(CompteGType.DETAIL, "401", "419"):
    print(account.cg_num, account.cg_intitule)

# A customer and its balances
carat = cpta.customers.read("CARAT")
print(carat.ct_intitule, carat.ct_encours, carat.solde(), carat.solde_non_echus())
print(carat.adresse.code_postal, carat.adresse.ville, carat.telecom.email)

# Currencies
usd = cpta.currencies.read_code_iso("USD")
eur = cpta.currencies.read_code_iso("EUR")
print(usd.convert(eur, 100.0))
```

## Class hierarchy

`ThirdParty` (`IBOTiers3`) → `TradingPartner` (`IBOTiersPart3`) →
`Customer` (`IBOClient3`) / `Supplier` (`IBOFournisseur3`). Members marked
"commercial module" (`portefeuille()`, `ct_delaitransport`…) are documented
by Sage as relevant only when Gestion commerciale is used.

The complete member list is in
[feature parity, section 5](../architecture/feature-parity.md#5-members-exposed-by-the-python-sdk-generated)
and the [API reference](../api-reference/accounting.md).
