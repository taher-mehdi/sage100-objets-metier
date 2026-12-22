# sage100

**A Python SDK for Sage 100 (France) Objets Métiers**, the Windows COM API of
Sage 100 Comptabilité and Gestion commerciale.

- **Diagnostics**: `python -m sage100 doctor` tells you whether this Python can
  load Sage's COM components and why not (bitness, registration).
- **Connections**: `open_accounting()` and `open_commercial()` follow the
  opening sequences documented by Sage and close deterministically.
- **A safe COM layer**: thread-affinity checks, explicit value conversion,
  and exceptions that carry the HRESULT, the Sage error code and a hint.

```python
from sage100 import Credentials, open_accounting

with open_accounting(r"C:\Sage\Data\BIJOU.mae", credentials=Credentials.from_env()) as cpta:
    print(cpta.loggable.user_name, cpta.loggable.is_administrator)
```

## Where to go next

- [Installation](getting-started/installation.md) — Windows, 32-bit Python, pywin32
- [First connection](getting-started/first-connection.md)
- [COM threading and lifecycle](guides/com-threading.md)
- [Errors and diagnostics](guides/errors.md)
- [Architecture and audit](architecture/source-audit.md)
