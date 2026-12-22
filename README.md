# sage100-objets-metier

**A Python SDK for Sage 100 (France) Objets Métiers**, providing a clean,
typed and developer-friendly interface to Sage 100's Windows COM API
(Comptabilité and Gestion commerciale).

![Python](https://img.shields.io/badge/python-3.11%2B%20(32--bit)-blue)
![Platform](https://img.shields.io/badge/platform-Windows-lightgrey)
![License](https://img.shields.io/badge/license-MIT-green)
![Status](https://img.shields.io/badge/status-pre--alpha-orange)


## Why

Sage 100 Objets Métiers is powerful but unforgiving from Python: 32-bit-only
COM, single-threaded apartments, VARIANT pitfalls and error messages that do
not say what went wrong. This SDK handles those details once, explicitly and
testably, so integrations can focus on business logic.

## Installation

Requirements: Windows, **32-bit** CPython 3.11+, and the Sage 100 Objets
Métiers runtime registered on the machine (Sage documents `Objets100c.dll` as
a 32-bit library, so 64-bit Python cannot load it).

Not on PyPI yet. Install from source:

```bat
git clone https://github.com/taher-mehdi/sage100-objets-metier
cd sage100-objets-metier
py -3.12-32 -m venv .venv
.venv\Scripts\activate
python -m pip install -e .
python -m sage100 doctor
```

`doctor` reports whether this Python can load Sage's COM classes and why not.

## Usage

Illustrative — the calls follow Sage's documented opening sequence and are
covered by unit tests with a simulated COM server, pending verification on a
real installation:

```python
from sage100 import Credentials, open_accounting, open_commercial

# Accounting company (.mae); credentials from SAGE100_USER / SAGE100_PASSWORD
with open_accounting(r"C:\Sage\Data\BIJOU.mae", credentials=Credentials.from_env()) as cpta:
    carat = cpta.customers.read("CARAT")
    print(carat.ct_intitule, carat.ct_type, carat.solde())
    for journal in cpta.journals.list():
        print(journal.jo_num, journal.jo_intitule)

# Commercial company (.gcm) opened together with its accounting company
with open_commercial(
    r"C:\Sage\Data\BIJOU.gcm",
    accounting_path=r"C:\Sage\Data\BIJOU.mae",
    credentials=Credentials.from_env(),
) as cial:
    article = cial.articles.read("BAAR01")
    print(article.ar_design, article.stock_reel())
```

## Features

| Feature | Status |
|---|---|
| Discovery of Sage COM classes, 32/64-bit diagnosis (`python -m sage100 doctor`) | ✅ unit-tested |
| Open/close accounting and commercial companies (file or SQL), credentials kept out of logs | 🧪 awaiting Sage verification |
| COM layer: STA management, thread-affinity checks, explicit VARIANT conversion, HRESULT-based exceptions | ✅ unit-tested, 🧪 pywin32 contract tests in Windows CI |
| Read-only business objects: journals, general accounts, third parties, customers, suppliers, currencies, taxes, articles, families, depots | 🧪 implemented from the Sage reference, unit-tested, awaiting Sage verification |
| Sage enumerations resolved by name from the installed type library | ✅ unit-tested, 🧪 contract test in Windows CI |
| Low-level access to any Sage member (`.raw`) | 🧪 unverified by design |
| Writes, accounting entries (`IPMEncoder`), documents | 📋 planned |

## Compatibility

| | Supported |
|---|---|
| Windows | yes (only platform with the COM API) |
| Python | 3.11, 3.12, 3.13 — **32-bit (x86)** for Sage |
| Sage 100 versions | to be established; see the [compatibility matrix](docs/compatibility.md) |

## Documentation

* [Installation](docs/getting-started/installation.md) and
  [first connection](docs/getting-started/first-connection.md)
* [COM threading and lifecycle](docs/guides/com-threading.md),
  [data types](docs/guides/variant-conversion.md),
  [errors and diagnostics](docs/guides/errors.md)
* [Troubleshooting COM registration](docs/troubleshooting/com-registration.md)
* [Source audit](docs/architecture/source-audit.md),
  [feature parity](docs/architecture/feature-parity.md),
  [migration plan](docs/architecture/migration-plan.md)

Build the site locally with `mkdocs serve`.

## Testing

```bash
pytest                       # unit tests: no Windows or Sage needed
pytest tests/integration -m integration -rs   # real Sage, test company only
```

Integration tests run only when `SAGE100_TEST_MAE` points to a **test**
company, and tests that modify data also need `SAGE100_TEST_ALLOW_WRITES=1`.
Details in [the development guide](docs/contributing/development.md).

## Contributing

Bug reports, compatibility reports from your Sage version, documentation and
code are all welcome. Read [CONTRIBUTING.md](CONTRIBUTING.md) first; the most
valuable contribution right now is running the integration tests against a
Sage test company and reporting the results.

## License and disclaimer

MIT — see [LICENSE](LICENSE).

This is an independent, community-maintained project by Mehdi Taher and
contributors, published under the n1erp organisation. It is **not developed,
endorsed or supported by Sage**. "Sage", "Sage 100" and related names are
trademarks of The Sage Group plc or its licensors. It targets the French
*Sage 100 / 100c / 100cloud* products, not the US *Sage 100 ERP*.
