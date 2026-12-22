# COM registration troubleshooting

Start with:

```bat
python -m sage100 doctor
```

## "Class not registered" (`REGDB_E_CLASSNOTREG`) although Sage is installed

Almost always a **bitness mismatch**: Sage's `Objets100c.dll` is 32-bit and
your Python is 64-bit. `doctor` then shows the registration in the
`32-bit` view with `not loadable from this Python`.

Fix: install and use a 32-bit Python (`py -3.12-32`).

## No registration found at all

* The Objets Métiers **runtime** (or SDK) is not installed on this machine.
  Sage distributes it separately from the client applications; the
  reference states that the DLL installed by the developer kit must not be
  redistributed and that client machines need the user runtime.
* The DLL was copied but not registered. Register it from an elevated
  command prompt with the **32-bit** `regsvr32`:

  ```bat
  %WINDIR%\SysWOW64\regsvr32.exe "C:\Program Files (x86)\Common Files\Sage\Objets métiers\Objets100c.dll"
  ```

  (The path may differ by version; `doctor --exhaustive` lists what exists.)
* Side-by-side (registration-free) deployment: pass the CLSID explicitly with
  `open_accounting(..., clsid="{...}")` and make sure the activation context
  is set up as Sage documents.

## Registered, right bitness, still failing

* `CO_E_CLASSSTRING`: the CLSID or ProgID passed with `clsid=` is malformed.
* Access denied: the Windows user cannot read the registry keys or the DLL.
* After installing or re-registering, call `sage100.clear_discovery_cache()`
  or restart Python.

## Opening a company fails

`SageConnectionError` carries Sage's own message. Common causes: wrong path or
extension (`.mae` for accounting, `.gcm` for commercial), company locked by an
exclusive operation, wrong user or password, database version newer or older
than the installed runtime.
