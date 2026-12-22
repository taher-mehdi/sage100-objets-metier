# Factories, objects and collections

sage100 mirrors the structure of Sage Objets Métiers so that Sage developers
recognise it, while behaving like ordinary Python.

| Sage concept | sage100 | Example |
|---|---|---|
| Application property `FactoryXxx` | factory property on the application | `cpta.customers` |
| `IBITypeObjectFactory` | `Factory` subclass | `CustomerFactory` |
| `ExistNumero` / `ReadNumero` … | `exists()` / `read()` | `cpta.customers.read("CARAT")` |
| `List`, `ListOrderXxx`, `QueryXxx` | method returning a `SageCollection` | `cpta.accounts.query_actif_order_numero()` |
| `IBICollection` (`Count`, 1-based `Item`) | `SageCollection` (0-based sequence) | `len(col)`, `col[0]`, `col[-1]`, `col[:10]` |
| `IBIPersistObject` | `PersistentObject` | `customer.read()`, `customer.ispersistant` |
| Property `CT_Num` | attribute `ct_num` | `customer.ct_num` |
| Object property `CompteGPrinc` | attribute returning a wrapper or `None` | `customer.comptegprinc.cg_num` |
| Method `Solde()`, `CT_Stat(n)` | method in snake_case | `customer.solde()`, `customer.ct_stat(1)` |
| Enumeration `TiersType` | `TypeLibEnum` subclass | `TiersType.CLIENT` |

## Naming rule

* **Properties** keep their Sage name, lower-cased: `CT_Intitule` →
  `ct_intitule`, `JO_NumPiece` → `jo_numpiece`, `CompteG` → `compteg`.
  Searching the Sage reference for a property therefore finds the attribute.
* **Methods** use the snake_case form of the Sage name:
  `QueryActifOrderNumero` → `query_actif_order_numero`, `StockReel` →
  `stock_reel`. The common lookups are shortened to `exists()`/`read()`; their
  docstrings name the Sage member.
* **Classes** use English names and document their interface:
  `Customer` (`IBOClient3`), `GeneralAccount` (`IBOCompteG3`).

## Reading values

Each attribute access is one COM call, converted to the declared type
(`str`, `bool`, `int`, `float`, `datetime | None`, enum, or another wrapper).
If Sage returns an unexpected type, `SageConversionError` names the field.

```python
customer = cpta.customers.read("CARAT")
print(customer.ct_intitule, customer.ct_encours)
print(customer.ct_type)  # TiersType.CLIENT
print(customer.adresse.ville)  # nested IAdresse
print(customer.derniere_facture())  # datetime or None
```

Read a field once and keep it in a variable rather than reading it in a loop:
values are not cached, because Sage may change them underneath you.

## Enumerations

Sage's reference warns that enumeration *numbers* may change between
versions; only the constant *names* are stable. sage100 therefore resolves
every enumeration by name from the type library installed on the machine:

```python
from sage100.modules.accounting import TiersType

clients = cpta.third_parties.query_type_numero_order_numero(TiersType.CLIENT, "A", "ZZZ")
```

Plain integers are still accepted for constants not declared yet. When Sage
returns a constant the Python enum does not declare (a newer version), the
attribute returns the raw `int`.

## Collections

```python
accounts = cpta.accounts.query_actif_order_numero()
print(len(accounts))  # Count
first = accounts[0]  # Item(1)
for account in accounts[:20]:
    print(account.cg_num, account.cg_intitule)
```

Iteration reads `Count` once, then calls `Item` for each element. Prefer
`list_forward()` over `list()` for a single pass: Sage documents it as faster.

## Lifetime

Every object belongs to the connection it came from. After `close()` (or
outside the `with` block) any access raises `SageConnectionError`; from
another thread, `SageThreadingError`. Factories are created once per
connection and released when it closes.

## Writing

Not yet: fields are read-only from Python in this version. Writes
(`Write`, `WriteDefault`, `Remove`) and processes such as accounting entries
come next, once read behaviour is verified on real installations.

## Reaching members that are not wrapped

Every wrapper exposes `.raw`, the underlying `ComDispatch`:

```python
journal = cpta.journals.read("VTE")
closing = journal.raw.call("TypePeriodCloture", datetime(2025, 1, 31))
```

Calls through `.raw` are thread-checked and error-mapped but not verified
against the Sage reference by this package.
