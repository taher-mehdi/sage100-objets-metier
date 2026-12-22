# Installation

## Requirements

| Component | Requirement |
|---|---|
| Operating system | Windows (the Objets Métiers COM API only exists on Windows) |
| Python | CPython **3.11 or newer, 32-bit (x86)** |
| pywin32 | 306 or newer (installed automatically on Windows) |
| Sage | Sage 100 Objets Métiers runtime or SDK, registered on the machine |

!!! important "Why 32-bit Python?"
    Sage documents `Objets100c.dll` as a 32-bit ActiveX library. A 64-bit
    process cannot load a 32-bit in-process COM server, and Windows reports
    this as *"Class not registered"* even though Sage is installed. Use the
    32-bit Python build. `python -m sage100 doctor` detects the mismatch.

## Install 32-bit Python

Download the **Windows installer (32-bit)** from python.org, or with the
Python launcher installed, check what you have:

```bat
py --list
py -3.12-32 -c "import struct; print(struct.calcsize('P') * 8)"
```

The second command must print `32`.

## Install the package

The package is not published on PyPI yet. Until then, install from a clone:

```bat
git clone https://github.com/taher-mehdi/sage100-objets-metier
cd sage100-objets-metier
py -3.12-32 -m venv .venv
.venv\Scripts\activate
python -m pip install -e .
```

Once published it will be `python -m pip install sage100-objets-metier` (name
subject to confirmation).

## Check the installation

```bat
python -m sage100 doctor
```

A healthy report lists both modules with `-> OK`:

```text
[accounting] Objets100c.Cpta.Stream -> {…} (native view)
    inproc server: C:\Program Files (x86)\Common Files\Sage\Objets métiers\Objets100c.dll [x86]
    threading model: Apartment  ->  OK
```

If it does not, see [COM registration troubleshooting](../troubleshooting/com-registration.md).
