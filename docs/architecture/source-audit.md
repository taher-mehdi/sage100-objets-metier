# Source audit: objets_metier_rs 1.0.3

This document records what the Rust library `objets_metier_rs` actually does,
what evidence exists that it works, and the decisions taken for the Python
SDK. It is the reference for "why is the Python design different?".

**Audited snapshot:** crate `objets_metier_rs` **1.0.3**
(VCS `146774c81a9656c7b086941061f1be78b58c2991`), 186 Rust source files,
~33,500 lines, plus examples, tests, benches and docs. The audit was done by
reading the source and cross-checking every COM member name the Rust code
invokes against the *Sage 100 Objets Métiers v12.00* reference shipped in the
crate's `docs/` folder. No Sage installation was available during the audit,
so **nothing below is runtime-verified**; runtime claims are quoted from the
Rust project's own notes and labelled as such.

## 1. Licensing and provenance

| Item | Finding | Consequence |
|---|---|---|
| Rust crate | MIT, © 2024-2025 Matthieu Castelain (`LICENSE`, `Cargo.toml`) | Reuse permitted with attribution. |
| Python SDK | New implementation; **no Rust code is translated or copied**. The audit informed the design only. | MIT under the new project's own copyright. Credited in the README "Acknowledgements". |
| `docs/V12_Sage 100cloud Objets métiers v1200.md` (1.1 MB) | Markdown conversion of Sage's proprietary reference manual; its own header reserves all rights to Sage. | **Must not be redistributed** in this repository. Used locally for verification; only member names and arities (facts about the API) are cited. |
| `pywin32` | PSF licence, wheels for `win32` on CPython 3.11–3.14 (checked: build 312). | Compatible with MIT. |
| Other Rust dependencies (`windows`, `winreg`, `chrono`, `serde`, `thiserror`, `lazy_static`, `criterion`) | MIT/Apache-2.0 | Not used by the Python SDK. |

## 2. Architecture of the Rust library

```
objets_metier_rs
├── com/            COM plumbing (IDispatch, VARIANT, CLSID discovery, collections)
├── errors/         SageError enum (thiserror-style, hand-written Display)
├── cache/          Generic TTL cache (not wired into anything)
└── wrappers/
    ├── cpta/       CptaApplication, ILoggable, 37 factory + 36 object wrappers,
    │               PMEncoder process, 5 traits
    └── cial/       CialApplication, 38 factory + 38 object wrappers (+4 dead *_old.rs)
```

Every wrapper is a struct holding an `IDispatch` and exposing one Rust method
per COM member, each implemented as `call_method_by_name("Member", &[...])`
(late binding: `GetIDsOfNames` + `Invoke` on every call). 2,389 public
functions in `wrappers/`.

### 2.1 COM layer (`src/com`)

| File | Responsibility | Findings |
|---|---|---|
| `instance.rs` | `ComInstance`: `CoInitializeEx(STA)` + `CoCreateInstance` (inproc \| local), owns COM init, `!Send` marker | Balanced init/uninit per instance. Member listing uses *name-based heuristics* to guess property vs method and parameter counts (not type info). |
| `dispatch.rs` | `SafeDispatch`: `Invoke` wrappers, `PROPERTYPUT` via `DISPID_PROPERTYPUT` | **Arguments are passed to `DISPPARAMS.rgvarg` in call order**, but COM requires *reverse* order. Every multi-argument call is therefore reversed on the wire unless the caller pre-reversed it by hand (some do, most do not). VARIANT arguments are never cleared (BSTR/IDispatch leaks). No `PROPERTYPUTREF`. |
| `variant.rs` | `SafeVariant` enum ↔ `VARIANT` | Reads only EMPTY, NULL, BSTR, BOOL, I2, I4, R4, R8, DISPATCH; **`VT_DATE`, `VT_CY`, `VT_DECIMAL`, `VT_I8`, unsigned types come back as `Unknown("Type VARIANT VT_7…")` strings**. Writing `Currency`, `Date`, `I8`, `Error`… **silently sends `VT_EMPTY`** (with a `println!`). `I2` is widened to `I4`. VARIANT fields are written by raw pointer offsets. |
| `clsid_resolver.rs` | Registry scan for ProgIDs/CLSIDs in HKCR/HKCU/HKLM × native/32/64 views | Solid logic (CurVer, `.1` fallback, ranking, server-key check) with unit tests on the pure parts. Enumerates every key of the classes root up to 7 times per call; no caching; does not check DLL bitness. |
| `collection.rs` | `IBICollection` wrapper, 1-based `Item`, typed iterator | Correct and useful. |
| `safe_string.rs` | BSTR helper | Unused. |

### 2.2 Errors (`src/errors`)

`SageError` enum: `ComError{hresult}`, `ConnectionError`, `AuthenticationError`,
`MethodCallError{name,id,message}`, `ConversionError`, `ValidationError`,
`DatabaseNotOpen`, `ClassNotRegistered`, `InvalidParameter`,
`UnsupportedOperation`, `RegistryError`, `InternalError`. In practice almost
every failure surfaces as `MethodCallError` with the text of `EXCEPINFO`; the
HRESULT of a failed `Invoke` is discarded, and `ConnectionError`/
`AuthenticationError`/`DatabaseNotOpen` are never constructed.

### 2.3 Cache (`src/cache`)

`FactoryCache<K,V>` (TTL map behind `RwLock`) and `CachedFactory<F>`. The cache
is **exported but not used by any wrapper**; `CachedFactory` never reads its
store. The README's "cache performant" claim has no effect on COM calls. The
only benchmarks of it (`benches/factory_benchmarks.rs`) measure the HashMap.

### 2.4 Application wrappers

* `CptaApplication`: `new(clsid)`, `new_auto()` (prints to stdout),
  `new_version()`, `from_prog_id()`; `Name` get/put, `Open`, `Close`,
  `Create`, `IsOpen`, `DatabaseInfo`, `Loggable`, `CreateProcess_Encoder`, and
  **21 typed factory accessors** (+2 raw) for 37 CPTA factory wrappers.
  `FactoryEcritureIn` is reachable through `PMEncoder`; the other 15
  (`FactoryCodeRisque`, `FactoryDossier`, `FactoryTiersStat`, …) are
  **unreachable**: nothing constructs them.
* `CialApplication`: same lifecycle plus `CptaApplication` put (link), `Open`
  with a parameter (not in the reference), `Synchro`, `ReadFrom()` without its
  required stream argument, and 38 factory accessors.
* `ILoggable`: `UserName`, `UserPwd`, `IsLogged`, `IsAdministrator` (in the
  reference) plus `ServiceId`, `ServiceName`, `ApplicationToken` (not in the
  v12 reference).
* `PMEncoder` (`IPMEncoder`): journal, date, currency, entry header fields,
  `FactoryEcritureIn`, `Debit/Credit/Solde`, `CanProcess`, `Process`, `Errors`;
  plus `AddTiersPart` and `Equilibrer`, which the reference defines **with
  required arguments** (`AddTiersPart(pTiers, …)`, `Equilibrer(pCompteG)`)
  but Rust calls **without any**, and `ListEcrituresOut` (the reference spells
  it both `ListEcrituresOut` in prose and `ListEcritureOut` in the member
  table; to be settled at runtime). Dates are passed
  as strings (`"2025-01-15"`) and rely on locale-dependent COM coercion.

### 2.5 Traits

`FactoryCreate`, `FactoryRead` (`list`, `list_forward`, `query_predicate`),
`FactoryReadBy*`, `FactorySyncable`, `InfoLibreCapable`. They provide uniform
signatures but also encourage "generic CRUD" methods on factories where Sage
does not offer them (e.g. `QueryPredicate`, `_QuerySynchro` with no arguments,
`ExistIntitule()` with no argument).

## 3. Verification of the wrapper surface against the Sage reference

`scripts/parity_inventory.py` extracts every COM member name each wrapper
invokes and checks it against the signatures in the v12 reference. Summary
(counted per file, so shared names such as `Write` count once per wrapper):

| Category | Count | Meaning |
|---|---:|---|
| Member references | 1,820 | across 186 files |
| Name found in the reference (arity OK) | 1,026 | plausible; still needs runtime confirmation |
| Field-like names (`CT_Num`, `AR_Design`, `cbMarq`…) | 477 | database fields exposed as properties; the reference does not list them all; **must be checked at runtime** |
| Name in the reference, **wrong argument count** | 56 | will fail with `DISP_E_BADPARAMCOUNT`/type mismatch (e.g. `ReadFrom()` without stream, `QueryTiers` with 1 of 5 args, `QueryCompteG` with 1 of 3, `QueryDepotEmplacement` with 2 of 1, `ExistIntitule()` with none, `AddTiersPart()`/`Equilibrer()` with none) |
| **Not in the reference** | 209 | invented, renamed or version-specific (e.g. `FactoryAdresse`/`FactoryContact` where Sage has `FactoryClientLivraison`/`FactoryTiersContact`, `RecalculateTotals`, `SendEmail`, `PrintPreview`, `TransferTo`, `ValidateDocument`, `AddPayment`, `ListByTiers`, `QueryVille`, `ReadByTiersNom`, `QueryPredicate`) |
| `SetXxx` pseudo-setters | 64 | e.g. `SetAN_Abrege`, `SetCT_Intitule`; COM properties are assigned with `PROPERTYPUT`, not called as methods — **these cannot work** |

Signature mismatches that are not caught by arity alone were also found, for
example `FactoryEcriture.QueryJournalPeriode(journal: &str, periode: i32)`
while the reference is `QueryJournalPeriode(Journal As IBOJournal3, DatePeriode As Date)`.

The full per-file table is in [feature-parity.md](feature-parity.md).

!!! note "Correction (Phase 3a)"
    The first version of this audit parsed reference tables line by line and
    missed members whose cells span several lines. It wrongly listed
    `AddTiersPart`, `Equilibrer` and several application `Factory*`
    properties as absent from the reference. The extractor now parses whole
    table cells; the figures above are the corrected ones.

## 4. Evidence of runtime behaviour in the Rust project

| Evidence | What it shows |
|---|---|
| `examples/ERREUR_VALEUR_INVALIDE.md`, `EXEMPLE_COMMANDE_NOTES.md` | Author ran against the Bijou sample: CPTA open with `<Administrateur>`, `FactoryClient.ExistNumero/ReadNumero("CARAT")`, `FactoryArticle.ExistReference/ReadReference`, `FactoryDocumentVente.CreateType(1)` + `Write` after linking CIAL to CPTA. |
| `docs/KNOWN_ISSUES.md` | `ExistPiece`/`ReadPiece`/`CreateType` with `DocumentType` fail with `DISP_E_TYPEMISMATCH`; `_QuerySynchro*` called without their 3 required arguments. Consistent with the argument-order defect (two-argument calls reversed on the wire). |
| `tests/cial_*` | All Sage-dependent tests are `#[ignore]` and behind a feature flag. `test_cial_application_creation` calls `CialApplication::new("Objets100c.CIAL")`, which cannot parse as a CLSID, and `test_factory_depot` calls `ExistCompteur()` without its required argument: these tests **cannot pass as written**, contradicting the "Testée ✅ 100%" table in `tests/README_CIAL_TESTS.md`. |
| `benches/` | Benchmarks need Sage and mostly time cache/HashMap operations. No recorded results. |
| README "Production Ready", "97%/100% coverage" | Coverage counts wrapper *files*, not verified members. Not supported by the evidence above. |

Conclusion: **verified-by-evidence** functionality is limited to opening
CPTA (and CIAL linked to CPTA) on a file database, authentication properties,
client/article existence and lookup by key, reading a handful of fields, and
creating + writing a sales document header. Everything else is unverified.

## 5. Facts established from the Sage reference (v12.00)

These shape the Python design and are cited from the reference:

* Objets Métiers is a **32-bit ActiveX** (`Objets100c.dll`); applications must
  run as 32-bit (x86). → The SDK targets **32-bit CPython** and explains
  bitness mismatches.
* ProgIDs `Objets100c.Cpta.Stream(.1)` and `Objets100c.Cial.Stream(.1)`;
  classes `BSCPTAApplication100c` and `BSCIALApplication100c`; install path
  under *Common Files\Sage\Objets métiers*; side-by-side (registration-free)
  deployment is also possible.
* Opening a commercial database: configure a `BSCPTAApplication100c` (Name,
  credentials) **without opening it**, assign it to
  `BSCIALApplication100c.CptaApplication`, set the commercial `Name` (a
  **`.gcm`** file), then `Open()` the commercial object, which opens both;
  `Close()` closes both. The Rust examples instead open the CPTA first and
  point both objects at the same `.mae` file.
* `CompanyServer` / `CompanyDatabaseName` may replace `Name` (SQL editions).
  Not supported by the Rust library.
* Collections (`IBICollection`) are 1-based `Count`/`Item`.
* Persisted objects share `IBIPersistObject` (`Write`, `WriteDefault`, `Read`,
  `Refresh`, `Remove`, `SetDefault`, `CouldModified`, `IsModified`,
  `IsPersistant`, `Factory`, `OID`, `Cmp`). Factories share
  `IBITypeObjectFactory` (`Create`, `List`, `ListForward`, `Read(OID)`,
  `ReadFrom(stream)`).

## 6. Rust → Python design decisions

| # | Rust approach | Python decision | Why |
|---|---|---|---|
| D1 | Hand-written `IDispatch::Invoke`, manual VARIANT layout | Use **pywin32** `PyIDispatch.Invoke` behind a small `ComBackend` protocol | pywin32 handles argument reversal, VARIANT lifetimes and type coercion; the protocol keeps everything else testable without Windows. |
| D2 | One method per member, 2,389 functions | (Phase 3) **Declarative field descriptors** and small typed factory classes; only verified members exposed | Same coverage with far less code; each member carries a verification status. |
| D3 | `SafeVariant` with lossy fallbacks | Explicit conversion table; lossy/ambiguous values raise `SageConversionError`; `NOTHING` sentinel for null objects | Requirement: never silently convert. |
| D4 | `GetIDsOfNames` on every call | DISPIDs cached **per interface IID**, never live proxies | Removes one COM round-trip per call safely. |
| D5 | Each `ComInstance` calls `CoInitializeEx` | `ComApartment` owned by each opened application; thread affinity enforced by `ComScope` on every call | Deterministic init/uninit on the same thread; clear errors instead of hangs. |
| D6 | Factories return new wrappers; COM refs released on `Drop` | Context managers + `release()`; closing a connection invalidates all objects created from it; `__del__` only warns | Python GC timing is not deterministic. |
| D7 | `SageError` with mostly `MethodCallError` | Hierarchy keyed on the **HRESULT** (`SageObjectError`, `SageOperationError`, `SageThreadingError`, `SageInstallationError`…) carrying operation, HRESULT, Sage `scode` and argument position | Actionable, catchable categories. |
| D8 | CLSID resolver without bitness check | Same resolution rules + **PE header architecture check** + `python -m sage100 doctor` | The 32/64-bit mismatch is the most common setup failure. |
| D9 | Unused TTL cache | **No cache** in Phase 2; only discovery results and DISPIDs are memoised | Nothing measured justifies caching live objects; documented in the performance guide. |
| D10 | `new_auto()` prints to stdout | `logging` (`sage100.*` loggers, `NullHandler`), no prints | Library etiquette. |
| D11 | CIAL opens after an open CPTA on the same `.mae` | `open_commercial(gcm, accounting_path=mae)` follows the reference sequence | Matches Sage's documented contract; the alternative remains reachable via `raw`. |
| D12 | Traits for generic CRUD | Capability mix-ins only where the interface defines the member | Avoid inventing operations. |
| D13 | French API names in Rust (`factory_ecriture_od`) | English Pythonic names for SDK concepts; **Sage member and field names kept verbatim** (`CT_Num` → `ct_num`) | Sage developers search by Sage names. |

## 7. COM interoperability risks and Windows requirements

* **Bitness:** 32-bit Python required for the in-process `Objets100c.dll`.
  64-bit Python fails with `REGDB_E_CLASSNOTREG` even though Sage is installed.
* **Apartment:** STA only. pywin32 initialises the main thread as STA by
  default; worker threads must enter their own apartment (handled by
  `open_*`). A thread already in the MTA is rejected with an explanation.
* **Thread affinity:** objects cannot be shared across threads; one connection
  per thread. No async wrappers. A worker-thread executor with marshalling is
  deferred until a real use case justifies it.
* **Locking and licences:** Sage may lock companies and enforce user
  licences; concurrent connections need verification (the Rust tests force
  `--test-threads=1`).
* **Dates:** COM `DATE` has no time zone; pywin32 may attach UTC. Sage's "no
  date" representation must be confirmed (assumed `1899-12-30`).
* **Enums:** Sage enums (`DocumentType`, `TiersType`…) are passed as `VT_I4`;
  confirming that this works once argument order is correct is a Phase 3
  contract test.
* **Errors:** Sage reports business errors via `EXCEPINFO` (`DISP_E_EXCEPTION`);
  authentication failures' exact codes are not documented and must be
  recorded from real runs before `SageAuthenticationError` is raised.

## 8. Naming

* PyPI: `sage100-objets-metier`, `sage100`, `pysage100`, `sage100c` were **unclaimed**
  on 2026-10-29 (HTTP 404 from the PyPI JSON API). PyPI may still reject names
  too similar to existing projects; confirm at first upload (TestPyPI first).
* GitHub `n1erp/sage100-objets-metier`: could not be checked from the audit
  environment; the maintainer should confirm.
* **Ambiguity:** "Sage 100" also names Sage's US ERP (formerly MAS 90), whose
  developer community uses a different COM API, the *Business Object
  Interface* (ProvideX). Package description, README and keywords therefore
  say **"Sage 100 (France) Objets Métiers"**. A more specific distribution
  name (e.g. `sage100-objets-metier`) would avoid confusion; the decision is
  left to the maintainer and is a one-line change in `pyproject.toml`.

## 9. Missing inputs

* No Sage 100 installation, test company or Windows machine was available to
  the audit: no runtime claim could be verified.
* The Rust repository's `scripts/`, `.github/`, `AGENTS.md`, `TODO.md` were
  excluded from the published crate and are not part of this audit.
* Needed to progress: a Windows machine with Sage 100 Objets Métiers (version
  and edition known), 32-bit Python 3.11+, and a **test** company (the Bijou
  sample is ideal) in both file and, if possible, SQL editions.
