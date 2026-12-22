"""Detect the CPU architecture of a Windows DLL or EXE from its PE header.

Used to explain the most common Sage COM failure: loading the 32-bit
``Objets100c.dll`` from a 64-bit Python (or the reverse).
"""

from __future__ import annotations

import os
import struct
from enum import StrEnum

__all__ = ["Architecture", "pe_architecture", "python_architecture"]


class Architecture(StrEnum):
    """CPU architecture of a binary or of the running interpreter."""

    X86 = "x86"
    X64 = "x64"
    ARM64 = "arm64"
    UNKNOWN = "unknown"

    @property
    def bits(self) -> int | None:
        """Pointer size in bits, or ``None`` if unknown."""
        return {"x86": 32, "x64": 64, "arm64": 64}.get(self.value)


_MACHINES = {0x014C: Architecture.X86, 0x8664: Architecture.X64, 0xAA64: Architecture.ARM64}


def pe_architecture(path: str | os.PathLike[str]) -> Architecture:
    """Return the architecture recorded in a PE file's COFF header.

    Returns :attr:`Architecture.UNKNOWN` if the file cannot be read or is not a
    valid PE image; this function never raises for I/O or format problems.
    """
    try:
        with open(path, "rb") as fh:
            head = fh.read(4096)
    except OSError:
        return Architecture.UNKNOWN
    return _parse_machine(head)


def _parse_machine(head: bytes) -> Architecture:
    if len(head) < 0x40 or head[:2] != b"MZ":
        return Architecture.UNKNOWN
    (pe_offset,) = struct.unpack_from("<I", head, 0x3C)
    if pe_offset + 6 > len(head) or head[pe_offset : pe_offset + 4] != b"PE\0\0":
        return Architecture.UNKNOWN
    (machine,) = struct.unpack_from("<H", head, pe_offset + 4)
    return _MACHINES.get(machine, Architecture.UNKNOWN)


def python_architecture() -> Architecture:
    """Return the architecture of the running Python interpreter."""
    import platform

    bits = struct.calcsize("P") * 8
    machine = platform.machine().lower()
    if bits == 32:
        return Architecture.X86
    if machine in {"arm64", "aarch64"}:
        return Architecture.ARM64
    return Architecture.X64
