# SPDX-License-Identifier: GPL-2.0
# Copyright (C) 2026 Sumit Kumar

"""
Command-line interface for PCI memory access.

Provides the same functionality as the C pcimem tool with improved UX.
"""

import argparse
import logging
import sys
from pathlib import Path
from typing import Optional

from .core import (
    PCIMemory, AccessType, PCIMemoryError, PCIMemoryScanner
)


def setup_logging(verbose: int = 0):
    """Setup logging based on verbosity level."""
    if verbose >= 2:
        level = logging.DEBUG
    elif verbose >= 1:
        level = logging.INFO
    else:
        level = logging.WARNING

    logging.basicConfig(
        format='%(levelname)s: %(message)s',
        level=level
    )


def parse_access_spec(spec: str) -> tuple[AccessType, int]:
    """
    Parse access type specification like 'w*100' or just 'w'.

    Returns:
        (AccessType, count)
    """
    if '*' in spec:
        type_char, count_str = spec.split('*', 1)
        try:
            count = int(count_str)
            if count < 1:
                raise ValueError("count must be >= 1")
        except ValueError as e:
            raise ValueError(f"Invalid count '{count_str}': {e}")
    else:
        type_char = spec
        count = 1

    access_type = AccessType.from_symbol(type_char)
    return access_type, count


def format_value(value: int, access_type: AccessType, offset: int = None,
                 verbose: bool = False) -> str:
    """Format a value for display."""
    hex_width = access_type.width * 2
    hex_str = f"0x{value:0{hex_width}X}"

    if verbose and offset is not None:
        return f"Value at offset {offset:#06x}: {hex_str}"
    elif offset is not None:
        return f"{offset:#06x}: {hex_str}"
    else:
        return hex_str


def main(argv: Optional[list] = None):
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        prog='pypcimem',
        description='Read/write PCI device memory from userspace',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  pypcimem /sys/bus/pci/devices/0000:00:1f.3/resource0 0x100
  pypcimem /sys/bus/pci/devices/0000:00:1f.3/resource0 0x100 w*4
  pypcimem /sys/bus/pci/devices/0000:00:1f.3/resource0 0x100 w 0xDEADBEEF
  pypcimem --scan
  pypcimem --device 0000:00:1f.3

Access types:
  b = byte (8-bit)
  h = halfword (16-bit)
  w = word (32-bit)
  d = dword (64-bit)
        """
    )

    parser.add_argument('resource', nargs='?',
                        help='Path to PCI resource file (from sysfs)')
    parser.add_argument('offset', nargs='?',
                        help='Offset into PCI memory (hex or decimal)')
    parser.add_argument('access_type', nargs='?', default='w',
                        help='Access type [b|h|w|d] with optional count (e.g., w*100)')
    parser.add_argument('data', nargs='?',
                        help='Data to write (hex or decimal)')

    parser.add_argument('-v', '--verbose', action='count', default=0,
                        help='Verbose output (-vv for debug)')
    parser.add_argument('-r', '--read-only', action='store_true',
                        help='Open resource in read-only mode')
    parser.add_argument('-s', '--scan', action='store_true',
                        help='Scan and list PCI devices')
    parser.add_argument('-d', '--device', metavar='BDF',
                        help='Show resources for specific PCI device (e.g., 0000:00:1f.3)')
    parser.add_argument('--no-deduplicate', action='store_true',
                        help='Show all reads (including duplicates)')

    args = parser.parse_args(argv)
    setup_logging(args.verbose)

    try:
        # Handle scanning operations
        if args.scan or args.device:
            return handle_scan(args)

        # Handle read/write operations
        if not args.resource or not args.offset:
            parser.print_help()
            return 1

        return handle_access(args)

    except PCIMemoryError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\nInterrupted", file=sys.stderr)
        return 130
    except Exception as e:
        print(f"Fatal error: {e}", file=sys.stderr)
        if args.verbose >= 2:
            import traceback
            traceback.print_exc()
        return 1


def handle_scan(args) -> int:
    """Handle device scanning and listing."""
    devices = PCIMemoryScanner.list_devices()

    if not devices:
        print("No PCI devices found (are you on Linux?)")
        return 1

    if args.device:
        # Show resources for specific device
        found = False
        for device_name, resources in devices:
            if device_name == args.device:
                print(f"Device: {device_name}")
                for i, res_path in enumerate(resources):
                    size = res_path.stat().st_size if res_path.stat().st_size else "unknown"
                    print(f"  resource{i}: {res_path} ({size} bytes)")
                found = True
                break

        if not found:
            print(f"Device not found: {args.device}")
            print("\nAvailable devices:")
            for device_name, _ in devices[:10]:
                print(f"  {device_name}")
            if len(devices) > 10:
                print(f"  ... and {len(devices) - 10} more")
            return 1
    else:
        # List all devices
        print(f"Found {len(devices)} PCI devices:\n")
        for device_name, resources in devices:
            print(f"{device_name}")
            for i, res_path in enumerate(resources):
                size = res_path.stat().st_size if res_path.stat().st_size else "unknown"
                print(f"  resource{i}: {res_path} ({size} bytes)")

    return 0


def handle_access(args) -> int:
    """Handle memory read/write operations."""
    # Parse arguments
    try:
        offset = int(args.offset, 0)  # Supports both hex and decimal
        access_type, count = parse_access_spec(args.access_type)
    except ValueError as e:
        print(f"Error parsing arguments: {e}", file=sys.stderr)
        return 1

    if args.data is not None:
        try:
            data = int(args.data, 0)
        except ValueError as e:
            print(f"Error parsing data: {e}", file=sys.stderr)
            return 1

    # Open and access memory
    with PCIMemory(args.resource, read_only=args.read_only) as pci:
        # Print resource info
        print(f"Opened: {args.resource}")
        print(f"Offset: {offset:#x}, Access type: {access_type.symbol}, Count: {count}")

        # Read values
        try:
            values = pci.read(offset, access_type, count)

            # Display results
            if isinstance(values, list):
                prev_value = None
                skipping = False

                for i, value in enumerate(values):
                    if not args.no_deduplicate and value == prev_value and i > 0:
                        if not skipping:
                            print("...")
                            skipping = True
                    else:
                        current_offset = offset + i * access_type.width
                        if args.verbose:
                            print(f"Value at offset {current_offset:#06x}: {value:#0{access_type.width * 2 + 2}x}")
                        else:
                            print(f"{current_offset:#06x}: {value:#0{access_type.width * 2 + 2}x}")
                        skipping = False
                        prev_value = value
            else:
                print(f"{offset:#06x}: {values:#0{access_type.width * 2 + 2}x}")

        except PCIMemoryError as e:
            print(f"Read error: {e}", file=sys.stderr)
            return 1

        # Write value if provided
        if args.data is not None:
            if args.read_only:
                print("Error: Cannot write in read-only mode", file=sys.stderr)
                return 1

            try:
                pci.write(offset + (count - 1) * access_type.width, data, access_type)
                readback = pci.read(offset + (count - 1) * access_type.width, access_type)
                print(f"Written {data:#0{access_type.width * 2 + 2}x}; readback {readback:#0{access_type.width * 2 + 2}x}")

            except PCIMemoryError as e:
                print(f"Write error: {e}", file=sys.stderr)
                return 1

    return 0


if __name__ == '__main__':
    sys.exit(main())
