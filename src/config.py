"""Connection settings: credentials and company location.

Passwords are never included in ``repr()``, ``str()``, log records or error
messages produced by this package.
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass, field

from sage100.exceptions import SageConfigurationError

__all__ = ["CompanyLocation", "Credentials"]


@dataclass(frozen=True, slots=True)
class Credentials:
    """A Sage 100 user name and password.

    Sage databases without access rights accept ``<Administrateur>`` with an
    empty password; in that case credentials may be omitted entirely.

    Example:
        >>> Credentials("<Administrateur>", "secret")
        Credentials(username='<Administrateur>', password=<hidden>)
    """

    username: str | None = None
    password: str | None = field(default=None, repr=False)

    def __repr__(self) -> str:
        password = "<hidden>" if self.password else repr(self.password)
        return f"Credentials(username={self.username!r}, password={password})"

    @classmethod
    def from_env(
        cls, prefix: str = "SAGE100_", environ: Mapping[str, str] | None = None
    ) -> Credentials:
        """Read ``{prefix}USER`` and ``{prefix}PASSWORD`` from the environment.

        Missing variables become ``None``. Prefer this (or a secrets manager)
        over hard-coding passwords in source files.
        """
        env = os.environ if environ is None else environ
        return cls(env.get(f"{prefix}USER"), env.get(f"{prefix}PASSWORD"))


@dataclass(frozen=True, slots=True)
class CompanyLocation:
    """Where a Sage company database lives.

    Either a file ``path`` (``.mae`` for accounting, ``.gcm`` for commercial)
    or an SQL Server ``server`` plus ``database``, which Sage documents as an
    alternative to the file name (``CompanyServer`` / ``CompanyDatabaseName``).
    """

    path: str | None = None
    server: str | None = None
    database: str | None = None

    def __post_init__(self) -> None:
        has_path = bool(self.path and self.path.strip())
        has_sql = bool(self.server and self.database)
        if has_path == has_sql:
            raise SageConfigurationError(
                "Specify either a company file path, or both server and database.",
                operation="CompanyLocation",
            )
        if (self.server or self.database) and not has_sql:
            raise SageConfigurationError(
                "server and database must be given together.", operation="CompanyLocation"
            )

    @classmethod
    def coerce(
        cls,
        path: str | os.PathLike[str] | None,
        server: str | None,
        database: str | None,
    ) -> CompanyLocation:
        """Build a location from the keyword arguments of the ``open_*`` functions."""
        return cls(None if path is None else os.fspath(path), server, database)

    def describe(self) -> str:
        """Short description for messages (no credentials involved)."""
        return self.path if self.path else f"{self.server}/{self.database}"
