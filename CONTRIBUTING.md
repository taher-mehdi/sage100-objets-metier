# Contributing to PySage100 (`sage100`)

Thank you for helping. Bug reports, compatibility reports, documentation and
code are all welcome. The single most valuable contribution right now needs no
code: **run the integration tests against a Sage 100 test company and report
the results** (see [Compatibility reports](#compatibility-reports)).

PySage100 is an independent community project. It is not developed, endorsed
or supported by Sage. Please read the [Code of Conduct](CODE_OF_CONDUCT.md).

## Ground rules

- **Never commit Sage material.** No Sage DLLs, installers, licence keys,
  company files (`.mae`, `.gcm`, …) or excerpts of the proprietary Objets
  Métiers reference. Use your own licensed copy locally.
- **Never commit credentials or customer data.** Configuration comes from
  environment variables; redact logs and `doctor` reports before sharing.
- **Do not invent API.** Every wrapped member must exist in the Sage reference
  and keep its Sage name in the field descriptor or call.
- **Keep wrappers read-only** until write support is designed (see the
  roadmap).

## Development setup

Most of the code is pure Python and can be developed on Linux, macOS or
Windows. COM work and integration tests need Windows with a **32-bit**
CPython 3.11+, because `Objets100c.dll` is a 32-bit in-process COM server.

```bash
git clone https://github.com/taher-mehdi/sage100-objets-metier
cd sage100-objets-metier
python -m venv .venv && . .venv/bin/activate      # Windows: .venv\Scripts\activate
python -m pip install -e . pytest pytest-cov ruff mypy pre-commit
pre-commit install
```

On Windows, also install `pywin32` (the contract tests use it).

> The editable install and the ruff, mypy and pytest settings rely on
> `pyproject.toml`, and `pre-commit install` needs `.pre-commit-config.yaml`.
> If either file is missing from your checkout, it has not been published
> yet; please open an issue rather than guessing the configuration.

## Checks

```bash
ruff check . && ruff format --check .
mypy
pytest                                              # unit + contract tests
pytest tests/integration -m integration -rs         # real Sage, test company only
```

| Layer | Location | Needs |
|---|---|---|
| Unit | `tests/unit` | nothing (fake COM backend in `tests/fakes.py`) |
| Contract | `tests/contract` | Windows + pywin32 |
| Integration | `tests/integration` | Windows, 32-bit Python, Sage, a **test** company |

Integration tests are skipped unless `SAGE100_TEST_MAE` is set
(`SAGE100_TEST_GCM`, `SAGE100_TEST_USER` and `SAGE100_TEST_PASSWORD` are
optional). Tests that modify data also need `SAGE100_TEST_ALLOW_WRITES=1`.
**Never point these variables at a production company.**

## Compatibility reports

1. Run `python -m sage100 doctor --json` on the machine with Sage.
2. Run `pytest tests/integration -m integration -rs` against a test company.
3. Open a **Compatibility report** issue with both outputs, your Sage product,
   version and edition (file or SQL Server), Windows version, and Python
   version and architecture. Remove company names and data first.

## Adding a Sage member

1. Find it in your licensed copy of the Sage Objets Métiers reference.
2. Wrap it with its Sage name verbatim and a docstring naming the Sage member:
   properties use a field descriptor (`StrField("CT_Num", "…")`), methods call
   `self._call_as(...)`.
3. Add a unit test using the fake backend and, if you can, an integration test.
4. Update the feature parity document with its verification status.

## Documentation website

The documentation site lives in `website/` (Next.js, TypeScript, Carbon by
Sage, MDX). Content is plain MDX in `website/content/`; the API reference is
generated from this package's source. See `website/README.md`. Every Python
snippet in the docs is executed by `python website/scripts/verify_examples.py`
in CI, so keep examples runnable.

## Pull requests

- One topic per pull request, with tests.
- Describe what changed and how you verified it (unit tests only, or a real
  Sage version).
- Keep the public API typed and documented; docstrings feed the API reference.

## Security

Do not report vulnerabilities in public issues. Use GitHub's private
vulnerability reporting (**Security → Report a vulnerability**) on the
repository, or contact a maintainer privately.
