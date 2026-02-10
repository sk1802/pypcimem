# SPDX-License-Identifier: GPL-2.0
# Copyright (C) 2026 Sumit Kumar

"""
PyPCIMem - Python library and CLI tool for PCI device memory access.

A safe, Pythonic alternative to the C pcimem utility with additional features.

Example usage as a library:
    >>> from pypcimem import PCIMemory, AccessType
    >>> with PCIMemory('/sys/bus/pci/devices/0000:00:1f.3/resource0') as pci:
    ...     value = pci.read(0x100, AccessType.WORD)
    ...     pci.write(0x100, 0xDEADBEEF, AccessType.WORD)

Example usage as CLI:
    $ python -m pypcimem /sys/bus/pci/devices/0000:00:1f.3/resource0 0x100 w
    $ python -m pypcimem --scan
"""

__version__ = '0.1.0'
__author__ = 'Sumit Kumar'
__author_email__ = 'sumitkumar.sk.tech@gmail.com'
__license__ = 'GPL-2.0'

from .core import (
    PCIMemory,
    AccessType,
    PCIMemoryError,
    PCIMemoryAccessError,
    PCIMemoryValidationError,
    PCIMemoryScanner,
)

from .cli import main

__all__ = [
    'PCIMemory',
    'AccessType',
    'PCIMemoryError',
    'PCIMemoryAccessError',
    'PCIMemoryValidationError',
    'PCIMemoryScanner',
    'main',
]
