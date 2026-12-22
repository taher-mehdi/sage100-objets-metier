# Testing and local development

## Set up

```bash
git clone https://github.com/taher-mehdi/sage100-objets-metier
cd sage100-objets-metier
python -m venv .venv && . .venv/bin/activate      # Windows: .venv\Scripts\activate
python -m pip install -e . pytest pytest-cov ruff mypy pre-commit "mkdocs-material>=9.5" "mkdocstrings[python]>=0.26"
pre-commit install
```

Most of the code is pure Python and can be developed on Linux or macOS. COM
work needs Windows with a **32-bit** Python.

## Checks

```bash
ruff check . && ruff format --check .
mypy                       # strict, checked against the win32 platform
pytest                     # unit tests (fake COM backend) + Windows contract tests
mkdocs build --strict      # documentation
```

## Test layers

| Layer | Location | Needs | Runs in CI |
|---|---|---|---|
| Unit | `tests/unit` | nothing (fake COM backend in `tests/fakes.py`) | Linux and Windows |
| Contract | `tests/contract` | Windows + pywin32 (uses `Scripting.Dictionary`) | Windows |
| Integration | `tests/integration` | Windows, 32-bit Python, Sage, a **test company** | self-hosted runner, manual |

Integration tests are skipped unless `SAGE100_TEST_MAE` is set:

```bat
set SAGE100_TEST_MAE=C:\Sage\Test\BIJOU.mae
set SAGE100_TEST_GCM=C:\Sage\Test\BIJOU.gcm
set SAGE100_TEST_USER=<Administrateur>
set SAGE100_TEST_PASSWORD=
python -m pytest tests/integration -m integration -rs
```

Tests marked `writes` also need `SAGE100_TEST_ALLOW_WRITES=1`. **Never point
these variables at a production company.**

## Adding a Sage member

1. Find it in the Sage Objets Métiers reference (interface, argument types).
2. Wrap it with its Sage name verbatim and a docstring stating the interface.
3. Add a unit test with the fake backend and, if you can, an integration test.
4. Update `docs/architecture/feature-parity.md` with its verification status.

## Regenerating the parity inventory

```bash
python scripts/parity_inventory.py ../objets_metier_rs/src "path/to/Sage reference.md"
```

The Sage reference is proprietary: use your own licensed copy and never commit it.
