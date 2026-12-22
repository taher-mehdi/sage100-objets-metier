"""Small non-persistent value objects shared by several Sage interfaces."""

from __future__ import annotations

from sage100.objects.base import ComWrapper
from sage100.objects.fields import StrField

__all__ = ["Address", "Telecom"]


class Address(ComWrapper):
    """Postal address (``IAdresse``)."""

    __sage_interface__ = "IAdresse"
    __slots__ = ()

    adresse = StrField("Adresse", "Street address.", writable=True)
    complement = StrField("Complement", "Address complement.", writable=True)
    code_postal = StrField("CodePostal", "Postal code.", writable=True)
    ville = StrField("Ville", "City.", writable=True)
    code_region = StrField("CodeRegion", "Region code.", writable=True)
    pays = StrField("Pays", "Country.", writable=True)


class Telecom(ComWrapper):
    """Telecommunication details (``ITelecom``)."""

    __sage_interface__ = "ITelecom"
    __slots__ = ()

    telephone = StrField("Telephone", "Telephone.", writable=True)
    telecopie = StrField("Telecopie", "Fax.", writable=True)
    email = StrField("EMail", "E-mail address.", writable=True)
    site = StrField("Site", "Web site.", writable=True)
    portable = StrField("Portable", "Mobile phone.", writable=True)
