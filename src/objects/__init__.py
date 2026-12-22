"""Generic Sage object model: fields, persistent objects, collections, factories.

This package knows Sage's generic interfaces (``IBIPersistObject``,
``IBITypeObjectFactory``, ``IBICollection``) but no business specifics; those
live in :mod:`sage100.modules`.
"""

from sage100.objects.base import ComWrapper, PersistentObject
from sage100.objects.collection import SageCollection
from sage100.objects.factory import Factory
from sage100.objects.fields import (
    BoolField,
    DateField,
    EnumField,
    Field,
    FloatField,
    IntField,
    RefField,
    StrField,
)
from sage100.objects.values import Address, Telecom

__all__ = [
    "Address",
    "BoolField",
    "ComWrapper",
    "DateField",
    "EnumField",
    "Factory",
    "Field",
    "FloatField",
    "IntField",
    "PersistentObject",
    "RefField",
    "SageCollection",
    "StrField",
    "Telecom",
]
