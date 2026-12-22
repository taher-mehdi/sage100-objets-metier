# Commercial (Gestion commerciale)

!!! note "Status"
    Read-only. Members come from the Sage Objets Métiers v12 reference and
    are unit-tested; verification on a real installation is pending.

```python
from sage100 import Credentials, open_commercial
from sage100.modules.commercial import FamilleType

with open_commercial(
    r"C:\Sage\Data\BIJOU.gcm",
    accounting_path=r"C:\Sage\Data\BIJOU.mae",
    credentials=Credentials.from_env(),
) as cial:
    ...
```

The linked accounting company is available as `cial.accounting`, with all
accounting factories (`cial.accounting.customers`, …).

## Factories

| Property | Factory | Objects | Lookups |
|---|---|---|---|
| `cial.articles` | `ArticleFactory` (`IBOArticleFactory3`) | `Article` | `exists(ref)`, `read(ref)`, `exists_code_barre`, `read_code_barre`, `list_order_*`, `query_*_order_reference`, `query_reference_order_reference(from, to)`, `query_famille(family)` |
| `cial.families` | `FamilyFactory` (`IBOFamilleFactory2`) | `Family` | `exists(type, code)`, `read(type, code)` |
| `cial.depots` | `DepotFactory` (`IBODepotFactory2`) | `Depot` | `exists(title)`, `read(title)`, `exists_compteur(n)`, `read_compteur(n)` |

Families are identified by **type and code** (`ExistCode(FamilleType, code)`),
so the type comes first:

```python
family = cial.families.read(FamilleType.DETAIL, "BIJOUX")
for article in cial.articles.query_famille(family):
    print(article.ar_ref, article.ar_design, article.stock_reel())
```

## Stock

`Article` exposes the whole-article stock methods documented by Sage:
`stock_reel()`, `stock_reserve()`, `stock_commande()`, `stock_dispo()`,
`stock_prepare()`, `stock_a_terme()`, the back-to-back variants, and the
dated `stock_qte(date)` / `stock_valeur(date)`. Per-gamme variants
(`...MonoGamme`, `...DoubleGamme`) are not wrapped yet.

```python
article = cial.articles.read("BAAR01")
print(article.stock_qte(date(2025, 12, 31)), article.stock_valeur(date(2025, 12, 31)))
```
