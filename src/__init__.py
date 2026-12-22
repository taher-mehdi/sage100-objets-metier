r"""sage100: a Python SDK for Sage 100 (France) Objets Métiers.

This is an independent, community-maintained project. It is not developed,
endorsed or supported by Sage. "Sage" and "Sage 100" are trademarks of their
respective owner.

Quick start (Windows, 32-bit Python, Sage 100 Objets Métiers installed)::

    from sage100 import Credentials, open_accounting

    with open_accounting(r"C:\Sage\Data\BIJOU.mae", credentials=Credentials.from_env()) as cpta:
        print(cpta.loggable.user_name)
"""

import logging as _logging

from sage100._version import __version__
from sage100.client import (
    AccountingApplication,
    CommercialApplication,
    Loggable,
    SageApplication,
    open_accounting,
    open_commercial,
)
from sage100.com.conversion import NOTHING
from sage100.config import CompanyLocation, Credentials
from sage100.discovery import SageInstallation, SageModule, clear_discovery_cache, discover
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

# Library etiquette: never configure logging for the application.
_logging.getLogger(__name__).addHandler(_logging.NullHandler())

__all__ = [
    "NOTHING",
    "AccountingApplication",
    "CommercialApplication",
    "CompanyLocation",
    "Credentials",
    "Loggable",
    "Sage100Error",
    "SageApplication",
    "SageAuthenticationError",
    "SageComError",
    "SageConfigurationError",
    "SageConnectionError",
    "SageConversionError",
    "SageInstallation",
    "SageInstallationError",
    "SageModule",
    "SageObjectError",
    "SageOperationError",
    "SageThreadingError",
    "__version__",
    "clear_discovery_cache",
    "discover",
    "open_accounting",
    "open_commercial",
]
