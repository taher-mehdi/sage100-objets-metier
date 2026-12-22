# Architecture and migration plan

## Package layout

The layout follows the brief, adjusted by the audit: modules exist only once
they have content, and Sage business code is kept apart from COM plumbing.

```text
src/sage100/
├── __init__.py          public API re-exports, NullHandler
├── __main__.py          `python -m sage100 doctor`
├── _version.py
├── py.typed
├── exceptions.py        exception hierarchy
├── config.py            Credentials, CompanyLocation
├── client.py            open_accounting / open_commercial, application objects
├── com/                 no Sage knowledge in here
│   ├── backend.py       ComBackend protocol + pywin32 implementation (only pywin32 import)
│   ├── runtime.py       ComApartment (STA enter/exit)
│   ├── lifecycle.py     ComScope (thread affinity, closed state)
│   ├── activation.py    create_object
│   ├── dispatch.py      ComDispatch (get/call/set, DISPID cache, error mapping)
│   ├── conversion.py    Python <-> VARIANT policy, NOTHING
│   └── hresult.py       HRESULT constants, translate()
└── discovery/
    ├── registry.py      RegistryReader protocol, WinRegistryReader, DictRegistry
    ├── pe.py            DLL architecture from the PE header
    └── installation.py  discover(), SageInstallation, SageModule
```

Phase 3a added (implemented):

```text
├── objects/             generic Sage object model (no business specifics)
│   ├── base.py          SageObject + Field descriptors (typed, read-only/read-write)
│   ├── persist.py       IBIPersistObject capabilities (write, read, refresh, remove…)
│   ├── factory.py       IBITypeObjectFactory capabilities (create, list, read by OID)
│   └── collection.py    SageCollection[T] (len, iteration, 0-based indexing)
└── modules/
    ├── accounting/      journals, accounts, third parties, currencies, taxes (3a); entries, encoder (3b)
    └── commercial/      articles, families, depots (3a); documents and lines (3b)
```

### Layering rules

1. Only `com/backend.py` imports pywin32; only `discovery/registry.py`
   imports `winreg`. Everything else is testable on Linux.
2. `com/` knows nothing about Sage. `objects/` knows Sage's generic
   interfaces (`IBIPersistObject`, `IBITypeObjectFactory`, `IBICollection`).
   `modules/` holds business objects and nothing generic.
3. Every Sage member exposed by a typed wrapper is declared once, with its
   Sage name verbatim, its Python type and its verification status, so that
   `feature-parity.md` can be generated from code in Phase 4.

### Phase 3a shape (as implemented)

```python
class Customer(TradingPartner):  # IBOClient3
    __sage_interface__ = "IBOClient3"
    ct_assurance = FloatField("CT_Assurance", "Credit insurance ceiling.", writable=True)
    ct_controlenc = EnumField("CT_ControlEnc", ClientEncoursCtrlType, writable=True)

    def risque_reel(self) -> float:  # RisqueReel()
        return self._call_as(FloatField("RisqueReel"))


class CustomerFactory(Factory[Customer]):  # IBOClientFactory3
    __sage_interface__ = "IBOClientFactory3"
    item_type = Customer

    def read(self, number: str) -> Customer:  # ReadNumero(sNum)
        return self._read("ReadNumero", number)


with open_accounting(mae) as cpta:
    carat = cpta.customers.read("CARAT")
    print(carat.ct_intitule, carat.ct_type)  # TiersType.CLIENT, resolved by name
```

## Prioritised migration plan

| Phase | Scope | Exit criteria |
|---|---|---|
| **1 — Audit** ✅ | Source audit, parity inventory, licensing, naming, this plan | Documents in `docs/architecture/` |
| **2 — Foundation** ✅ (code) / 🧪 (Windows) | Packaging, lint/type/test tooling, COM runtime, discovery, activation, conversion, errors, connection lifecycle, doctor CLI, CI | Unit tests green on Linux and Windows CI; contract tests green on Windows x86; **integration tests green on a real Sage test company** |
| **3a — Read model** ✅ (code) / 🧪 (Sage) | `objects/` framework; journals, general accounts, third parties (clients, suppliers), currencies, taxes; articles, families, depots; collections and `List*`/`Query*` with correct argument types | Each member verified on Bijou and recorded |
| **3b — Writes** | `IBIPersistObject` writes on the above; accounting entries through `IPMEncoder` (`CreateProcess_Encoder`); sales/purchase document headers and lines with `DocumentType` enums | Write tests isolated to a test company, rollback/cleanup documented |
| **3c — Breadth** | Remaining commercial documents, stock, parameters, souches, barèmes, analytics, contacts — prioritised by user demand | Per-feature verification |
| **4 — Reliability & performance** | Thread-safety review, contract tests vs Rust behaviour where meaningful, benchmarks separating COM time from Python overhead, generated parity table | Benchmarks published with environment details |
| **5 — Documentation & community** | Full guides for each module, API reference completeness, Discussions, good-first-issues | `mkdocs build --strict` with no undocumented public API |
| **6 — Release readiness** | Package build/install checks on Windows x86, licence and dependency review, release report | Maintainer approves the first TestPyPI then PyPI release |

### Why this order

* The argument-order and VARIANT defects found in the Rust code invalidate
  most of its multi-argument and date/currency behaviour; porting wrappers
  before the COM layer is proven on Windows would copy those bugs.
* Read-only lookups are safe to verify on a sample company and cover most
  integration use cases (exports, reporting, synchronisation).
* Writes need the persistence and transaction semantics of Sage objects to be
  understood first (`Write`, `WriteDefault`, `CouldModified`, locking).
