# Data types and VARIANT conversion

COM passes values as `VARIANT`s. pywin32 does the marshalling; sage100 adds a
strict policy so that ambiguous or lossy conversions fail loudly.

## Python → COM

| Python value | Sent as | Rule |
|---|---|---|
| `bool` | `VT_BOOL` | checked before `int` |
| `int`, `IntEnum` | `VT_I4` | must fit in a signed 32-bit integer |
| `float` | `VT_R8` | NaN and infinities are rejected |
| `decimal.Decimal` | `VT_CY` (currency) | at most 4 decimal places, within CY range |
| `str` | `VT_BSTR` | |
| `datetime.datetime` | `VT_DATE` | must be naive (Sage dates are local wall-clock) |
| `datetime.date` | `VT_DATE` | midnight |
| `sage100.NOTHING` | null `VT_DISPATCH` | VB `Nothing` for optional object arguments |
| wrapped Sage object / `ComDispatch` | `VT_DISPATCH` | |
| `None` | **rejected** | ambiguous between `Nothing`, `Null` and `Empty` |

Errors name the argument (`argument 1 of QueryTiers`) but never include its
value, which may be confidential.

## COM → Python

| VARIANT | Python |
|---|---|
| `VT_EMPTY`, `VT_NULL` | `None` (pywin32 does not distinguish them) |
| `VT_BOOL` | `bool` |
| integer types | `int` |
| `VT_R4`, `VT_R8` | `float` |
| `VT_CY`, `VT_DECIMAL` | `decimal.Decimal` |
| `VT_BSTR` | `str` |
| `VT_DATE` | naive `datetime.datetime` (pywin32's UTC tag is removed without shifting) |
| `VT_DISPATCH` | raw reference, wrapped by the caller |
| arrays | `tuple` |
| anything else | `SageConversionError` |

## Points to verify on a real installation

* How Sage represents "no date". COM's day zero is `1899-12-30`
  (`sage100.com.COM_ZERO_DATE`); typed date fields in Phase 3 will map it to
  `None` once confirmed.
* Which amounts Sage returns as `VT_CY` versus `VT_R8`.
* That Sage enumerations (`DocumentType`, `TiersType`…) accept `VT_I4`.

These are tracked as contract tests and in the
[compatibility matrix](../compatibility.md).
