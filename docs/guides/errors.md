# Errors and diagnostics

## Exception hierarchy

```text
Sage100Error
├── SageConfigurationError   invalid arguments or settings (also a ValueError)
├── SageConversionError      value cannot be converted to/from COM (also a TypeError)
├── SageInstallationError    Sage COM components missing, unregistered or wrong bitness
├── SageConnectionError      opening/closing a company, or using a closed one
│   └── SageAuthenticationError
└── SageComError             a COM call failed (carries the HRESULT)
    ├── SageThreadingError   wrong thread or apartment
    ├── SageObjectError      member/interface not available
    └── SageOperationError   Sage rejected the operation (business message)
```

Every exception has `message`, `operation` (e.g. `IBOClientFactory3.ReadNumero`)
and an optional `hint`. COM errors also carry `hresult`, `sage_code`
(`EXCEPINFO.scode`), `source` and `argument_index` (0-based, in Python order).

```python
from sage100 import SageOperationError, open_accounting

try:
    ...
except SageOperationError as exc:
    print(exc.message)  # Sage's own text, e.g. "Valeur invalide !"
    print(hex(exc.hresult & 0xFFFFFFFF), exc.operation)
```

## How COM failures are classified

| HRESULT | Exception |
|---|---|
| `DISP_E_EXCEPTION` (Sage error with description) | `SageOperationError` |
| `DISP_E_UNKNOWNNAME`, `DISP_E_MEMBERNOTFOUND`, `E_NOINTERFACE` | `SageObjectError` |
| `DISP_E_TYPEMISMATCH`, `DISP_E_BADPARAMCOUNT`, `DISP_E_PARAMNOTOPTIONAL` | `SageComError` with `argument_index` |
| `RPC_E_WRONG_THREAD`, `CO_E_NOTINITIALIZED`, `RPC_E_CHANGED_MODE` | `SageThreadingError` |
| `REGDB_E_CLASSNOTREG`, `CO_E_CLASSSTRING`, `CLASS_E_CLASSNOTAVAILABLE` | `SageInstallationError` |
| anything else | `SageComError` |

Failures of `Open()` are re-raised as `SageConnectionError` with Sage's
message. `SageAuthenticationError` is reserved: the codes Sage uses for bad
credentials are not documented and will be mapped once recorded from real
runs (the integration test `test_wrong_password_is_rejected` collects them).

## Logging

The package logs to `logging.getLogger("sage100")` and its children
(`sage100.com`, `sage100.discovery`) and never configures handlers. To see
COM calls:

```python
import logging

logging.basicConfig(level=logging.DEBUG)
```

Debug records contain member names and argument types only. Passwords and
values are never logged.

## Diagnostics CLI

```bat
python -m sage100 doctor
python -m sage100 doctor --json        # attach to bug reports
python -m sage100 doctor --exhaustive  # also scan versioned ProgIDs (slow)
```
