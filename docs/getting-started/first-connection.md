# First connection

!!! note "Status"
    These sequences follow the Sage 100 Objets Métiers reference. They are
    unit-tested against a simulated COM server but **not yet verified on a
    real installation**; please report results with the
    *Compatibility report* issue template.

Use a **test company** for experiments. The Bijou sample company shipped with
Sage is ideal.

## Accounting (`.mae`)

```python
from sage100 import Credentials, open_accounting

credentials = Credentials.from_env()  # SAGE100_USER / SAGE100_PASSWORD

with open_accounting(r"C:\Sage\Data\BIJOU.mae", credentials=credentials) as cpta:
    print("Open:", cpta.is_open)
    print("User:", cpta.loggable.user_name)
# closed here, COM released, apartment left
```

What happens, in Sage terms:

1. a `BSCPTAApplication100c` object is created (CLSID found by discovery);
2. `Name` is set to the file path;
3. if credentials are given, `UserName`/`UserPwd` are set on `IBILoggable`;
4. `Open()` is called and `IsOpen` checked.

Databases without access rights accept `<Administrateur>` with an empty
password; you can then omit `credentials`.

### SQL editions

Sage documents `CompanyServer` and `CompanyDatabaseName` as an alternative to
the file name:

```python
with open_accounting(server=r"SRV\SAGE100", database="BIJOU") as cpta:
    ...
```

## Commercial (`.gcm`) with its accounting company

```python
from sage100 import Credentials, open_commercial

with open_commercial(
    r"C:\Sage\Data\BIJOU.gcm",
    accounting_path=r"C:\Sage\Data\BIJOU.mae",
    credentials=Credentials.from_env(),
) as cial:
    print(cial.is_open, cial.accounting.is_open)
```

Following Sage's reference, the accounting object is configured but not
opened; it is assigned to `CptaApplication` and opening the commercial
company opens both. Closing the commercial application closes both, so
`cial.accounting.close()` is refused.

## Credentials and secrets

* `Credentials` never shows the password in `repr()` or logs.
* Read secrets from the environment or a secrets manager; never commit them.
* Debug logs (`logging.getLogger("sage100")`) record COM member names and
  argument *types*, never values.

## Reading data

Once open, factories give typed, read-only access to business objects:

```python
with open_accounting(r"C:\Sage\Data\BIJOU.mae") as cpta:
    if cpta.customers.exists("CARAT"):
        carat = cpta.customers.read("CARAT")
        print(carat.ct_intitule, carat.solde())
```

See [factories, objects and collections](../guides/object-model.md),
[accounting](../guides/accounting.md) and [commercial](../guides/commercial.md).
