# SPDX-License-Identifier: GPL-2.0
# Copyright (C) 2026 Sumit Kumar

"""
Core PCI memory access library.

Provides safe read/write operations to PCI memory regions via sysfs.
"""

import os
import struct
import mmap
import logging
from typing import Union, Optional, List, Tuple
from enum import Enum
from pathlib import Path

logger = logging.getLogger(__name__)


class AccessType(Enum):
    """Data access width types."""
    BYTE = ('b', 1, 'B')          # unsigned char
    HALFWORD = ('h', 2, 'H')      # unsigned short
    WORD = ('w', 4, 'I')          # unsigned int
    DWORD = ('d', 8, 'Q')         # unsigned long long

    def __init__(self, symbol: str, width: int, fmt: str):
        self.symbol = symbol
        self.width = width
        self.fmt = fmt

    @classmethod
    def from_symbol(cls, symbol: str) -> 'AccessType':
        """Create AccessType from single character symbol."""
        symbol = symbol.lower()
        for member in cls:
            if member.symbol == symbol:
                return member
        raise ValueError(f"Invalid access type '{symbol}'. Must be b, h, w, or d.")


class PCIMemoryError(Exception):
    """Base exception for PCI memory operations."""
    pass


class PCIMemoryAccessError(PCIMemoryError):
    """Raised when PCI memory access fails."""
    pass


class PCIMemoryValidationError(PCIMemoryError):
    """Raised when validation fails."""
    pass


class PCIMemory:
    """
    Provides safe read/write access to PCI device memory.
    
    This class handles mapping PCI device resources from sysfs and provides
    type-safe read/write operations with validation.
    
    Example:
        >>> pci = PCIMemory('/sys/bus/pci/devices/0000:00:1f.3/resource0')
        >>> value = pci.read(0x100, AccessType.WORD)
        >>> pci.write(0x100, 0xDEADBEEF, AccessType.WORD)
        >>> pci.close()
    """

    def __init__(self, resource_path: Union[str, Path], map_size: int = 4096,
                 read_only: bool = False):
        """
        Initialize PCI memory access.

        Args:
            resource_path: Path to PCI resource file (e.g., from sysfs)
            map_size: Initial memory map size in bytes
            read_only: If True, only allow read operations

        Raises:
            PCIMemoryValidationError: If resource_path is invalid
            PCIMemoryAccessError: If unable to open resource
        """
        self.resource_path = Path(resource_path)
        self.map_size = map_size
        self.read_only = read_only
        self.fd = None
        self.map_base = None
        self._mmap_obj = None
        self._page_size = os.sysconf('SC_PAGE_SIZE')

        self._validate_and_open()

    def _validate_and_open(self):
        """Validate resource path and open file descriptor."""
        if not self.resource_path.exists():
            raise PCIMemoryValidationError(
                f"Resource path does not exist: {self.resource_path}")

        if not os.access(self.resource_path, os.R_OK):
            raise PCIMemoryValidationError(
                f"No read permission for: {self.resource_path}")

        if not self.read_only and not os.access(self.resource_path, os.W_OK):
            logger.warning(f"No write permission for: {self.resource_path}")
            self.read_only = True

        try:
            flags = os.O_RDONLY if self.read_only else os.O_RDWR
            # O_SYNC equivalent for Python: we'll flush after writes
            self.fd = os.open(str(self.resource_path), flags)
            logger.info(f"Opened resource: {self.resource_path}")
        except OSError as e:
            raise PCIMemoryAccessError(
                f"Failed to open {self.resource_path}: {e}") from e

    def _create_mmap(self, offset: int, size: int):
        """Create or resize memory map as needed."""
        # Calculate aligned base offset
        target_base = offset & ~(self._page_size - 1)
        required_size = offset + size - target_base

        if required_size > self.map_size:
            self.map_size = required_size + self._page_size

        try:
            if self._mmap_obj is not None:
                self._mmap_obj.close()

            prot = mmap.PROT_READ
            flags = mmap.MAP_SHARED
            if not self.read_only:
                prot |= mmap.PROT_WRITE

            self._mmap_obj = mmap.mmap(self.fd, self.map_size, prot, flags,
                                       offset=target_base)
            self.map_base = target_base
            logger.debug(f"Created mmap at offset {target_base:#x}, size {self.map_size}")

        except (OSError, OverflowError) as e:
            raise PCIMemoryAccessError(
                f"Failed to create memory map: {e}") from e

    def read(self, offset: int, access_type: AccessType,
             count: int = 1) -> Union[int, List[int]]:
        """
        Read from PCI memory.

        Args:
            offset: Memory offset to read from
            access_type: Data width (BYTE, HALFWORD, WORD, DWORD)
            count: Number of items to read (default: 1)

        Returns:
            Single value if count=1, otherwise list of values

        Raises:
            PCIMemoryValidationError: If parameters are invalid
            PCIMemoryAccessError: If read operation fails
        """
        if offset < 0:
            raise PCIMemoryValidationError(f"Invalid offset: {offset}")

        if count < 1:
            raise PCIMemoryValidationError(f"Count must be >= 1, got {count}")

        size = access_type.width * count
        self._create_mmap(offset, size)

        try:
            results = []
            for i in range(count):
                virt_offset = offset + i * access_type.width - self.map_base
                
                if virt_offset < 0 or virt_offset + access_type.width > self.map_size:
                    raise PCIMemoryAccessError(
                        f"Read offset {virt_offset} out of mapped range")

                self._mmap_obj.seek(virt_offset)
                data = self._mmap_obj.read(access_type.width)

                if len(data) < access_type.width:
                    raise PCIMemoryAccessError(
                        f"Incomplete read at offset {offset + i * access_type.width:#x}")

                value = struct.unpack('<' + access_type.fmt, data)[0]
                results.append(value)

            logger.debug(f"Read {count} x {access_type.symbol} from offset {offset:#x}")
            return results[0] if count == 1 else results

        except struct.error as e:
            raise PCIMemoryAccessError(f"Failed to unpack data: {e}") from e

    def write(self, offset: int, value: Union[int, List[int]],
              access_type: AccessType) -> None:
        """
        Write to PCI memory.

        Args:
            offset: Memory offset to write to
            value: Value(s) to write
            access_type: Data width (BYTE, HALFWORD, WORD, DWORD)

        Raises:
            PCIMemoryValidationError: If parameters are invalid or read-only
            PCIMemoryAccessError: If write operation fails
        """
        if self.read_only:
            raise PCIMemoryValidationError(
                "Cannot write: resource opened in read-only mode")

        if offset < 0:
            raise PCIMemoryValidationError(f"Invalid offset: {offset}")

        # Handle both single values and lists
        if isinstance(value, int):
            values = [value]
        else:
            values = list(value)

        size = access_type.width * len(values)
        self._create_mmap(offset, size)

        try:
            for i, val in enumerate(values):
                virt_offset = offset + i * access_type.width - self.map_base

                if virt_offset < 0 or virt_offset + access_type.width > self.map_size:
                    raise PCIMemoryAccessError(
                        f"Write offset {virt_offset} out of mapped range")

                # Validate value fits in data type
                max_val = (1 << (access_type.width * 8)) - 1
                if val < 0 or val > max_val:
                    raise PCIMemoryValidationError(
                        f"Value {val:#x} exceeds {access_type.symbol}-width max {max_val:#x}")

                data = struct.pack('<' + access_type.fmt, val)
                self._mmap_obj.seek(virt_offset)
                self._mmap_obj.write(data)

            # Flush to ensure data is written
            if self._mmap_obj:
                self._mmap_obj.flush()

            logger.debug(f"Wrote {len(values)} x {access_type.symbol} to offset {offset:#x}")

        except struct.error as e:
            raise PCIMemoryAccessError(f"Failed to pack data: {e}") from e

    def read_until_change(self, offset: int, access_type: AccessType,
                          max_iterations: int = 1000) -> List[Tuple[int, int]]:
        """
        Read repeatedly until value changes (useful for status registers).

        Args:
            offset: Memory offset to read from
            access_type: Data width
            max_iterations: Maximum number of reads

        Returns:
            List of (iteration, value) tuples
        """
        results = []
        last_value = None

        for i in range(max_iterations):
            value = self.read(offset, access_type)
            if value != last_value:
                results.append((i, value))
                last_value = value

        return results

    def close(self):
        """Close resource and cleanup memory mappings."""
        if self._mmap_obj:
            self._mmap_obj.close()
            self._mmap_obj = None

        if self.fd is not None:
            os.close(self.fd)
            self.fd = None

        logger.info(f"Closed resource: {self.resource_path}")

    def __enter__(self):
        """Context manager entry."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()
        return False

    def __repr__(self):
        return f"PCIMemory({self.resource_path}, read_only={self.read_only})"


class PCIMemoryScanner:
    """Helper class to scan and discover PCI resources."""

    PCI_SYSFS_PATH = Path('/sys/bus/pci/devices')

    @classmethod
    def find_resources(cls, bdf: Optional[str] = None) -> List[Path]:
        """
        Find PCI resource files.

        Args:
            bdf: Optional Bus:Domain:Function identifier (e.g., '0000:00:1f.3')

        Returns:
            List of resource file paths
        """
        if not cls.PCI_SYSFS_PATH.exists():
            logger.warning("PCI sysfs path not found (not on Linux?)")
            return []

        resources = []

        if bdf:
            device_path = cls.PCI_SYSFS_PATH / bdf
            if device_path.exists():
                for i in range(6):  # PCI devices typically have 0-5 resources
                    res_file = device_path / f'resource{i}'
                    if res_file.exists():
                        resources.append(res_file)
        else:
            for device_dir in cls.PCI_SYSFS_PATH.iterdir():
                if device_dir.is_dir():
                    for i in range(6):
                        res_file = device_dir / f'resource{i}'
                        if res_file.exists():
                            resources.append(res_file)

        return sorted(resources)

    @classmethod
    def list_devices(cls) -> List[Tuple[str, List[Path]]]:
        """
        List all PCI devices and their resources.

        Returns:
            List of (device_name, [resource_paths]) tuples
        """
        devices = []

        if not cls.PCI_SYSFS_PATH.exists():
            return devices

        for device_dir in sorted(cls.PCI_SYSFS_PATH.iterdir()):
            if device_dir.is_dir():
                resources = []
                for i in range(6):
                    res_file = device_dir / f'resource{i}'
                    if res_file.exists() and res_file.stat().st_size > 0:
                        resources.append(res_file)

                if resources:
                    devices.append((device_dir.name, resources))

        return devices
