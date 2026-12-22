from __future__ import annotations

import pytest

from sage100.com.hresult import (
    CO_E_CLASSSTRING,
    DISP_E_BADPARAMCOUNT,
    DISP_E_EXCEPTION,
    DISP_E_MEMBERNOTFOUND,
    DISP_E_TYPEMISMATCH,
    DISP_E_UNKNOWNNAME,
    E_ACCESSDENIED,
    REGDB_E_CLASSNOTREG,
    RPC_E_WRONG_THREAD,
    ComErrorInfo,
    to_signed,
    translate,
)
from sage100.exceptions import (
    Sage100Error,
    SageAuthenticationError,
    SageComError,
    SageConfigurationError,
    SageConnectionError,
    SageConversionError,
    SageInstallationError,
    SageObjectError,
    SageOperationError,
    SageThreadingError,
)


def test_hierarchy() -> None:
    assert issubclass(SageAuthenticationError, SageConnectionError)
    for com_cls in (SageThreadingError, SageObjectError, SageOperationError):
        assert issubclass(com_cls, SageComError)
    for cls in (
        SageComError,
        SageConnectionError,
        SageInstallationError,
        SageConfigurationError,
        SageConversionError,
    ):
        assert issubclass(cls, Sage100Error)
    assert issubclass(SageConfigurationError, ValueError)
    assert issubclass(SageConversionError, TypeError)


def test_str_includes_operation_hresult_and_hint() -> None:
    err = SageComError(
        "boom", hresult=DISP_E_TYPEMISMATCH, operation="IFoo.Bar", argument_index=1, hint="fix"
    )
    text = str(err)
    assert "boom" in text
    assert "operation=IFoo.Bar" in text
    assert "hresult=0x80020005" in text
    assert "argument=1" in text
    assert text.endswith("Hint: fix")


def test_to_signed_roundtrip() -> None:
    assert to_signed(0x80020009) == -2147352567
    assert to_signed(-2147352567) == -2147352567
    assert to_signed(0) == 0


def test_sage_business_error_becomes_operation_error() -> None:
    info = ComErrorInfo(
        DISP_E_EXCEPTION, "Exception occurred.", description="Valeur invalide !", scode=0x1234
    )
    err = translate(info, operation="IBODocumentVenteFactory3.CreateType")
    assert isinstance(err, SageOperationError)
    assert err.message == "Valeur invalide !"
    assert err.sage_code == 0x1234
    assert "sage_code=0x00001234" in str(err)


@pytest.mark.parametrize("hr", [DISP_E_UNKNOWNNAME, DISP_E_MEMBERNOTFOUND])
def test_missing_member(hr: int) -> None:
    err = translate(ComErrorInfo(hr, "Unknown name."), operation="IFoo.Nope")
    assert isinstance(err, SageObjectError)
    assert err.operation == "IFoo.Nope"


def test_argument_errors_report_python_position() -> None:
    # COM reports argerr in reversed (rgvarg) order: index 0 = last argument.
    info = ComErrorInfo(DISP_E_TYPEMISMATCH, "Type mismatch.", argerr=0)
    err = translate(info, operation="F.ReadPiece", argument_count=2)
    assert type(err) is SageComError
    assert err.argument_index == 1
    assert "(argument 1)" in err.message


def test_argument_error_without_index() -> None:
    err = translate(ComErrorInfo(DISP_E_BADPARAMCOUNT, "Bad count."), operation="F.X")
    assert type(err) is SageComError
    assert err.argument_index is None


def test_threading_and_installation_and_access() -> None:
    assert isinstance(
        translate(ComErrorInfo(RPC_E_WRONG_THREAD, ""), operation="x"), SageThreadingError
    )
    for hr in (REGDB_E_CLASSNOTREG, CO_E_CLASSSTRING):
        err = translate(ComErrorInfo(hr, "Class not registered"), operation="create")
        assert isinstance(err, SageInstallationError)
        assert err.hint is not None
        assert "32-bit" in err.hint
    denied = translate(ComErrorInfo(E_ACCESSDENIED, "Access is denied."), operation="x")
    assert type(denied) is SageComError
    assert denied.message.startswith("Access denied")


def test_unknown_hresult_keeps_system_message() -> None:
    err = translate(ComErrorInfo(0x80004005, "Unspecified error"), operation="x")
    assert type(err) is SageComError
    assert err.message == "Unspecified error"
    assert err.hresult == to_signed(0x80004005)


def test_description_wins_for_non_argument_errors() -> None:
    err = translate(ComErrorInfo(0x80004005, "E_FAIL", description="Sage says no"), operation="x")
    assert isinstance(err, SageOperationError)
    assert err.message == "Sage says no"
