# SPDX-License-Identifier: GPL-2.0
# Copyright (C) 2026 Sumit Kumar

"""
Example usage of the pypcimem library.

These examples demonstrate how to use pypcimem as a Python library
for different scenarios.
"""

from pypcimem import PCIMemory, AccessType, PCIMemoryScanner, PCIMemoryError


def example_basic_read():
    """Example 1: Basic read operation."""
    print("=" * 60)
    print("Example 1: Basic Read Operation")
    print("=" * 60)

    try:
        # Find a PCI device to test with
        devices = PCIMemoryScanner.find_resources()
        if not devices:
            print("No PCI devices found")
            return

        resource = devices[0]
        print(f"Using resource: {resource}\n")

        with PCIMemory(resource, read_only=True) as pci:
            # Read a single value
            value = pci.read(0x00, AccessType.WORD)
            print(f"Value at offset 0x00: {value:#x}")

    except PCIMemoryError as e:
        print(f"Error: {e}")


def example_batch_read():
    """Example 2: Reading multiple values."""
    print("\n" + "=" * 60)
    print("Example 2: Batch Read (10 consecutive words)")
    print("=" * 60)

    try:
        devices = PCIMemoryScanner.find_resources()
        if not devices:
            print("No PCI devices found")
            return

        resource = devices[0]

        with PCIMemory(resource, read_only=True) as pci:
            values = pci.read(0x00, AccessType.WORD, count=10)
            print(f"Read 10 words from offset 0x00:\n")
            for i, val in enumerate(values):
                offset = i * AccessType.WORD.width
                print(f"  {offset:#06x}: {val:#010x}")

    except PCIMemoryError as e:
        print(f"Error: {e}")


def example_different_widths():
    """Example 3: Reading different data widths."""
    print("\n" + "=" * 60)
    print("Example 3: Different Data Widths")
    print("=" * 60)

    try:
        devices = PCIMemoryScanner.find_resources()
        if not devices:
            print("No PCI devices found")
            return

        resource = devices[0]

        with PCIMemory(resource, read_only=True) as pci:
            offset = 0x00

            byte_val = pci.read(offset, AccessType.BYTE)
            print(f"8-bit (BYTE):     {byte_val:#04x}")

            half_val = pci.read(offset, AccessType.HALFWORD)
            print(f"16-bit (HALFWORD): {half_val:#06x}")

            word_val = pci.read(offset, AccessType.WORD)
            print(f"32-bit (WORD):     {word_val:#010x}")

            dword_val = pci.read(offset, AccessType.DWORD)
            print(f"64-bit (DWORD):    {dword_val:#018x}")

    except PCIMemoryError as e:
        print(f"Error: {e}")


def example_device_scanning():
    """Example 4: Discovering PCI devices."""
    print("\n" + "=" * 60)
    print("Example 4: Device Scanning")
    print("=" * 60)

    devices = PCIMemoryScanner.list_devices()

    if not devices:
        print("No PCI devices found")
        return

    print(f"Found {len(devices)} PCI devices:\n")
    for device_name, resources in devices[:5]:
        print(f"Device: {device_name}")
        for i, resource in enumerate(resources):
            try:
                size = resource.stat().st_size
                size_str = f"{size} bytes" if size else "N/A"
            except:
                size_str = "N/A"
            print(f"  resource{i}: {size_str}")

    if len(devices) > 5:
        print(f"\n... and {len(devices) - 5} more devices")


def example_memory_dump():
    """Example 5: Dump memory region."""
    print("\n" + "=" * 60)
    print("Example 5: Memory Dump (32 bytes)")
    print("=" * 60)

    try:
        devices = PCIMemoryScanner.find_resources()
        if not devices:
            print("No PCI devices found")
            return

        resource = devices[0]

        with PCIMemory(resource, read_only=True) as pci:
            # Dump 32 bytes in word format
            values = pci.read(0x00, AccessType.WORD, count=8)

            print(f"\nMemory dump from {resource}:\n")
            print("Offset   Value")
            print("-" * 20)
            for i, val in enumerate(values):
                offset = i * AccessType.WORD.width
                print(f"{offset:#06x}     {val:#010x}")

    except PCIMemoryError as e:
        print(f"Error: {e}")


def example_error_handling():
    """Example 6: Error handling."""
    print("\n" + "=" * 60)
    print("Example 6: Error Handling")
    print("=" * 60)

    # Try to open non-existent resource
    print("\nAttempt 1: Open non-existent resource")
    try:
        with PCIMemory('/non/existent/resource') as pci:
            pci.read(0x00, AccessType.WORD)
    except PCIMemoryError as e:
        print(f"  ✓ Caught expected error: {e}")

    # Try invalid access type
    print("\nAttempt 2: Invalid access type")
    try:
        AccessType.from_symbol('x')
    except ValueError as e:
        print(f"  ✓ Caught expected error: {e}")

    # Try invalid offset
    print("\nAttempt 3: Invalid offset")
    try:
        devices = PCIMemoryScanner.find_resources()
        if devices:
            with PCIMemory(devices[0], read_only=True) as pci:
                pci.read(-1, AccessType.WORD)
    except PCIMemoryError as e:
        print(f"  ✓ Caught expected error: {e}")


def example_read_only_protection():
    """Example 7: Read-only mode."""
    print("\n" + "=" * 60)
    print("Example 7: Read-Only Protection")
    print("=" * 60)

    try:
        devices = PCIMemoryScanner.find_resources()
        if not devices:
            print("No PCI devices found")
            return

        resource = devices[0]

        print(f"Opening {resource} in read-only mode...\n")

        with PCIMemory(resource, read_only=True) as pci:
            # Read is allowed
            value = pci.read(0x00, AccessType.WORD)
            print(f"✓ Read successful: {value:#x}")

            # Write should fail
            print("Attempting to write in read-only mode...")
            try:
                pci.write(0x00, 0x12345678, AccessType.WORD)
                print("✗ Write unexpectedly succeeded!")
            except PCIMemoryError as e:
                print(f"✓ Write blocked: {e}")

    except PCIMemoryError as e:
        print(f"Error: {e}")


def example_access_type_parsing():
    """Example 8: Parsing access type specifications."""
    print("\n" + "=" * 60)
    print("Example 8: Access Type Parsing")
    print("=" * 60)

    from pypcimem.cli import parse_access_spec

    test_specs = ['b', 'h', 'w', 'd', 'w*100', 'd*10', 'h*5']

    print("Parsing access type specifications:\n")
    for spec in test_specs:
        try:
            access_type, count = parse_access_spec(spec)
            print(f"  '{spec}' -> {access_type.symbol} (width={access_type.width}), count={count}")
        except ValueError as e:
            print(f"  '{spec}' -> ERROR: {e}")


if __name__ == '__main__':
    """Run all examples."""
    import logging

    # Set up logging to see debug output
    logging.basicConfig(
        level=logging.WARNING,
        format='%(levelname)s: %(message)s'
    )

    print("\n" + "=" * 60)
    print("PyPCIMem Library Examples")
    print("=" * 60)
    print("\nThese examples demonstrate the pypcimem library usage.")
    print("Note: Some examples require running on Linux with PCI devices.")

    example_device_scanning()
    example_different_widths()
    example_batch_read()
    example_memory_dump()
    example_error_handling()
    example_read_only_protection()
    example_access_type_parsing()
    example_basic_read()

    print("\n" + "=" * 60)
    print("Examples completed")
    print("=" * 60 + "\n")
