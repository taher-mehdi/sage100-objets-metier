# Compatibility matrix

Only combinations backed by a test run are listed as working. Please submit
yours with the *Compatibility report* issue template.

## Python and platform (from CI)

| Platform | Python | Unit tests | pywin32 contract tests |
|---|---|---|---|
| Linux x64 | 3.11, 3.12, 3.13 | CI | n/a (skipped) |
| Windows x86 | 3.11, 3.12, 3.13 | CI | CI (`Scripting.Dictionary`) |
| Windows x64 | 3.12 | CI | CI |

*"CI" means configured in `.github/workflows/ci.yml`; results appear once the
repository is pushed and the workflow has run.*

## Sage installations

| Sage version / edition | Database | Windows | Python | Integration tests | Reported by |
|---|---|---|---|---|---|
| *none yet* | | | | | |

## Member verification

`tests/integration/test_read_model.py` reads every field declared by the
typed wrappers on the test company and fails with the exact list of fields
the installed Sage version rejects. Please attach its output to compatibility
reports; it is how member statuses move from 🧪 to ✅.

## Known constraints

* Sage documents Objets Métiers as a 32-bit library: 64-bit Python cannot
  load it in-process.
* Behaviour observed by the objets_metier_rs author on the Bijou sample
  (Sage 100c, file database) is recorded in the
  [source audit](architecture/source-audit.md#4-evidence-of-runtime-behaviour-in-the-rust-project);
  it has not been reproduced with this SDK yet.
