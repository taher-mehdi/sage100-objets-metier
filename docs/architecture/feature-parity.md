# Feature parity: objets_metier_rs 1.0.3 → sage100

Traceable inventory of the Rust library's public functionality and its status
in the Python SDK. Background and rationale are in
[source-audit.md](source-audit.md).

**Status legend**

| Symbol | Meaning |
|---|---|
| ✅ | Implemented in Python and covered by unit tests (fake COM backend) |
| 🧪 | Implemented; awaiting verification on a real Sage installation |
| 📋 | Planned (phase given) |
| 🔁 | Replaced by a different Python design (see note) |
| ⛔ | Intentionally not migrated (see note) |

"Verified" in this project means: observed working against a real Sage
installation and recorded in the [compatibility matrix](../compatibility.md).
**As of this version nothing is verified**; every Sage-facing feature is at
best 🧪. Phase 3a (read-only business objects) is implemented; see section 5
for the exact members.

## 1. Core capabilities

| Rust feature | Rust location | Evidence in Rust project | Python | Status | Notes |
|---|---|---|---|---|---|
| COM initialisation (STA) per instance | `com/instance.rs` | used by all examples | `sage100.com.ComApartment`, owned by each opened application | ✅ 🧪 | Same-thread enter/exit enforced; MTA threads rejected with a hint. |
| Thread-affinity marker (`!Send`) | `com/instance.rs` | compile-time | `ComScope.check()` before every call | ✅ | Runtime check with clear `SageThreadingError`. |
| `CoCreateInstance` by CLSID | `com/instance.rs` | examples | `sage100.com.create_object` (CLSID or ProgID) | ✅ 🧪 | |
| `IDispatch` method/property calls | `com/dispatch.rs` | examples | `ComDispatch.get/call/set` | ✅ 🧪 | Fixes argument order (pywin32 reverses correctly); adds `PROPERTYPUTREF` for objects. |
| DISPID lookup | `com/dispatch.rs` (every call) | — | cached per interface IID | ✅ | |
| VARIANT conversions | `com/variant.rs` | partial | `sage100.com.conversion` | ✅ 🧪 | Adds `VT_DATE`, `VT_CY`/`Decimal`, range checks, `NOTHING`; no silent `VT_EMPTY`. |
| Collections (`Count`/`Item`, 1-based) | `com/collection.rs` | used by wrappers | `sage100.objects.SageCollection` (0-based `Sequence` over 1-based COM, slices, negative indices) | ✅ 🧪 | |
| Member introspection (`list_members`, name heuristics) | `com/instance.rs` | `recursive_analyzer` example | ⛔ | ⛔ | Heuristic guesses are misleading; a type-info based inspector may come later as a dev tool. |
| CLSID/ProgID discovery (HKCR/HKCU/HKLM × views, CurVer, `.1`) | `com/clsid_resolver.rs` | unit tests on pure logic | `sage100.discover()` | ✅ | Same rules; adds DLL architecture, threading model, per-process cache, exhaustive mode opt-in. |
| `new_version("100c")`, `from_prog_id()` | app wrappers | — | `open_*(clsid="Objets100c.Cpta.Stream.1")` | ✅ 🧪 | |
| Diagnostics CLI | — | — | `python -m sage100 doctor [--json]` | ✅ | New. |
| `SageError` enum | `errors/sage_error.rs` | — | `sage100.exceptions` hierarchy | ✅ | HRESULT-based mapping, Sage `scode`, argument position, hints. |
| TTL `FactoryCache`, `CachedFactory` | `cache/` | benches only | ⛔ | ⛔ | Not wired to anything in Rust. Only DISPIDs and discovery are memoised. See performance guide. |
| Traits (`FactoryRead`, `FactoryReadBy*`, …) | `wrappers/cpta/traits` | `advanced_traits` example | 🔁 `Factory` base (`list`, `list_forward`) + explicit per-interface lookups only where Sage defines them | ✅ 🧪 | No generic `query_predicate`/`read_by`. |
| Sage enumerations (Rust: raw `i32`/`i16`) | per wrapper | `KNOWN_ISSUES.md` type mismatches | `TypeLibEnum`: constant names, values read from the installed type library | ✅ 🧪 | Sage warns numeric values may change between versions. |
| Benchmarks (criterion) | `benches/` | no results | 📋 Phase 4 (`pytest-benchmark`, COM vs Python overhead split) | 📋 4 | |

## 2. Connection and authentication

| Rust API | COM members | In v12 reference | Python | Status |
|---|---|---|---|---|
| `CptaApplication::new*`, `set_name`, `open`, `close`, `is_open`, `get_name` | `Name`, `Open`, `Close`, `IsOpen` | yes | `open_accounting(path)`, `.close()`, `.is_open`, `.name`, context manager | ✅ 🧪 |
| — | `CompanyServer`, `CompanyDatabaseName` | yes | `open_accounting(server=, database=)` | ✅ 🧪 (new) |
| `CptaApplication::create` | `Create` | yes | 📋 Phase 3 (`create_accounting_company`) | 📋 3 |
| `database_info` | `DatabaseInfo` (returns `IDatabaseInfo`, Rust reads it as a string) | yes | 📋 Phase 3 typed wrapper | 📋 3 |
| `ILoggable::set_user_name/set_user_pwd` | `UserName`, `UserPwd` | yes | `Credentials` (password hidden) | ✅ 🧪 |
| `ILoggable::is_logged/is_administrator/get_user_name` | `IsLogged`, `IsAdministrator`, `UserName` | yes | `app.loggable.*` | ✅ 🧪 |
| `ILoggable::service_id/service_name/application_token` | `ServiceId`, `ServiceName`, `ApplicationToken` | **no** | ⛔ until verified on a version that has them | ⛔ |
| `CialApplication::set_cpta_application` + `open` | `CptaApplication`, `Name`, `Open` | yes | `open_commercial(gcm, accounting_path=mae)` (reference sequence) | ✅ 🧪 |
| `CialApplication::open_with_param` | `Open(x)` | **no** (Open takes no argument) | ⛔ | ⛔ |
| `CialApplication::synchro`, `read_from()` | `Synchro`, `ReadFrom` | no / wrong arity | ⛔ | ⛔ |
| `CptaApplication::create_process_encoder` → `PMEncoder` | `CreateProcess_Encoder` | yes | 📋 Phase 3b (accounting entries) | 📋 3b |
| `PMEncoder` fields, `Process`, `CanProcess`, `Errors` | `IPMEncoder` | mostly yes | 📋 3b; dates as `datetime`, not strings | 📋 3b |
| `PMEncoder::add_tiers_part`, `equilibrer`, `list_ecritures_out` | `AddTiersPart`, `Equilibrer`, `ListEcrituresOut` | yes, but **with required arguments** Rust does not pass; `ListEcritureOut`/`ListEcrituresOut` both spelled in the reference | 📋 3b with the documented signatures | 📋 3b |

## 3. Factories

Python phases: **3a** read-only lookups (**implemented**, marked ✅ 🧪) (open, exist/read by key, list,
fields), **3b** writes and documents with verified sequences, **3c** remaining
commercial documents. "Later" factories are migrated on request once someone
can verify them. Factories the Rust library never made reachable are
re-scoped from the Sage reference rather than ported.

### CPTA factories (37)

| Rust wrapper | File | How it is obtained | Runtime evidence in Rust project | Python phase |
|---|---|---|---|---|
| `FactoryAdresse` | `factory_adresse_wrapper.rs` | `factory_adresse()` → `FactoryAdresse` | none | later (on request + verification) |
| `FactoryAnalyse` | `factory_analyse_wrapper.rs` | `factory_analyse()` → `FactoryAnalyse` | none | later (on request + verification) |
| `FactoryAnalytique` | `factory_analytique_wrapper.rs` | `factory_analytique()` → `FactoryAnalytique` | none | later (on request + verification) |
| `FactoryBanque` | `factory_banque_wrapper.rs` | `factory_banque()` → `FactoryBanque` | none | later (on request + verification) |
| `FactoryClient` | `factory_client_wrapper.rs` | `factory_client()` → `FactoryClient` | runtime notes (Bijou) | ✅ 🧪 3a (read) |
| `FactoryCodeRisque` | `factory_code_risque_wrapper.rs` | **unreachable** | none | re-scope (no accessor in Rust) |
| `FactoryCollaborateur` | `factory_collaborateur_wrapper.rs` | `factory_collaborateur()` → `FactoryCollaborateur` | none | later (on request + verification) |
| `FactoryCompteAna` | `factory_compte_ana_wrapper.rs` | **unreachable** | none | re-scope (no accessor in Rust) |
| `FactoryCompteR` | `factory_compte_reporting_wrapper.rs` | `factory_compte_r()` → `FactoryCompteR` | none | later (on request + verification) |
| `FactoryCompte` | `factory_compte_wrapper.rs` | `factory_compte_g()` → `FactoryCompteG` | none | ✅ 🧪 3a (read) |
| `FactoryContact` | `factory_contact_wrapper.rs` | `factory_contact()` → `FactoryContact` | none | later (on request + verification) |
| `FactoryDevise` | `factory_devise_wrapper.rs` | `factory_devise()` → `FactoryDevise` | none | ✅ 🧪 3a (read) |
| `FactoryDossierContact` | `factory_dossier_contact_wrapper.rs` | **unreachable** | none | re-scope (no accessor in Rust) |
| `FactoryDossier` | `factory_dossier_wrapper.rs` | **unreachable** | none | re-scope (no accessor in Rust) |
| `FactoryEcritureAna` | `factory_ecriture_ana_wrapper.rs` | **unreachable** | none | re-scope (no accessor in Rust) |
| `FactoryEcritureIn` | `factory_ecriture_in_wrapper.rs` | via `PMEncoder.FactoryEcritureIn` | none | later (on request + verification) |
| `FactoryEcritureOD` | `factory_ecriture_od_wrapper.rs` | `factory_ecriture_od()` → `FactoryEcritureOD` | none | later (on request + verification) |
| `FactoryEcriture` | `factory_ecriture_wrapper.rs` | `factory_ecriture()` → `FactoryEcriture` | none | 3b |
| `FactoryFournisseur` | `factory_fournisseur_wrapper.rs` | `factory_fournisseur()` → `FactoryFournisseur` | none | ✅ 🧪 3a (read) |
| `FactoryJournalA` | `factory_journal_analytique_wrapper.rs` | `factory_journal_a()` → `FactoryJournalA` | none | later (on request + verification) |
| `FactoryJournal` | `factory_journal_wrapper.rs` | `factory_journal()` → `FactoryJournal` | none | ✅ 🧪 3a (read) |
| `FactoryModeleEcriture` | `factory_modele_ecriture_wrapper.rs` | **unreachable** | none | re-scope (no accessor in Rust) |
| `FactoryModeleGrille` | `factory_modele_grille_wrapper.rs` | **unreachable** | none | re-scope (no accessor in Rust) |
| `FactoryModeleReglement` | `factory_modele_reglement_wrapper.rs` | `factory_modele_reglement()` → `FactoryModeleReglement` | none | later (on request + verification) |
| `FactoryNatureCompte` | `factory_nature_compte_wrapper.rs` | `factory_nature_compte()` → `FactoryNatureCompte` | none | later (on request + verification) |
| `FactoryPays` | `factory_pays_wrapper.rs` | `factory_pays()` → `FactoryPays` | none | later (on request + verification) |
| `FactoryRappel` | `factory_rappel_wrapper.rs` | **unreachable** | none | re-scope (no accessor in Rust) |
| `FactoryReglement` | `factory_reglement_wrapper.rs` | `factory_reglement()` → `FactoryReglement` | none | 3b |
| `FactoryServiceContact` | `factory_service_contact_wrapper.rs` | **unreachable** | none | re-scope (no accessor in Rust) |
| `FactoryStructBanque` | `factory_struct_banque_wrapper.rs` | **unreachable** | none | re-scope (no accessor in Rust) |
| `FactoryTaxe` | `factory_taxe_wrapper.rs` | `factory_taxe()` → `FactoryTaxe` | none | ✅ 🧪 3a (read) |
| `FactoryTiersAutre` | `factory_tiers_autre_wrapper.rs` | **unreachable** | none | re-scope (no accessor in Rust) |
| `FactoryTiersSalarie` | `factory_tiers_salarie_wrapper.rs` | **unreachable** | none | re-scope (no accessor in Rust) |
| `FactoryTiersStat` | `factory_tiers_stat_wrapper.rs` | **unreachable** | none | re-scope (no accessor in Rust) |
| `FactoryTiersType` | `factory_tiers_type_wrapper.rs` | **unreachable** | none | re-scope (no accessor in Rust) |
| `FactoryTiers` | `factory_tiers_wrapper.rs` | `factory_tiers()` → `FactoryTiers` | none | ✅ 🧪 3a (read) |
| `FactoryTypeContacts` | `factory_type_contacts_wrapper.rs` | **unreachable** | none | re-scope (no accessor in Rust) |

### CIAL factories (38)

| Rust wrapper | File | How it is obtained | Runtime evidence in Rust project | Python phase |
|---|---|---|---|---|
| `FactoryAgenda` | `factory_agenda_wrapper.rs` | `factory_agenda()` → `FactoryAgenda` | none | later (on request + verification) |
| `FactoryArrondi` | `factory_arrondi_wrapper.rs` | `factory_arrondi()` → `FactoryArrondi` | none | later (on request + verification) |
| `FactoryArticleStat` | `factory_article_stat_wrapper.rs` | `factory_article_stat()` → `FactoryArticleStat` | none | later (on request + verification) |
| `FactoryArticle` | `factory_article_wrapper.rs` | `factory_article()` → `FactoryArticle` | runtime notes (Bijou) | ✅ 🧪 3a (read) |
| `FactoryBaremeCommission` | `factory_bareme_commission_wrapper.rs` | `factory_bareme_commission()` → `FactoryBaremeCommission` | none | later (on request + verification) |
| `FactoryBaremeRabais` | `factory_bareme_rabais_wrapper.rs` | `factory_bareme_rabais()` → `FactoryBaremeRabais` | none | later (on request + verification) |
| `FactoryBaremeSolde` | `factory_bareme_solde_wrapper.rs` | `factory_bareme_solde()` → `FactoryBaremeSolde` | none | later (on request + verification) |
| `FactoryCategorieComptaAchat` | `factory_categorie_compta_achat_wrapper.rs` | `factory_categorie_compta_achat()` → `FactoryCategorieComptaAchat` | none | later (on request + verification) |
| `FactoryCategorieComptaStock` | `factory_categorie_compta_stock_wrapper.rs` | `factory_categorie_compta_stock()` → `FactoryCategorieComptaStock` | none | later (on request + verification) |
| `FactoryCategorieComptaVente` | `factory_categorie_compta_vente_wrapper.rs` | `factory_categorie_compta_vente()` → `FactoryCategorieComptaVente` | none | later (on request + verification) |
| `FactoryCategorieTarif` | `factory_categorie_tarif_wrapper.rs` | `factory_categorie_tarif()` → `FactoryCategorieTarif` | none | later (on request + verification) |
| `FactoryConditionLivraison` | `factory_condition_livraison_wrapper.rs` | `factory_condition_livraison()` → `FactoryConditionLivraison` | none | later (on request + verification) |
| `FactoryConditionnement` | `factory_conditionnement_wrapper.rs` | `factory_conditionnement()` → `FactoryConditionnement` | none | later (on request + verification) |
| `FactoryDepot` | `factory_depot_wrapper.rs` | `factory_depot()` → `FactoryDepot` | none | ✅ 🧪 3a (read) |
| `FactoryDocumentAchat` | `factory_document_achat_wrapper.rs` | `factory_document_achat()` → `FactoryDocumentAchat` | none | 3b |
| `FactoryDocumentInterne` | `factory_document_interne_wrapper.rs` | `factory_document_interne()` → `FactoryDocumentInterne` | none | 3c |
| `FactoryDocumentStock` | `factory_document_stock_wrapper.rs` | `factory_document_stock()` → `FactoryDocumentStock` | none | 3c |
| `FactoryDocumentVente` | `factory_document_vente_wrapper.rs` | `factory_document_vente()` → `FactoryDocumentVente` | runtime notes (Bijou) | 3b |
| `FactoryDocument` | `factory_document_wrapper.rs` | `factory_document()` → `FactoryDocument` | none | 3c |
| `FactoryDossierParam` | `factory_dossier_param_wrapper.rs` | `factory_dossier_param()` → `FactoryDossierParam` | none | later (on request + verification) |
| `FactoryDossier` | `factory_dossier_wrapper.rs` | `factory_dossier()` → `FactoryDossier` | none | later (on request + verification) |
| `FactoryExpedition` | `factory_expedition_wrapper.rs` | `factory_expedition()` → `FactoryExpedition` | none | later (on request + verification) |
| `FactoryFamille` | `factory_famille_wrapper.rs` | `factory_famille()` → `FactoryFamille` | none | ✅ 🧪 3a (read) |
| `FactoryGamme` | `factory_gamme_wrapper.rs` | `factory_gamme()` → `FactoryGamme` | none | later (on request + verification) |
| `FactoryGlossaire` | `factory_glossaire_wrapper.rs` | `factory_glossaire()` → `FactoryGlossaire` | none | later (on request + verification) |
| `FactoryModele` | `factory_modele_wrapper.rs` | `factory_modele()` → `FactoryModele` | none | later (on request + verification) |
| `FactoryMotifDevis` | `factory_motif_devis_wrapper.rs` | `factory_motif_devis()` → `FactoryMotifDevis` | none | later (on request + verification) |
| `FactoryParamDocAchat` | `factory_param_doc_achat_wrapper.rs` | `factory_param_doc_achat()` → `FactoryParamDocAchat` | none | later (on request + verification) |
| `FactoryParamDocInterne` | `factory_param_doc_interne_wrapper.rs` | `factory_param_doc_interne()` → `FactoryParamDocInterne` | none | later (on request + verification) |
| `FactoryParamDocStock` | `factory_param_doc_stock_wrapper.rs` | `factory_param_doc_stock()` → `FactoryParamDocStock` | none | later (on request + verification) |
| `FactoryParamDocVente` | `factory_param_doc_vente_wrapper.rs` | `factory_param_doc_vente()` → `FactoryParamDocVente` | none | later (on request + verification) |
| `FactoryPeriodicite` | `factory_periodicite_wrapper.rs` | `factory_periodicite()` → `FactoryPeriodicite` | none | later (on request + verification) |
| `FactoryProduit` | `factory_produit_wrapper.rs` | `factory_produit()` → `FactoryProduit` | none | later (on request + verification) |
| `FactorySoucheAchat` | `factory_souche_achat_wrapper.rs` | `factory_souche_achat()` → `FactorySoucheAchat` | none | later (on request + verification) |
| `FactorySoucheInterne` | `factory_souche_interne_wrapper.rs` | `factory_souche_interne()` → `FactorySoucheInterne` | none | later (on request + verification) |
| `FactorySoucheStock` | `factory_souche_stock_wrapper.rs` | `factory_souche_stock()` → `FactorySoucheStock` | none | later (on request + verification) |
| `FactorySoucheVente` | `factory_souche_vente_wrapper.rs` | `factory_souche_vente()` → `FactorySoucheVente` | none | later (on request + verification) |
| `FactoryUnite` | `factory_unite_wrapper.rs` | `factory_unite()` → `FactoryUnite` | none | later (on request + verification) |

## 4. Member-level verification of the Rust wrappers

Generated with `python scripts/parity_inventory.py <rust src> <Sage reference>`.
Counts are per file. Categories:

* **In reference** — name exists in the v12 reference with a compatible
  argument count (still needs runtime confirmation);
* **Field** — database field exposed as a property (`CT_Num`, `cbMarq`…);
  the reference does not list fields exhaustively, so these need runtime checks;
* **Wrong arity** — the reference declares a different number of arguments;
* **Not in reference** — likely invented, renamed or version-specific;
* **Invented `SetXxx`** — pseudo-setters such as `SetCT_Intitule`; COM fields
  are assigned with `PROPERTYPUT`, so these calls cannot succeed.

The reference index is extracted from a Markdown conversion of the manual by
parsing every table cell. Members described only in prose (for example
`ListEcrituresOut`) can still be reported as "not in reference". Treat this
table as a to-do list for verification, not as a verdict.

| Rust file | Members | In reference | Field, needs runtime check | Wrong arity | Not in reference | Invented `SetXxx` |
|---|---:|---:|---:|---:|---:|---:|
| `com/collection.rs` | 2 | 2 | 0 | 0 | 0 | 0 |
| `wrappers/cial/cial_application_wrapper.rs` | 48 | 46 | 0 | 2 | 1 | 0 |
| `wrappers/cial/factories/factory_agenda_wrapper.rs` | 8 | 5 | 2 | 0 | 1 | 0 |
| `wrappers/cial/factories/factory_arrondi_wrapper.rs` | 8 | 4 | 2 | 1 | 1 | 0 |
| `wrappers/cial/factories/factory_article_stat_wrapper.rs` | 10 | 7 | 2 | 0 | 1 | 0 |
| `wrappers/cial/factories/factory_article_wrapper.rs` | 26 | 17 | 3 | 5 | 1 | 0 |
| `wrappers/cial/factories/factory_bareme_commission_wrapper.rs` | 11 | 7 | 2 | 1 | 1 | 0 |
| `wrappers/cial/factories/factory_bareme_rabais_wrapper.rs` | 11 | 7 | 2 | 1 | 1 | 0 |
| `wrappers/cial/factories/factory_bareme_solde_wrapper.rs` | 11 | 7 | 2 | 1 | 1 | 0 |
| `wrappers/cial/factories/factory_categorie_compta_achat_wrapper.rs` | 10 | 7 | 2 | 0 | 1 | 0 |
| `wrappers/cial/factories/factory_categorie_compta_stock_wrapper.rs` | 10 | 7 | 2 | 0 | 1 | 0 |
| `wrappers/cial/factories/factory_categorie_compta_vente_wrapper.rs` | 10 | 7 | 2 | 0 | 1 | 0 |
| `wrappers/cial/factories/factory_categorie_tarif_wrapper.rs` | 10 | 7 | 2 | 0 | 1 | 0 |
| `wrappers/cial/factories/factory_condition_livraison_wrapper.rs` | 10 | 7 | 2 | 0 | 1 | 0 |
| `wrappers/cial/factories/factory_conditionnement_wrapper.rs` | 10 | 7 | 2 | 0 | 1 | 0 |
| `wrappers/cial/factories/factory_depot_wrapper.rs` | 11 | 6 | 2 | 2 | 1 | 0 |
| `wrappers/cial/factories/factory_document_achat_wrapper.rs` | 6 | 6 | 0 | 0 | 0 | 0 |
| `wrappers/cial/factories/factory_document_interne_wrapper.rs` | 6 | 6 | 0 | 0 | 0 | 0 |
| `wrappers/cial/factories/factory_document_stock_wrapper.rs` | 6 | 6 | 0 | 0 | 0 | 0 |
| `wrappers/cial/factories/factory_document_vente_wrapper.rs` | 15 | 10 | 2 | 2 | 1 | 0 |
| `wrappers/cial/factories/factory_document_wrapper.rs` | 10 | 5 | 2 | 1 | 2 | 0 |
| `wrappers/cial/factories/factory_dossier_param_wrapper.rs` | 8 | 5 | 2 | 0 | 1 | 0 |
| `wrappers/cial/factories/factory_dossier_wrapper.rs` | 8 | 5 | 2 | 0 | 1 | 0 |
| `wrappers/cial/factories/factory_expedition_wrapper.rs` | 10 | 7 | 2 | 0 | 1 | 0 |
| `wrappers/cial/factories/factory_famille_wrapper.rs` | 10 | 5 | 2 | 2 | 1 | 0 |
| `wrappers/cial/factories/factory_gamme_wrapper.rs` | 10 | 7 | 2 | 0 | 1 | 0 |
| `wrappers/cial/factories/factory_glossaire_wrapper.rs` | 10 | 7 | 2 | 0 | 1 | 0 |
| `wrappers/cial/factories/factory_modele_wrapper.rs` | 10 | 7 | 2 | 0 | 1 | 0 |
| `wrappers/cial/factories/factory_motif_devis_wrapper.rs` | 8 | 5 | 2 | 0 | 1 | 0 |
| `wrappers/cial/factories/factory_param_doc_achat_wrapper.rs` | 11 | 7 | 2 | 1 | 1 | 0 |
| `wrappers/cial/factories/factory_param_doc_interne_wrapper.rs` | 11 | 7 | 2 | 1 | 1 | 0 |
| `wrappers/cial/factories/factory_param_doc_stock_wrapper.rs` | 11 | 7 | 2 | 1 | 1 | 0 |
| `wrappers/cial/factories/factory_param_doc_vente_wrapper.rs` | 11 | 7 | 2 | 1 | 1 | 0 |
| `wrappers/cial/factories/factory_periodicite_wrapper.rs` | 10 | 7 | 2 | 0 | 1 | 0 |
| `wrappers/cial/factories/factory_produit_wrapper.rs` | 10 | 7 | 2 | 0 | 1 | 0 |
| `wrappers/cial/factories/factory_souche_achat_wrapper.rs` | 11 | 7 | 2 | 1 | 1 | 0 |
| `wrappers/cial/factories/factory_souche_interne_wrapper.rs` | 11 | 7 | 2 | 1 | 1 | 0 |
| `wrappers/cial/factories/factory_souche_stock_wrapper.rs` | 11 | 7 | 2 | 1 | 1 | 0 |
| `wrappers/cial/factories/factory_souche_vente_wrapper.rs` | 11 | 7 | 2 | 1 | 1 | 0 |
| `wrappers/cial/factories/factory_unite_wrapper.rs` | 10 | 7 | 2 | 0 | 1 | 0 |
| `wrappers/cial/objects/agenda_wrapper.rs` | 7 | 6 | 1 | 0 | 0 | 0 |
| `wrappers/cial/objects/arrondi_wrapper.rs` | 5 | 3 | 1 | 0 | 1 | 0 |
| `wrappers/cial/objects/article_stat_wrapper.rs` | 5 | 3 | 1 | 0 | 1 | 0 |
| `wrappers/cial/objects/article_wrapper.rs` | 34 | 12 | 22 | 0 | 0 | 0 |
| `wrappers/cial/objects/bareme_commission_wrapper.rs` | 12 | 6 | 1 | 0 | 5 | 0 |
| `wrappers/cial/objects/bareme_rabais_wrapper.rs` | 12 | 6 | 1 | 0 | 5 | 0 |
| `wrappers/cial/objects/bareme_solde_wrapper.rs` | 12 | 6 | 1 | 0 | 5 | 0 |
| `wrappers/cial/objects/categorie_compta_achat_wrapper.rs` | 5 | 3 | 1 | 0 | 1 | 0 |
| `wrappers/cial/objects/categorie_compta_stock_wrapper.rs` | 5 | 3 | 1 | 0 | 1 | 0 |
| `wrappers/cial/objects/categorie_compta_vente_wrapper.rs` | 5 | 3 | 1 | 0 | 1 | 0 |
| `wrappers/cial/objects/categorie_tarif_wrapper.rs` | 5 | 3 | 1 | 0 | 1 | 0 |
| `wrappers/cial/objects/condition_livraison_wrapper.rs` | 5 | 3 | 1 | 0 | 1 | 0 |
| `wrappers/cial/objects/conditionnement_wrapper.rs` | 9 | 6 | 1 | 0 | 2 | 0 |
| `wrappers/cial/objects/depot_wrapper.rs` | 17 | 5 | 12 | 0 | 0 | 0 |
| `wrappers/cial/objects/depot_wrapper_old.rs` | 13 | 5 | 8 | 0 | 0 | 0 |
| `wrappers/cial/objects/document_achat_wrapper.rs` | 50 | 16 | 28 | 0 | 6 | 0 |
| `wrappers/cial/objects/document_achat_wrapper_old.rs` | 5 | 4 | 1 | 0 | 0 | 0 |
| `wrappers/cial/objects/document_interne_wrapper.rs` | 5 | 4 | 1 | 0 | 0 | 0 |
| `wrappers/cial/objects/document_stock_wrapper.rs` | 37 | 11 | 23 | 0 | 3 | 0 |
| `wrappers/cial/objects/document_stock_wrapper_old.rs` | 5 | 4 | 1 | 0 | 0 | 0 |
| `wrappers/cial/objects/document_vente_wrapper.rs` | 59 | 19 | 29 | 0 | 11 | 0 |
| `wrappers/cial/objects/document_vente_wrapper_old.rs` | 8 | 7 | 1 | 0 | 0 | 0 |
| `wrappers/cial/objects/document_wrapper.rs` | 5 | 4 | 1 | 0 | 0 | 0 |
| `wrappers/cial/objects/dossier_param_wrapper.rs` | 5 | 4 | 1 | 0 | 0 | 0 |
| `wrappers/cial/objects/dossier_wrapper.rs` | 6 | 4 | 1 | 0 | 1 | 0 |
| `wrappers/cial/objects/expedition_wrapper.rs` | 5 | 3 | 1 | 0 | 1 | 0 |
| `wrappers/cial/objects/famille_wrapper.rs` | 13 | 5 | 8 | 0 | 0 | 0 |
| `wrappers/cial/objects/gamme_wrapper.rs` | 12 | 5 | 1 | 0 | 6 | 0 |
| `wrappers/cial/objects/glossaire_wrapper.rs` | 9 | 5 | 1 | 0 | 3 | 0 |
| `wrappers/cial/objects/modele_wrapper.rs` | 5 | 3 | 1 | 0 | 1 | 0 |
| `wrappers/cial/objects/motif_devis_wrapper.rs` | 5 | 4 | 1 | 0 | 0 | 0 |
| `wrappers/cial/objects/param_doc_achat_wrapper.rs` | 5 | 3 | 1 | 0 | 1 | 0 |
| `wrappers/cial/objects/param_doc_interne_wrapper.rs` | 5 | 3 | 1 | 0 | 1 | 0 |
| `wrappers/cial/objects/param_doc_stock_wrapper.rs` | 5 | 3 | 1 | 0 | 1 | 0 |
| `wrappers/cial/objects/param_doc_vente_wrapper.rs` | 5 | 3 | 1 | 0 | 1 | 0 |
| `wrappers/cial/objects/periodicite_wrapper.rs` | 5 | 3 | 1 | 0 | 1 | 0 |
| `wrappers/cial/objects/produit_wrapper.rs` | 10 | 4 | 1 | 0 | 5 | 0 |
| `wrappers/cial/objects/souche_achat_wrapper.rs` | 10 | 4 | 1 | 0 | 5 | 0 |
| `wrappers/cial/objects/souche_interne_wrapper.rs` | 10 | 4 | 1 | 0 | 5 | 0 |
| `wrappers/cial/objects/souche_stock_wrapper.rs` | 10 | 4 | 1 | 0 | 5 | 0 |
| `wrappers/cial/objects/souche_vente_wrapper.rs` | 10 | 4 | 1 | 0 | 5 | 0 |
| `wrappers/cial/objects/unite_wrapper.rs` | 10 | 4 | 1 | 0 | 5 | 0 |
| `wrappers/cpta/cpta_application_wrapper.rs` | 29 | 27 | 0 | 0 | 2 | 0 |
| `wrappers/cpta/factories/factory_adresse_wrapper.rs` | 21 | 8 | 3 | 2 | 8 | 0 |
| `wrappers/cpta/factories/factory_analyse_wrapper.rs` | 11 | 7 | 2 | 1 | 1 | 0 |
| `wrappers/cpta/factories/factory_analytique_wrapper.rs` | 8 | 6 | 0 | 0 | 2 | 0 |
| `wrappers/cpta/factories/factory_banque_wrapper.rs` | 16 | 9 | 2 | 1 | 4 | 0 |
| `wrappers/cpta/factories/factory_client_wrapper.rs` | 6 | 6 | 0 | 0 | 0 | 0 |
| `wrappers/cpta/factories/factory_code_risque_wrapper.rs` | 10 | 7 | 2 | 0 | 1 | 0 |
| `wrappers/cpta/factories/factory_collaborateur_wrapper.rs` | 13 | 10 | 0 | 0 | 3 | 0 |
| `wrappers/cpta/factories/factory_compte_ana_wrapper.rs` | 12 | 7 | 2 | 1 | 2 | 0 |
| `wrappers/cpta/factories/factory_compte_reporting_wrapper.rs` | 12 | 10 | 0 | 1 | 1 | 0 |
| `wrappers/cpta/factories/factory_compte_wrapper.rs` | 3 | 3 | 0 | 0 | 0 | 0 |
| `wrappers/cpta/factories/factory_contact_wrapper.rs` | 15 | 5 | 0 | 2 | 8 | 0 |
| `wrappers/cpta/factories/factory_devise_wrapper.rs` | 7 | 7 | 0 | 0 | 0 | 0 |
| `wrappers/cpta/factories/factory_dossier_contact_wrapper.rs` | 10 | 7 | 2 | 0 | 1 | 0 |
| `wrappers/cpta/factories/factory_dossier_wrapper.rs` | 8 | 4 | 2 | 1 | 1 | 0 |
| `wrappers/cpta/factories/factory_ecriture_ana_wrapper.rs` | 10 | 6 | 2 | 0 | 2 | 0 |
| `wrappers/cpta/factories/factory_ecriture_in_wrapper.rs` | 2 | 2 | 0 | 0 | 0 | 0 |
| `wrappers/cpta/factories/factory_ecriture_od_wrapper.rs` | 12 | 6 | 2 | 0 | 4 | 0 |
| `wrappers/cpta/factories/factory_ecriture_wrapper.rs` | 11 | 7 | 1 | 2 | 1 | 0 |
| `wrappers/cpta/factories/factory_fournisseur_wrapper.rs` | 6 | 6 | 0 | 0 | 0 | 0 |
| `wrappers/cpta/factories/factory_journal_analytique_wrapper.rs` | 10 | 6 | 2 | 1 | 1 | 0 |
| `wrappers/cpta/factories/factory_journal_wrapper.rs` | 6 | 5 | 0 | 0 | 1 | 0 |
| `wrappers/cpta/factories/factory_modele_ecriture_wrapper.rs` | 10 | 7 | 2 | 0 | 1 | 0 |
| `wrappers/cpta/factories/factory_modele_grille_wrapper.rs` | 10 | 7 | 2 | 0 | 1 | 0 |
| `wrappers/cpta/factories/factory_modele_reglement_wrapper.rs` | 9 | 8 | 0 | 0 | 1 | 0 |
| `wrappers/cpta/factories/factory_nature_compte_wrapper.rs` | 10 | 6 | 2 | 1 | 1 | 0 |
| `wrappers/cpta/factories/factory_pays_wrapper.rs` | 10 | 8 | 0 | 0 | 2 | 0 |
| `wrappers/cpta/factories/factory_rappel_wrapper.rs` | 10 | 7 | 2 | 0 | 1 | 0 |
| `wrappers/cpta/factories/factory_reglement_wrapper.rs` | 10 | 7 | 2 | 0 | 1 | 0 |
| `wrappers/cpta/factories/factory_service_contact_wrapper.rs` | 10 | 7 | 2 | 0 | 1 | 0 |
| `wrappers/cpta/factories/factory_struct_banque_wrapper.rs` | 9 | 6 | 2 | 0 | 1 | 0 |
| `wrappers/cpta/factories/factory_taxe_wrapper.rs` | 11 | 7 | 2 | 0 | 2 | 0 |
| `wrappers/cpta/factories/factory_tiers_autre_wrapper.rs` | 10 | 6 | 2 | 1 | 1 | 0 |
| `wrappers/cpta/factories/factory_tiers_salarie_wrapper.rs` | 10 | 6 | 2 | 1 | 1 | 0 |
| `wrappers/cpta/factories/factory_tiers_stat_wrapper.rs` | 10 | 7 | 2 | 0 | 1 | 0 |
| `wrappers/cpta/factories/factory_tiers_type_wrapper.rs` | 9 | 6 | 2 | 0 | 1 | 0 |
| `wrappers/cpta/factories/factory_tiers_wrapper.rs` | 13 | 11 | 0 | 2 | 0 | 0 |
| `wrappers/cpta/factories/factory_type_contacts_wrapper.rs` | 10 | 7 | 2 | 0 | 1 | 0 |
| `wrappers/cpta/loggable_wrapper.rs` | 7 | 4 | 0 | 0 | 3 | 0 |
| `wrappers/cpta/objects/adresse_wrapper.rs` | 20 | 4 | 16 | 0 | 0 | 0 |
| `wrappers/cpta/objects/analyse_wrapper.rs` | 18 | 2 | 8 | 0 | 0 | 8 |
| `wrappers/cpta/objects/analytique_wrapper.rs` | 12 | 4 | 8 | 0 | 0 | 0 |
| `wrappers/cpta/objects/banque_wrapper.rs` | 16 | 3 | 13 | 0 | 0 | 0 |
| `wrappers/cpta/objects/code_risque_wrapper.rs` | 6 | 3 | 1 | 0 | 0 | 2 |
| `wrappers/cpta/objects/collaborateur_wrapper.rs` | 12 | 3 | 9 | 0 | 0 | 0 |
| `wrappers/cpta/objects/compte_ana_wrapper.rs` | 2 | 1 | 0 | 0 | 1 | 0 |
| `wrappers/cpta/objects/compte_general_wrapper.rs` | 28 | 14 | 14 | 0 | 0 | 0 |
| `wrappers/cpta/objects/compte_reporting_wrapper.rs` | 16 | 6 | 3 | 0 | 0 | 7 |
| `wrappers/cpta/objects/contact_wrapper.rs` | 17 | 3 | 14 | 0 | 0 | 0 |
| `wrappers/cpta/objects/devise_wrapper.rs` | 20 | 11 | 9 | 4 | 0 | 0 |
| `wrappers/cpta/objects/dossier_contact_wrapper.rs` | 12 | 3 | 4 | 0 | 0 | 5 |
| `wrappers/cpta/objects/dossier_wrapper.rs` | 8 | 2 | 4 | 0 | 0 | 2 |
| `wrappers/cpta/objects/ecriture_ana_wrapper.rs` | 8 | 1 | 7 | 0 | 0 | 0 |
| `wrappers/cpta/objects/ecriture_od_wrapper.rs` | 6 | 3 | 3 | 0 | 0 | 0 |
| `wrappers/cpta/objects/ecriture_wrapper.rs` | 47 | 43 | 1 | 0 | 3 | 0 |
| `wrappers/cpta/objects/journal_analytique_wrapper.rs` | 14 | 3 | 5 | 0 | 0 | 6 |
| `wrappers/cpta/objects/journal_wrapper.rs` | 10 | 10 | 0 | 0 | 0 | 0 |
| `wrappers/cpta/objects/modele_ecriture_wrapper.rs` | 6 | 2 | 2 | 0 | 0 | 2 |
| `wrappers/cpta/objects/modele_grille_wrapper.rs` | 6 | 2 | 2 | 0 | 0 | 2 |
| `wrappers/cpta/objects/modele_reglement_wrapper.rs` | 11 | 3 | 8 | 0 | 0 | 0 |
| `wrappers/cpta/objects/nature_compte_wrapper.rs` | 16 | 2 | 7 | 0 | 0 | 7 |
| `wrappers/cpta/objects/pays_wrapper.rs` | 10 | 3 | 7 | 0 | 0 | 0 |
| `wrappers/cpta/objects/rappel_wrapper.rs` | 8 | 3 | 2 | 0 | 0 | 3 |
| `wrappers/cpta/objects/reglement_wrapper.rs` | 18 | 7 | 11 | 0 | 0 | 0 |
| `wrappers/cpta/objects/service_contact_wrapper.rs` | 6 | 2 | 2 | 0 | 0 | 2 |
| `wrappers/cpta/objects/struct_banque_wrapper.rs` | 12 | 2 | 5 | 0 | 0 | 5 |
| `wrappers/cpta/objects/taxe_wrapper.rs` | 18 | 13 | 5 | 6 | 0 | 0 |
| `wrappers/cpta/objects/tiers_autre_wrapper.rs` | 9 | 6 | 0 | 0 | 0 | 3 |
| `wrappers/cpta/objects/tiers_salarie_wrapper.rs` | 11 | 7 | 0 | 0 | 0 | 4 |
| `wrappers/cpta/objects/tiers_stat_wrapper.rs` | 7 | 2 | 3 | 0 | 0 | 2 |
| `wrappers/cpta/objects/tiers_type_wrapper.rs` | 6 | 2 | 2 | 0 | 0 | 2 |
| `wrappers/cpta/objects/tiers_wrapper.rs` | 56 | 28 | 16 | 1 | 12 | 0 |
| `wrappers/cpta/objects/type_contacts_wrapper.rs` | 6 | 2 | 2 | 0 | 0 | 2 |
| `wrappers/cpta/process/error_collection_wrapper.rs` | 5 | 4 | 0 | 0 | 1 | 0 |
| `wrappers/cpta/process/pm_encoder_wrapper.rs` | 20 | 17 | 0 | 2 | 1 | 0 |
| **Total** | **1820** | **1026** | **477** | **56** | **209** | **64** |

| Rust file | Methods with wrong arity `Name(args passed)` or absent from the reference |
|---|---|
| `wrappers/cial/cial_application_wrapper.rs` | `Open(1)`, `ReadFrom(0)`, `Synchro` |
| `wrappers/cial/factories/factory_agenda_wrapper.rs` | `QueryPredicate` |
| `wrappers/cial/factories/factory_arrondi_wrapper.rs` | `ReadFrom(0)`, `QueryPredicate` |
| `wrappers/cial/factories/factory_article_stat_wrapper.rs` | `QueryPredicate` |
| `wrappers/cial/factories/factory_article_wrapper.rs` | `QueryBaremeSoldeApplicable(0)`, `QueryDepotEmplacement(2)`, `QueryReferenceOrderReference(1)`, `QueryReplicate(0)`, `ReadFrom(0)`, `CreateInfoLibre` |
| `wrappers/cial/factories/factory_bareme_commission_wrapper.rs` | `ReadFrom(0)`, `QueryPredicate` |
| `wrappers/cial/factories/factory_bareme_rabais_wrapper.rs` | `ReadFrom(0)`, `QueryPredicate` |
| `wrappers/cial/factories/factory_bareme_solde_wrapper.rs` | `ReadFrom(0)`, `QueryPredicate` |
| `wrappers/cial/factories/factory_categorie_compta_achat_wrapper.rs` | `QueryPredicate` |
| `wrappers/cial/factories/factory_categorie_compta_stock_wrapper.rs` | `QueryPredicate` |
| `wrappers/cial/factories/factory_categorie_compta_vente_wrapper.rs` | `QueryPredicate` |
| `wrappers/cial/factories/factory_categorie_tarif_wrapper.rs` | `QueryPredicate` |
| `wrappers/cial/factories/factory_condition_livraison_wrapper.rs` | `QueryPredicate` |
| `wrappers/cial/factories/factory_conditionnement_wrapper.rs` | `QueryPredicate` |
| `wrappers/cial/factories/factory_depot_wrapper.rs` | `ExistCompteur(0)`, `ReadFrom(0)`, `ReadCompteur` |
| `wrappers/cial/factories/factory_document_vente_wrapper.rs` | `CreateFacture(0)`, `ReadFrom(0)`, `QueryPredicate` |
| `wrappers/cial/factories/factory_document_wrapper.rs` | `ReadFrom(0)`, `CreateInfoLibre`, `QueryPredicate` |
| `wrappers/cial/factories/factory_dossier_param_wrapper.rs` | `QueryPredicate` |
| `wrappers/cial/factories/factory_dossier_wrapper.rs` | `QueryPredicate` |
| `wrappers/cial/factories/factory_expedition_wrapper.rs` | `QueryPredicate` |
| `wrappers/cial/factories/factory_famille_wrapper.rs` | `ExistIntitule(0)`, `ReadFrom(0)`, `QueryPredicate` |
| `wrappers/cial/factories/factory_gamme_wrapper.rs` | `QueryPredicate` |
| `wrappers/cial/factories/factory_glossaire_wrapper.rs` | `QueryPredicate` |
| `wrappers/cial/factories/factory_modele_wrapper.rs` | `QueryPredicate` |
| `wrappers/cial/factories/factory_motif_devis_wrapper.rs` | `QueryPredicate` |
| `wrappers/cial/factories/factory_param_doc_achat_wrapper.rs` | `ReadFrom(0)`, `QueryPredicate` |
| `wrappers/cial/factories/factory_param_doc_interne_wrapper.rs` | `ReadFrom(0)`, `QueryPredicate` |
| `wrappers/cial/factories/factory_param_doc_stock_wrapper.rs` | `ReadFrom(0)`, `QueryPredicate` |
| `wrappers/cial/factories/factory_param_doc_vente_wrapper.rs` | `ReadFrom(0)`, `QueryPredicate` |
| `wrappers/cial/factories/factory_periodicite_wrapper.rs` | `QueryPredicate` |
| `wrappers/cial/factories/factory_produit_wrapper.rs` | `QueryPredicate` |
| `wrappers/cial/factories/factory_souche_achat_wrapper.rs` | `ReadFrom(0)`, `QueryPredicate` |
| `wrappers/cial/factories/factory_souche_interne_wrapper.rs` | `ReadFrom(0)`, `QueryPredicate` |
| `wrappers/cial/factories/factory_souche_stock_wrapper.rs` | `ReadFrom(0)`, `QueryPredicate` |
| `wrappers/cial/factories/factory_souche_vente_wrapper.rs` | `ReadFrom(0)`, `QueryPredicate` |
| `wrappers/cial/factories/factory_unite_wrapper.rs` | `QueryPredicate` |
| `wrappers/cial/objects/arrondi_wrapper.rs` | `nNumero` |
| `wrappers/cial/objects/article_stat_wrapper.rs` | `nNumero` |
| `wrappers/cial/objects/bareme_commission_wrapper.rs` | `Actif`, `MontantMax`, `MontantMin`, `Priorite`, `nNumero` |
| `wrappers/cial/objects/bareme_rabais_wrapper.rs` | `Actif`, `MontantMin`, `Priorite`, `QuantiteMin`, `nNumero` |
| `wrappers/cial/objects/bareme_solde_wrapper.rs` | `Actif`, `Priorite`, `PrixSolde`, `StockMin`, `nNumero` |
| `wrappers/cial/objects/categorie_compta_achat_wrapper.rs` | `nNumero` |
| `wrappers/cial/objects/categorie_compta_stock_wrapper.rs` | `nNumero` |
| `wrappers/cial/objects/categorie_compta_vente_wrapper.rs` | `nNumero` |
| `wrappers/cial/objects/categorie_tarif_wrapper.rs` | `nNumero` |
| `wrappers/cial/objects/condition_livraison_wrapper.rs` | `nNumero` |
| `wrappers/cial/objects/conditionnement_wrapper.rs` | `Poids`, `Volume` |
| `wrappers/cial/objects/document_achat_wrapper.rs` | `CreateLigne`, `DocumentLignes`, `Duplicate`, `RecalculateTotals`, `TransferTo`, `ValidateDocument` |
| `wrappers/cial/objects/document_stock_wrapper.rs` | `CreateLigne`, `DocumentLignes`, `Duplicate` |
| `wrappers/cial/objects/document_vente_wrapper.rs` | `AddPayment`, `CloseDocument`, `CreateLigne`, `DocumentLignes`, `Duplicate`, `GetLigne`, `PrintPreview`, `RecalculateTotals`, `SendEmail`, `TransferTo`, `ValidateDocument` |
| `wrappers/cial/objects/dossier_wrapper.rs` | `Racourci` |
| `wrappers/cial/objects/expedition_wrapper.rs` | `nNumero` |
| `wrappers/cial/objects/gamme_wrapper.rs` | `Actif`, `GammeEnumeres`, `LongueurEnumere`, `Obligatoire`, `TypeGamme`, `nNumero` |
| `wrappers/cial/objects/glossaire_wrapper.rs` | `Actif`, `Langue`, `TypeGlossaire` |
| `wrappers/cial/objects/modele_wrapper.rs` | `nNumero` |
| `wrappers/cial/objects/param_doc_achat_wrapper.rs` | `nNumero` |
| `wrappers/cial/objects/param_doc_interne_wrapper.rs` | `nNumero` |
| `wrappers/cial/objects/param_doc_stock_wrapper.rs` | `nNumero` |
| `wrappers/cial/objects/param_doc_vente_wrapper.rs` | `nNumero` |
| `wrappers/cial/objects/periodicite_wrapper.rs` | `nNumero` |
| `wrappers/cial/objects/produit_wrapper.rs` | `CompteAchat`, `CompteStock`, `CompteVente`, `TypeProduit`, `nNumero` |
| `wrappers/cial/objects/souche_achat_wrapper.rs` | `Longueur`, `Prefixe`, `RAZAnnuelle`, `Suffixe`, `nNumero` |
| `wrappers/cial/objects/souche_interne_wrapper.rs` | `Longueur`, `Prefixe`, `RAZAnnuelle`, `Suffixe`, `nNumero` |
| `wrappers/cial/objects/souche_stock_wrapper.rs` | `Longueur`, `Prefixe`, `RAZAnnuelle`, `Suffixe`, `nNumero` |
| `wrappers/cial/objects/souche_vente_wrapper.rs` | `Longueur`, `Prefixe`, `RAZAnnuelle`, `Suffixe`, `nNumero` |
| `wrappers/cial/objects/unite_wrapper.rs` | `Abreviation`, `CoefConversion`, `NbDecimales`, `TypeUnite`, `UniteBase` |
| `wrappers/cpta/cpta_application_wrapper.rs` | `FactoryAdresse`, `FactoryContact` |
| `wrappers/cpta/factories/factory_adresse_wrapper.rs` | `QueryTiers(1)`, `ReadFrom(0)`, `ExistsByTiers`, `ListByTiers`, `ListByType`, `QueryPays`, `QueryPredicate`, `QueryVille`, `ReadByTiers`, `ReadByTiersType` |
| `wrappers/cpta/factories/factory_analyse_wrapper.rs` | `ReadFrom(0)`, `QueryPredicate` |
| `wrappers/cpta/factories/factory_analytique_wrapper.rs` | `ListActif`, `QueryNiveau` |
| `wrappers/cpta/factories/factory_banque_wrapper.rs` | `QueryJournal(1)`, `ExistCompteG`, `QueryDevise`, `QueryPredicate`, `ReadCompteG` |
| `wrappers/cpta/factories/factory_code_risque_wrapper.rs` | `QueryPredicate` |
| `wrappers/cpta/factories/factory_collaborateur_wrapper.rs` | `ListOrderNom`, `QueryPredicate`, `QueryService` |
| `wrappers/cpta/factories/factory_compte_ana_wrapper.rs` | `ReadFrom(0)`, `CreateInfoLibre`, `QueryPredicate` |
| `wrappers/cpta/factories/factory_compte_reporting_wrapper.rs` | `QueryTypeNumeroOrderNumero(1)`, `QueryPredicate` |
| `wrappers/cpta/factories/factory_contact_wrapper.rs` | `QueryTiers(1)`, `ReadPrincipal(1)`, `ExistByTiersNom`, `ListByTiers`, `ListOrderNom`, `ListPrincipalOnly`, `QueryFonction`, `QueryPredicate`, `QueryService`, `ReadByTiersNom` |
| `wrappers/cpta/factories/factory_dossier_contact_wrapper.rs` | `QueryPredicate` |
| `wrappers/cpta/factories/factory_dossier_wrapper.rs` | `ReadFrom(0)`, `QueryPredicate` |
| `wrappers/cpta/factories/factory_ecriture_ana_wrapper.rs` | `QueryCompteA`, `QueryPredicate` |
| `wrappers/cpta/factories/factory_ecriture_od_wrapper.rs` | `ListByJournal`, `ListOrderDate`, `QueryPeriode`, `QueryPredicate` |
| `wrappers/cpta/factories/factory_ecriture_wrapper.rs` | `QueryCompteG(1)`, `QueryTiers(1)`, `CreateInfoLibre` |
| `wrappers/cpta/factories/factory_journal_analytique_wrapper.rs` | `ReadFrom(0)`, `QueryPredicate` |
| `wrappers/cpta/factories/factory_journal_wrapper.rs` | `QueryPredicate` |
| `wrappers/cpta/factories/factory_modele_ecriture_wrapper.rs` | `QueryPredicate` |
| `wrappers/cpta/factories/factory_modele_grille_wrapper.rs` | `QueryPredicate` |
| `wrappers/cpta/factories/factory_modele_reglement_wrapper.rs` | `QueryPredicate` |
| `wrappers/cpta/factories/factory_nature_compte_wrapper.rs` | `ReadFrom(0)`, `QueryPredicate` |
| `wrappers/cpta/factories/factory_pays_wrapper.rs` | `ListUE`, `QueryPredicate` |
| `wrappers/cpta/factories/factory_rappel_wrapper.rs` | `QueryPredicate` |
| `wrappers/cpta/factories/factory_reglement_wrapper.rs` | `QueryPredicate` |
| `wrappers/cpta/factories/factory_service_contact_wrapper.rs` | `QueryPredicate` |
| `wrappers/cpta/factories/factory_struct_banque_wrapper.rs` | `QueryPredicate` |
| `wrappers/cpta/factories/factory_taxe_wrapper.rs` | `CreateInfoLibre`, `QueryPredicate` |
| `wrappers/cpta/factories/factory_tiers_autre_wrapper.rs` | `ReadFrom(0)`, `QueryPredicate` |
| `wrappers/cpta/factories/factory_tiers_salarie_wrapper.rs` | `ReadFrom(0)`, `QueryPredicate` |
| `wrappers/cpta/factories/factory_tiers_stat_wrapper.rs` | `QueryPredicate` |
| `wrappers/cpta/factories/factory_tiers_type_wrapper.rs` | `QueryPredicate` |
| `wrappers/cpta/factories/factory_tiers_wrapper.rs` | `QueryReplicate(0)`, `QueryTypeNumeroOrderNumero(1)` |
| `wrappers/cpta/factories/factory_type_contacts_wrapper.rs` | `QueryPredicate` |
| `wrappers/cpta/loggable_wrapper.rs` | `ApplicationToken`, `ServiceId`, `ServiceName` |
| `wrappers/cpta/objects/compte_ana_wrapper.rs` | `Numero` |
| `wrappers/cpta/objects/devise_wrapper.rs` | `Code(1)`, `D_Cours(1)`, `D_Format(1)`, `Intitule(1)` |
| `wrappers/cpta/objects/ecriture_wrapper.rs` | `GetEcritureRegistreTaxes`, `GetRegistreTaxes`, `HasRegistreTaxes` |
| `wrappers/cpta/objects/taxe_wrapper.rs` | `TA_Code(1)`, `TA_Intitule(1)`, `TA_Provenance(1)`, `TA_Sens(1)`, `TA_Taux(1)`, `TA_Type(1)` |
| `wrappers/cpta/objects/tiers_wrapper.rs` | `InfoLibre(2)`, `CAPeriode`, `CategorieComptable`, `DateDernierReglement`, `DateDerniereFacture`, `Encours`, `EncoursDevise`, `MontantDernierReglement`, `MontantDerniereFacture`, `SoldeEchu`, `SoldeJourJ`, `SoldeNonEchu`, `Transporteur` |
| `wrappers/cpta/process/error_collection_wrapper.rs` | `Text` |
| `wrappers/cpta/process/pm_encoder_wrapper.rs` | `AddTiersPart(0)`, `Equilibrer(0)`, `ListEcrituresOut` |


## 5. Members exposed by the Python SDK (generated)

Generated with `python scripts/python_members.py`. Every member below is
taken from the Sage Objets Métiers v12 reference (interface, name, argument
order and type) and is unit-tested for name and argument order against a
simulated COM server. **Runtime status on real Sage: 🧪 pending** — run
`tests/integration/test_read_model.py`, which reads every field listed here,
and record the result in the [compatibility matrix](../compatibility.md).

Python field names are the Sage property names in lower case
(`CT_Num` → `ct_num`, `CompteGPrinc` → `comptegprinc`). Fields are read-only
from Python in this version; "R/W" records what Sage allows.

| Python | Sage interface | Kind | Python member | Sage member | Type / writable in Sage |
|---|---|---|---|---|---|
| `GeneralAccount` | `IBOCompteG3` | field | `cg_num` | `CG_Num` | Str, R/W |
| `GeneralAccount` | `IBOCompteG3` | field | `cg_intitule` | `CG_Intitule` | Str, R/W |
| `GeneralAccount` | `IBOCompteG3` | field | `cg_classement` | `CG_Classement` | Str, R/W |
| `GeneralAccount` | `IBOCompteG3` | field | `cg_raccourci` | `CG_Raccourci` | Str, R/W |
| `GeneralAccount` | `IBOCompteG3` | field | `cg_type` | `CG_Type` | Enum, R/W |
| `GeneralAccount` | `IBOCompteG3` | field | `cg_report` | `CG_Report` | Enum, R/W |
| `GeneralAccount` | `IBOCompteG3` | field | `cg_analytique` | `CG_Analytique` | Bool, R/W |
| `GeneralAccount` | `IBOCompteG3` | field | `cg_devise` | `CG_Devise` | Bool, R/W |
| `GeneralAccount` | `IBOCompteG3` | field | `cg_echeance` | `CG_Echeance` | Bool, R/W |
| `GeneralAccount` | `IBOCompteG3` | field | `cg_lettrage` | `CG_Lettrage` | Bool, R/W |
| `GeneralAccount` | `IBOCompteG3` | field | `cg_lettragesaisie` | `CG_LettrageSaisie` | Bool, R/W |
| `GeneralAccount` | `IBOCompteG3` | field | `cg_quantite` | `CG_Quantite` | Bool, R/W |
| `GeneralAccount` | `IBOCompteG3` | field | `cg_regroup` | `CG_Regroup` | Bool, R/W |
| `GeneralAccount` | `IBOCompteG3` | field | `cg_sautpage` | `CG_SautPage` | Bool, R/W |
| `GeneralAccount` | `IBOCompteG3` | field | `cg_sautligne` | `CG_SautLigne` | Int, R/W |
| `GeneralAccount` | `IBOCompteG3` | field | `cg_sommeil` | `CG_Sommeil` | Bool, R/W |
| `GeneralAccount` | `IBOCompteG3` | field | `cg_tiers` | `CG_Tiers` | Bool, R/W |
| `GeneralAccount` | `IBOCompteG3` | field | `cg_datecreate` | `CG_DateCreate` | Date, R |
| `GeneralAccount` | `IBOCompteG3` | field | `devise` | `Devise` | Ref, R/W |
| `GeneralAccount` | `IBOCompteG3` | field | `taxe` | `Taxe` | Ref, R/W |
| `GeneralAccountFactory` | `IBOCompteGFactory3` | factory method | `exists()` | `ExistNumero` | |
| `GeneralAccountFactory` | `IBOCompteGFactory3` | factory method | `read()` | `ReadNumero` | |
| `GeneralAccountFactory` | `IBOCompteGFactory3` | factory method | `list_order_classement()` | `ListOrderClassement` | |
| `GeneralAccountFactory` | `IBOCompteGFactory3` | factory method | `list_order_type()` | `ListOrderType` | |
| `GeneralAccountFactory` | `IBOCompteGFactory3` | factory method | `query_actif_order_classement()` | `QueryActifOrderClassement` | |
| `GeneralAccountFactory` | `IBOCompteGFactory3` | factory method | `query_actif_order_numero()` | `QueryActifOrderNumero` | |
| `GeneralAccountFactory` | `IBOCompteGFactory3` | factory method | `query_actif_order_type()` | `QueryActifOrderType` | |
| `GeneralAccountFactory` | `IBOCompteGFactory3` | factory method | `query_type_numero_order_numero()` | `QueryTypeNumeroOrderNumero` | |
| `Currency` | `IBPDevise2` | field | `d_intitule` | `D_Intitule` | Str, R/W |
| `Currency` | `IBPDevise2` | field | `d_codeiso` | `D_CodeISO` | Str, R/W |
| `Currency` | `IBPDevise2` | field | `d_codeisonum` | `D_CodeISONum` | Str, R/W |
| `Currency` | `IBPDevise2` | field | `d_format` | `D_Format` | Str, R/W |
| `Currency` | `IBPDevise2` | field | `d_monnaie` | `D_Monnaie` | Str, R/W |
| `Currency` | `IBPDevise2` | field | `d_sousmonnaie` | `D_SousMonnaie` | Str, R/W |
| `Currency` | `IBPDevise2` | field | `d_sigle` | `D_Sigle` | Str, R/W |
| `Currency` | `IBPDevise2` | field | `d_cours` | `D_Cours` | Float, R/W |
| `Currency` | `IBPDevise2` | field | `d_coursclot` | `D_CoursClot` | Float, R/W |
| `Currency` | `IBPDevise2` | field | `d_coursp` | `D_CoursP` | Float, R/W |
| `Currency` | `IBPDevise2` | field | `d_anccours` | `D_AncCours` | Float, R/W |
| `Currency` | `IBPDevise2` | field | `d_ancdate` | `D_AncDate` | Date, R/W |
| `Currency` | `IBPDevise2` | field | `d_mode` | `D_Mode` | Enum, R/W |
| `Currency` | `IBPDevise2` | field | `d_ancmode` | `D_AncMode` | Enum, R/W |
| `Currency` | `IBPDevise2` | field | `d_euro` | `D_Euro` | Bool, R/W |
| `Currency` | `IBPDevise2` | object method | `convert()` | `Convert` | |
| `CurrencyFactory` | `IBPDeviseFactory2` | factory method | `exists_code_iso()` | `ExistCodeISO` | |
| `CurrencyFactory` | `IBPDeviseFactory2` | factory method | `read_code_iso()` | `ReadCodeISO` | |
| `CurrencyFactory` | `IBPDeviseFactory2` | factory method | `exists_intitule()` | `ExistIntitule` | |
| `CurrencyFactory` | `IBPDeviseFactory2` | factory method | `read_intitule()` | `ReadIntitule` | |
| `Journal` | `IBOJournal3` | field | `jo_num` | `JO_Num` | Str, R/W |
| `Journal` | `IBOJournal3` | field | `jo_intitule` | `JO_Intitule` | Str, R/W |
| `Journal` | `IBOJournal3` | field | `jo_type` | `JO_Type` | Enum, R/W |
| `Journal` | `IBOJournal3` | field | `jo_numpiece` | `JO_NumPiece` | Enum, R/W |
| `Journal` | `IBOJournal3` | field | `jo_rappro` | `JO_Rappro` | Enum, R/W |
| `Journal` | `IBOJournal3` | field | `jo_contrepartie` | `JO_Contrepartie` | Bool, R/W |
| `Journal` | `IBOJournal3` | field | `jo_ifrs` | `JO_IFRS` | Bool, R/W |
| `Journal` | `IBOJournal3` | field | `jo_lettragesaisie` | `JO_LettrageSaisie` | Bool, R/W |
| `Journal` | `IBOJournal3` | field | `jo_notcalctot` | `JO_NotCalcTot` | Bool, R/W |
| `Journal` | `IBOJournal3` | field | `jo_reglement` | `JO_Reglement` | Bool, R/W |
| `Journal` | `IBOJournal3` | field | `jo_saisanal` | `JO_SaisAnal` | Bool, R/W |
| `Journal` | `IBOJournal3` | field | `jo_sommeil` | `JO_Sommeil` | Bool, R/W |
| `Journal` | `IBOJournal3` | field | `compteg` | `CompteG` | Ref, R/W |
| `Journal` | `IBOJournal3` | object method | `next_ec_piece()` | `NextEC_Piece` | |
| `JournalFactory` | `IBOJournalFactory3` | factory method | `exists()` | `ExistNumero` | |
| `JournalFactory` | `IBOJournalFactory3` | factory method | `read()` | `ReadNumero` | |
| `Tax` | `IBOTaxe3` | field | `ta_code` | `TA_Code` | Str, R/W |
| `Tax` | `IBOTaxe3` | field | `ta_intitule` | `TA_Intitule` | Str, R/W |
| `Tax` | `IBOTaxe3` | field | `ta_taux` | `TA_Taux` | Float, R/W |
| `Tax` | `IBOTaxe3` | field | `ta_ttaux` | `TA_TTaux` | Enum, R/W |
| `Tax` | `IBOTaxe3` | field | `ta_type` | `TA_Type` | Enum, R/W |
| `Tax` | `IBOTaxe3` | field | `ta_sens` | `TA_Sens` | Enum, R/W |
| `Tax` | `IBOTaxe3` | field | `ta_provenance` | `TA_Provenance` | Enum, R/W |
| `Tax` | `IBOTaxe3` | field | `ta_np` | `TA_NP` | Bool, R/W |
| `Tax` | `IBOTaxe3` | field | `ta_assujet` | `TA_Assujet` | Float, R/W |
| `Tax` | `IBOTaxe3` | field | `ta_regroup` | `TA_Regroup` | Str, R/W |
| `Tax` | `IBOTaxe3` | field | `ta_grillebase` | `TA_GrilleBase` | Str, R/W |
| `Tax` | `IBOTaxe3` | field | `ta_grilletaxe` | `TA_GrilleTaxe` | Str, R/W |
| `Tax` | `IBOTaxe3` | field | `compteg` | `CompteG` | Ref, R/W |
| `TaxFactory` | `IBOTaxeFactory3` | factory method | `exists()` | `ExistCode` | |
| `TaxFactory` | `IBOTaxeFactory3` | factory method | `read()` | `ReadNumero` | |
| `Customer` | `IBOClient3` | field | `ct_assurance` | `CT_Assurance` | Float, R/W |
| `Customer` | `IBOClient3` | field | `ct_blfact` | `CT_BLFact` | Bool, R/W |
| `Customer` | `IBOClient3` | field | `ct_controlenc` | `CT_ControlEnc` | Enum, R/W |
| `Customer` | `IBOClient3` | field | `ct_delaitransport` | `CT_DelaiTransport` | Int, R/W |
| `Customer` | `IBOClient3` | field | `ct_livrpartielle` | `CT_LivrPartielle` | Bool, R/W |
| `Customer` | `IBOClient3` | field | `ct_prioritelivr` | `CT_PrioriteLivr` | Int, R/W |
| `Customer` | `IBOClient3` | field | `ct_facture` | `CT_Facture` | Int, R/W |
| `Customer` | `IBOClient3` | field | `ct_prospect` | `CT_Prospect` | Bool, R |
| `Customer` | `IBOClient3` | field | `centraleachat` | `CentraleAchat` | Ref, R/W |
| `Customer` | `IBOClient3` | object method | `risque_reel()` | `RisqueReel` | |
| `CustomerFactory` | `IBOClientFactory3` | factory method | `exists()` | `ExistNumero` | |
| `CustomerFactory` | `IBOClientFactory3` | factory method | `read()` | `ReadNumero` | |
| `CustomerFactory` | `IBOClientFactory3` | factory method | `list_order_classement()` | `ListOrderClassement` | |
| `Supplier` | `IBOFournisseur3` | field | `ct_delaiappro` | `CT_DelaiAppro` | Int, R/W |
| `SupplierFactory` | `IBOFournisseurFactory3` | factory method | `exists()` | `ExistNumero` | |
| `SupplierFactory` | `IBOFournisseurFactory3` | factory method | `read()` | `ReadNumero` | |
| `SupplierFactory` | `IBOFournisseurFactory3` | factory method | `list_order_classement()` | `ListOrderClassement` | |
| `ThirdParty` | `IBOTiers3` | field | `ct_num` | `CT_Num` | Str, R/W |
| `ThirdParty` | `IBOTiers3` | field | `ct_intitule` | `CT_Intitule` | Str, R/W |
| `ThirdParty` | `IBOTiers3` | field | `ct_type` | `CT_Type` | Enum, R |
| `ThirdParty` | `IBOTiers3` | field | `ct_classement` | `CT_Classement` | Str, R/W |
| `ThirdParty` | `IBOTiers3` | field | `ct_contact` | `CT_Contact` | Str, R/W |
| `ThirdParty` | `IBOTiers3` | field | `ct_qualite` | `CT_Qualite` | Str, R/W |
| `ThirdParty` | `IBOTiers3` | field | `ct_raccourci` | `CT_Raccourci` | Str, R/W |
| `ThirdParty` | `IBOTiers3` | field | `ct_siret` | `CT_Siret` | Str, R/W |
| `ThirdParty` | `IBOTiers3` | field | `ct_identifiant` | `CT_Identifiant` | Str, R/W |
| `ThirdParty` | `IBOTiers3` | field | `ct_ape` | `CT_Ape` | Str, R/W |
| `ThirdParty` | `IBOTiers3` | field | `ct_email` | `CT_EMail` | Str, R/W |
| `ThirdParty` | `IBOTiers3` | field | `ct_commentaire` | `CT_Commentaire` | Str, R/W |
| `ThirdParty` | `IBOTiers3` | field | `ct_edicode` | `CT_EdiCode` | Str, R/W |
| `ThirdParty` | `IBOTiers3` | field | `ct_lettrage` | `CT_Lettrage` | Bool, R/W |
| `ThirdParty` | `IBOTiers3` | field | `ct_notrappel` | `CT_NotRappel` | Bool, R/W |
| `ThirdParty` | `IBOTiers3` | field | `ct_sautpage` | `CT_SautPage` | Bool, R/W |
| `ThirdParty` | `IBOTiers3` | field | `ct_sautligne` | `CT_SautLigne` | Int, R/W |
| `ThirdParty` | `IBOTiers3` | field | `ct_sommeil` | `CT_Sommeil` | Bool, R/W |
| `ThirdParty` | `IBOTiers3` | field | `ct_validech` | `CT_ValidEch` | Bool, R/W |
| `ThirdParty` | `IBOTiers3` | field | `ct_datecreate` | `CT_DateCreate` | Date, R |
| `ThirdParty` | `IBOTiers3` | field | `adresse` | `Adresse` | Ref, R/W |
| `ThirdParty` | `IBOTiers3` | field | `telecom` | `Telecom` | Ref, R/W |
| `ThirdParty` | `IBOTiers3` | field | `comptegprinc` | `CompteGPrinc` | Ref, R/W |
| `ThirdParty` | `IBOTiers3` | field | `devise` | `Devise` | Ref, R/W |
| `ThirdParty` | `IBOTiers3` | object method | `ct_stat()` | `CT_Stat` | |
| `ThirdParty` | `IBOTiers3` | object method | `solde()` | `Solde` | |
| `ThirdPartyFactory` | `IBOTiersFactory3` | factory method | `exists()` | `ExistNumero` | |
| `ThirdPartyFactory` | `IBOTiersFactory3` | factory method | `read()` | `ReadNumero` | |
| `ThirdPartyFactory` | `IBOTiersFactory3` | factory method | `list_order_classement()` | `ListOrderClassement` | |
| `ThirdPartyFactory` | `IBOTiersFactory3` | factory method | `list_order_numero()` | `ListOrderNumero` | |
| `ThirdPartyFactory` | `IBOTiersFactory3` | factory method | `list_order_type()` | `ListOrderType` | |
| `ThirdPartyFactory` | `IBOTiersFactory3` | factory method | `query_actif_order_numero()` | `QueryActifOrderNumero` | |
| `ThirdPartyFactory` | `IBOTiersFactory3` | factory method | `query_mouvemente_order_numero()` | `QueryMouvementeOrderNumero` | |
| `ThirdPartyFactory` | `IBOTiersFactory3` | factory method | `query_type_numero_order_numero()` | `QueryTypeNumeroOrderNumero` | |
| `TradingPartner` | `IBOTiersPart3` | field | `ct_coface` | `CT_Coface` | Str, R/W |
| `TradingPartner` | `IBOTiersPart3` | field | `ct_encours` | `CT_Encours` | Float, R/W |
| `TradingPartner` | `IBOTiersPart3` | field | `ct_surveillance` | `CT_Surveillance` | Bool, R/W |
| `TradingPartner` | `IBOTiersPart3` | field | `ct_svca` | `CT_SvCA` | Float, R |
| `TradingPartner` | `IBOTiersPart3` | field | `ct_svresultat` | `CT_SvResultat` | Float, R |
| `TradingPartner` | `IBOTiersPart3` | field | `ct_svcotation` | `CT_SvCotation` | Str, R |
| `TradingPartner` | `IBOTiersPart3` | field | `ct_sveffectif` | `CT_SvEffectif` | Str, R |
| `TradingPartner` | `IBOTiersPart3` | field | `ct_svformejuri` | `CT_SvFormeJuri` | Str, R |
| `TradingPartner` | `IBOTiersPart3` | field | `ct_svregul` | `CT_SvRegul` | Str, R |
| `TradingPartner` | `IBOTiersPart3` | field | `ct_svobjetmaj` | `CT_SvObjetMaj` | Str, R |
| `TradingPartner` | `IBOTiersPart3` | field | `ct_svincident` | `CT_SvIncident` | Int, R |
| `TradingPartner` | `IBOTiersPart3` | field | `ct_svnbmoisbilan` | `CT_SvNbMoisBilan` | Int, R |
| `TradingPartner` | `IBOTiersPart3` | field | `ct_svprivil` | `CT_SvPrivil` | Int, R |
| `TradingPartner` | `IBOTiersPart3` | field | `ct_svdatebilan` | `CT_SvDateBilan` | Date, R |
| `TradingPartner` | `IBOTiersPart3` | field | `ct_svdatecreate` | `CT_SvDateCreate` | Date, R |
| `TradingPartner` | `IBOTiersPart3` | field | `ct_svdateincid` | `CT_SvDateIncid` | Date, R |
| `TradingPartner` | `IBOTiersPart3` | field | `ct_svdatemaj` | `CT_SvDateMaj` | Date, R |
| `TradingPartner` | `IBOTiersPart3` | field | `tauxescompte` | `TauxEscompte` | Float, R/W |
| `TradingPartner` | `IBOTiersPart3` | field | `tauxremise` | `TauxRemise` | Float, R/W |
| `TradingPartner` | `IBOTiersPart3` | field | `tauxreleve` | `TauxReleve` | Float, R/W |
| `TradingPartner` | `IBOTiersPart3` | field | `tauxrfa` | `TauxRFA` | Float, R/W |
| `TradingPartner` | `IBOTiersPart3` | field | `tierspayeur` | `TiersPayeur` | Ref, R/W |
| `TradingPartner` | `IBOTiersPart3` | object method | `depassement_encours()` | `DepassementEncours` | |
| `TradingPartner` | `IBOTiersPart3` | object method | `depassement_encours2()` | `DepassementEncours2` | |
| `TradingPartner` | `IBOTiersPart3` | object method | `derniere_facture()` | `DerniereFacture` | |
| `TradingPartner` | `IBOTiersPart3` | object method | `dernier_reglement()` | `DernierReglement` | |
| `TradingPartner` | `IBOTiersPart3` | object method | `solde_echus1()` | `SoldeEchus1` | |
| `TradingPartner` | `IBOTiersPart3` | object method | `solde_echus2()` | `SoldeEchus2` | |
| `TradingPartner` | `IBOTiersPart3` | object method | `solde_echus3()` | `SoldeEchus3` | |
| `TradingPartner` | `IBOTiersPart3` | object method | `solde_non_echus()` | `SoldeNonEchus` | |
| `TradingPartner` | `IBOTiersPart3` | object method | `portefeuille()` | `Portefeuille` | |
| `TradingPartner` | `IBOTiersPart3` | object method | `portefeuille_commande()` | `PortefeuilleCommande` | |
| `TradingPartner` | `IBOTiersPart3` | object method | `total_reglement()` | `TotalReglement` | |
| `Article` | `IBOArticle3` | field | `ar_ref` | `AR_Ref` | Str, R/W |
| `Article` | `IBOArticle3` | field | `ar_design` | `AR_Design` | Str, R/W |
| `Article` | `IBOArticle3` | field | `ar_type` | `AR_Type` | Enum, R/W |
| `Article` | `IBOArticle3` | field | `ar_nature` | `AR_Nature` | Enum, R/W |
| `Article` | `IBOArticle3` | field | `ar_nomencl` | `AR_Nomencl` | Enum, R/W |
| `Article` | `IBOArticle3` | field | `ar_suivistock` | `AR_SuiviStock` | Enum, R/W |
| `Article` | `IBOArticle3` | field | `ar_unitepoids` | `AR_UnitePoids` | Enum, R/W |
| `Article` | `IBOArticle3` | field | `ar_codebarre` | `AR_CodeBarre` | Str, R/W |
| `Article` | `IBOArticle3` | field | `ar_edicode` | `AR_EdiCode` | Str, R/W |
| `Article` | `IBOArticle3` | field | `ar_codefiscal` | `AR_CodeFiscal` | Str, R/W |
| `Article` | `IBOArticle3` | field | `ar_raccourci` | `AR_Raccourci` | Str, R/W |
| `Article` | `IBOArticle3` | field | `ar_langue1` | `AR_Langue1` | Str, R/W |
| `Article` | `IBOArticle3` | field | `ar_langue2` | `AR_Langue2` | Str, R/W |
| `Article` | `IBOArticle3` | field | `ar_pays` | `AR_Pays` | Str, R/W |
| `Article` | `IBOArticle3` | field | `ar_photo` | `AR_Photo` | Str, R/W |
| `Article` | `IBOArticle3` | field | `ar_prixachat` | `AR_PrixAchat` | Float, R/W |
| `Article` | `IBOArticle3` | field | `ar_prixven` | `AR_PrixVen` | Float, R/W |
| `Article` | `IBOArticle3` | field | `ar_punet` | `AR_PUNet` | Float, R/W |
| `Article` | `IBOArticle3` | field | `ar_coef` | `AR_Coef` | Float, R/W |
| `Article` | `IBOArticle3` | field | `ar_coutstd` | `AR_CoutStd` | Float, R/W |
| `Article` | `IBOArticle3` | field | `ar_poidsbrut` | `AR_PoidsBrut` | Float, R/W |
| `Article` | `IBOArticle3` | field | `ar_poidsnet` | `AR_PoidsNet` | Float, R/W |
| `Article` | `IBOArticle3` | field | `ar_qtecomp` | `AR_QteComp` | Float, R/W |
| `Article` | `IBOArticle3` | field | `ar_qteoperatoire` | `AR_QteOperatoire` | Float, R/W |
| `Article` | `IBOArticle3` | field | `ar_delai` | `AR_Delai` | Int, R/W |
| `Article` | `IBOArticle3` | field | `ar_delaifabrication` | `AR_DelaiFabrication` | Int, R/W |
| `Article` | `IBOArticle3` | field | `ar_delaiperemption` | `AR_DelaiPeremption` | Int, R/W |
| `Article` | `IBOArticle3` | field | `ar_delaisecurite` | `AR_DelaiSecurite` | Int, R/W |
| `Article` | `IBOArticle3` | field | `ar_garantie` | `AR_Garantie` | Int, R/W |
| `Article` | `IBOArticle3` | field | `ar_nbcolis` | `AR_NbColis` | Int, R/W |
| `Article` | `IBOArticle3` | field | `ar_prixttc` | `AR_PrixTTC` | Bool, R/W |
| `Article` | `IBOArticle3` | field | `ar_sommeil` | `AR_Sommeil` | Bool, R/W |
| `Article` | `IBOArticle3` | field | `ar_publie` | `AR_Publie` | Bool, R/W |
| `Article` | `IBOArticle3` | field | `ar_contremarque` | `AR_Contremarque` | Bool, R/W |
| `Article` | `IBOArticle3` | field | `ar_escompte` | `AR_Escompte` | Bool, R/W |
| `Article` | `IBOArticle3` | field | `ar_factforfait` | `AR_FactForfait` | Bool, R/W |
| `Article` | `IBOArticle3` | field | `ar_factpoids` | `AR_FactPoids` | Bool, R/W |
| `Article` | `IBOArticle3` | field | `ar_fictif` | `AR_Fictif` | Bool, R/W |
| `Article` | `IBOArticle3` | field | `ar_horsstat` | `AR_HorsStat` | Bool, R/W |
| `Article` | `IBOArticle3` | field | `ar_notimp` | `AR_NotImp` | Bool, R/W |
| `Article` | `IBOArticle3` | field | `ar_prevision` | `AR_Prevision` | Bool, R/W |
| `Article` | `IBOArticle3` | field | `ar_soustraitance` | `AR_SousTraitance` | Bool, R/W |
| `Article` | `IBOArticle3` | field | `ar_vtedebit` | `AR_VteDebit` | Bool, R/W |
| `Article` | `IBOArticle3` | field | `ar_datecreation` | `AR_DateCreation` | Date, R |
| `Article` | `IBOArticle3` | field | `ar_datemodif` | `AR_DateModif` | Date, R |
| `Article` | `IBOArticle3` | field | `famille` | `Famille` | Ref, R/W |
| `Article` | `IBOArticle3` | field | `articlesubstitution` | `ArticleSubstitution` | Ref, R/W |
| `Article` | `IBOArticle3` | object method | `ar_stat()` | `AR_Stat` | |
| `Article` | `IBOArticle3` | object method | `stock_reel()` | `StockReel` | |
| `Article` | `IBOArticle3` | object method | `stock_reserve()` | `StockReserve` | |
| `Article` | `IBOArticle3` | object method | `stock_commande()` | `StockCommande` | |
| `Article` | `IBOArticle3` | object method | `stock_dispo()` | `StockDispo` | |
| `Article` | `IBOArticle3` | object method | `stock_prepare()` | `StockPrepare` | |
| `Article` | `IBOArticle3` | object method | `stock_a_terme()` | `StockATerme` | |
| `Article` | `IBOArticle3` | object method | `stock_commande_contremarque()` | `StockCommandeContremarque` | |
| `Article` | `IBOArticle3` | object method | `stock_reserve_contremarque()` | `StockReserveContremarque` | |
| `Article` | `IBOArticle3` | object method | `stock_qte()` | `StockQte` | |
| `Article` | `IBOArticle3` | object method | `stock_valeur()` | `StockValeur` | |
| `ArticleFactory` | `IBOArticleFactory3` | factory method | `exists()` | `ExistReference` | |
| `ArticleFactory` | `IBOArticleFactory3` | factory method | `read()` | `ReadReference` | |
| `ArticleFactory` | `IBOArticleFactory3` | factory method | `exists_code_barre()` | `ExistCodeBarre` | |
| `ArticleFactory` | `IBOArticleFactory3` | factory method | `read_code_barre()` | `ReadCodeBarre` | |
| `ArticleFactory` | `IBOArticleFactory3` | factory method | `list_order_reference()` | `ListOrderReference` | |
| `ArticleFactory` | `IBOArticleFactory3` | factory method | `list_order_designation()` | `ListOrderDesignation` | |
| `ArticleFactory` | `IBOArticleFactory3` | factory method | `list_order_famille()` | `ListOrderFamille` | |
| `ArticleFactory` | `IBOArticleFactory3` | factory method | `query_actif_order_reference()` | `QueryActifOrderReference` | |
| `ArticleFactory` | `IBOArticleFactory3` | factory method | `query_mouvemente_order_reference()` | `QueryMouvementeOrderReference` | |
| `ArticleFactory` | `IBOArticleFactory3` | factory method | `query_publie_order_reference()` | `QueryPublieOrderReference` | |
| `ArticleFactory` | `IBOArticleFactory3` | factory method | `query_reference_order_reference()` | `QueryReferenceOrderReference` | |
| `ArticleFactory` | `IBOArticleFactory3` | factory method | `query_famille()` | `QueryFamille` | |
| `Depot` | `IBODepot3` | field | `de_code` | `DE_Code` | Str, R/W |
| `Depot` | `IBODepot3` | field | `de_intitule` | `DE_Intitule` | Str, R/W |
| `Depot` | `IBODepot3` | field | `de_contact` | `DE_Contact` | Str, R/W |
| `Depot` | `IBODepot3` | field | `de_exclure` | `DE_Exclure` | Bool, R/W |
| `Depot` | `IBODepot3` | field | `compteur` | `Compteur` | Int, R |
| `Depot` | `IBODepot3` | field | `adresse` | `Adresse` | Ref, R/W |
| `Depot` | `IBODepot3` | field | `telecom` | `Telecom` | Ref, R/W |
| `DepotFactory` | `IBODepotFactory2` | factory method | `exists()` | `ExistIntitule` | |
| `DepotFactory` | `IBODepotFactory2` | factory method | `read()` | `ReadIntitule` | |
| `DepotFactory` | `IBODepotFactory2` | factory method | `exists_compteur()` | `ExistCompteur` | |
| `DepotFactory` | `IBODepotFactory2` | factory method | `read_compteur()` | `ReadCompteur` | |
| `Family` | `IBOFamille3` | field | `fa_codefamille` | `FA_CodeFamille` | Str, R/W |
| `Family` | `IBOFamille3` | field | `fa_intitule` | `FA_Intitule` | Str, R/W |
| `Family` | `IBOFamille3` | field | `fa_type` | `FA_Type` | Enum, R/W |
| `Family` | `IBOFamille3` | field | `fa_nature` | `FA_Nature` | Enum, R/W |
| `Family` | `IBOFamille3` | field | `fa_suivistock` | `FA_SuiviStock` | Enum, R/W |
| `Family` | `IBOFamille3` | field | `fa_unitepoids` | `FA_UnitePoids` | Enum, R/W |
| `Family` | `IBOFamille3` | field | `fa_codefiscal` | `FA_CodeFiscal` | Str, R/W |
| `Family` | `IBOFamille3` | field | `fa_pays` | `FA_Pays` | Str, R/W |
| `Family` | `IBOFamille3` | field | `fa_coef` | `FA_Coef` | Float, R/W |
| `Family` | `IBOFamille3` | field | `fa_delai` | `FA_Delai` | Int, R/W |
| `Family` | `IBOFamille3` | field | `fa_garantie` | `FA_Garantie` | Int, R/W |
| `Family` | `IBOFamille3` | field | `fa_nbcolis` | `FA_NbColis` | Int, R/W |
| `Family` | `IBOFamille3` | field | `fa_contremarque` | `FA_Contremarque` | Bool, R/W |
| `Family` | `IBOFamille3` | field | `fa_escompte` | `FA_Escompte` | Bool, R/W |
| `Family` | `IBOFamille3` | field | `fa_factforfait` | `FA_FactForfait` | Bool, R/W |
| `Family` | `IBOFamille3` | field | `fa_factpoids` | `FA_FactPoids` | Bool, R/W |
| `Family` | `IBOFamille3` | field | `fa_fictif` | `FA_Fictif` | Bool, R/W |
| `Family` | `IBOFamille3` | field | `fa_horsstat` | `FA_HorsStat` | Bool, R/W |
| `Family` | `IBOFamille3` | field | `fa_notimp` | `FA_NotImp` | Bool, R/W |
| `Family` | `IBOFamille3` | field | `fa_publie` | `FA_Publie` | Bool, R/W |
| `Family` | `IBOFamille3` | field | `fa_soustraitance` | `FA_SousTraitance` | Bool, R/W |
| `Family` | `IBOFamille3` | field | `fa_vtedebit` | `FA_VteDebit` | Bool, R/W |
| `Family` | `IBOFamille3` | field | `famillecentral` | `FamilleCentral` | Ref, R/W |
| `Family` | `IBOFamille3` | object method | `fa_stat()` | `FA_Stat` | |
| `FamilyFactory` | `IBOFamilleFactory2` | factory method | `exists()` | `ExistCode` | |
| `FamilyFactory` | `IBOFamilleFactory2` | factory method | `read()` | `ReadCode` | |
