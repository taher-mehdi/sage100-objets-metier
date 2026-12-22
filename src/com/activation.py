"""Creation of top-level Sage COM objects."""

from __future__ import annotations

import logging

from sage100.com.dispatch import ComDispatch
from sage100.com.hresult import translate
from sage100.com.lifecycle import ComScope
from sage100.exceptions import SageConfigurationError

__all__ = ["create_object"]

logger = logging.getLogger("sage100.com")


def create_object(clsid_or_progid: str, scope: ComScope, *, label: str) -> ComDispatch:
    """Instantiate a COM class and wrap it in ``scope``.

    Args:
        clsid_or_progid: A CLSID (with or without braces) or a ProgID such as
            ``"Objets100c.Cpta.Stream.1"``.
        scope: Scope that will own the new object; must be checked on the
            calling thread.
        label: Interface label for error messages.

    Raises:
        SageConfigurationError: ``clsid_or_progid`` is empty.
        SageInstallationError: The class is not registered or cannot be loaded.
        SageComError: Any other activation failure.
    """
    target = clsid_or_progid.strip()
    if not target:
        raise SageConfigurationError("A CLSID or ProgID is required.")
    if _looks_like_bare_guid(target):
        target = "{" + target + "}"
    scope.check(f"create {label}")
    backend = scope.backend
    logger.debug("Creating COM object %s (%s)", label, target)
    try:
        raw = backend.create_instance(target)
    except Exception as exc:
        info = backend.error_info(exc)
        if info is None:
            raise
        raise translate(info, operation=f"CoCreateInstance({target})") from exc
    return ComDispatch(raw, scope, label)


def _looks_like_bare_guid(value: str) -> bool:
    parts = value.split("-")
    return [len(p) for p in parts] == [8, 4, 4, 4, 12] and all(
        c in "0123456789abcdefABCDEF" for c in "".join(parts)
    )
