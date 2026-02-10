# PyPCIMem - Python PCI Memory Access Library

A safe, Pythonic alternative to the C `pcimem` utility for reading and writing PCI device memory from userspace.

## Features

- **Type-safe memory operations** with proper error handling
- **Both library and CLI interfaces** for flexibility
- **Automatic memory page alignment** and mapping management
- **Input validation** to prevent invalid operations
- **Detailed logging** for debugging
- **Device scanning and discovery** to find PCI resources
- **Context manager support** for safe resource cleanup
- **Readback verification** for write operations
- **Deduplication** of repeated values in output
- **Cross-platform compatibility** (Linux focus with graceful degradation)
- **PyPI-ready** for easy distribution

## Installation

### From source (development)

```bash
cd pcimem_py
pip install -e .
```

### From PyPI (when available)

```bash
pip install pypcimem
```

## Usage

### Command Line Interface

#### Basic read operations

```bash
# Read a single word (32-bit) from offset 0x100
pypcimem /sys/bus/pci/devices/0000:00:1f.3/resource0 0x100

# Read 100 words starting at offset 0x100
pypcimem /sys/bus/pci/devices/0000:00:1f.3/resource0 0x100 w*100

# Read different data widths:
# b = byte (8-bit)
# h = halfword (16-bit)
# w = word (32-bit)
# d = dword (64-bit)
pypcimem /sys/bus/pci/devices/0000:00:1f.3/resource0 0x100 h     # 16-bit
pypcimem /sys/bus/pci/devices/0000:00:1f.3/resource0 0x100 d*10  # 10 x 64-bit
```

#### Write operations

```bash
# Write a value and verify with readback
pypcimem /sys/bus/pci/devices/0000:00:1f.3/resource0 0x100 w 0xDEADBEEF

# Write as different widths
pypcimem /sys/bus/pci/devices/0000:00:1f.3/resource0 0x100 b 0xFF   # 8-bit
pypcimem /sys/bus/pci/devices/0000:00:1f.3/resource0 0x100 d 0x1122334455667788  # 64-bit
```

#### Device scanning

```bash
# List all PCI devices and their resources
pypcimem --scan

# Show resources for a specific device
pypcimem --device 0000:00:1f.3
```

#### Options

```bash
-v, --verbose           Verbose output (use -vv for debug)
-r, --read-only         Open resource in read-only mode
-s, --scan              Scan and list PCI devices
-d, --device BDF        Show resources for specific device
--no-deduplicate        Show all values (don't hide duplicates)
```

### Python Library

#### Basic usage

```python
from pypcimem import PCIMemory, AccessType

# Open a PCI resource
with PCIMemory('/sys/bus/pci/devices/0000:00:1f.3/resource0') as pci:
    # Read a single 32-bit word
    value = pci.read(0x100, AccessType.WORD)
    print(f"Read: {value:#x}")
    
    # Read 10 consecutive 32-bit words
    values = pci.read(0x100, AccessType.WORD, count=10)
    print(f"Read: {values}")
    
    # Write a value
    pci.write(0x100, 0xDEADBEEF, AccessType.WORD)
    
    # Verify with readback
    readback = pci.read(0x100, AccessType.WORD)
    print(f"Wrote: {0xDEADBEEF:#x}, Readback: {readback:#x}")
```

#### Different access widths

```python
from pypcimem import PCIMemory, AccessType

with PCIMemory('/sys/bus/pci/devices/0000:00:1f.3/resource0') as pci:
    # Read different widths
    byte_val = pci.read(0x100, AccessType.BYTE)        # 8-bit
    half_val = pci.read(0x100, AccessType.HALFWORD)    # 16-bit
    word_val = pci.read(0x100, AccessType.WORD)        # 32-bit
    dword_val = pci.read(0x100, AccessType.DWORD)      # 64-bit
```

#### Error handling

```python
from pypcimem import PCIMemory, AccessType, PCIMemoryError, PCIMemoryValidationError

try:
    with PCIMemory('/sys/bus/pci/devices/0000:00:1f.3/resource0') as pci:
        value = pci.read(0x100, AccessType.WORD)
except PCIMemoryValidationError as e:
    print(f"Validation error: {e}")
except PCIMemoryError as e:
    print(f"Access error: {e}")
```

#### Advanced features

```python
from pypcimem import PCIMemory, AccessType, PCIMemoryScanner

# Discover available PCI resources
devices = PCIMemoryScanner.list_devices()
for device_name, resources in devices[:5]:
    print(f"{device_name}: {resources}")

# Find resources for specific device
resources = PCIMemoryScanner.find_resources(bdf='0000:00:1f.3')

# Read until value changes (useful for status registers)
with PCIMemory('/sys/bus/pci/devices/0000:00:1f.3/resource0') as pci:
    changes = pci.read_until_change(0x100, AccessType.WORD, max_iterations=1000)
    for iteration, value in changes:
        print(f"Iteration {iteration}: {value:#x}")
```

#### Read-only mode

```python
from pypcimem import PCIMemory, AccessType

# Open in read-only mode (useful for safety)
with PCIMemory('/sys/bus/pci/devices/0000:00:1f.3/resource0', read_only=True) as pci:
    value = pci.read(0x100, AccessType.WORD)
    # write() will raise an exception
```

## Comparison with C pcimem

| Feature | C pcimem | Python pcimem |
|---------|----------|---------------|
| Read operation | ✅ | ✅ |
| Write operation | ✅ | ✅ |
| Multiple widths | ✅ | ✅ |
| Batch reads | ✅ | ✅ |
| CLI interface | ✅ | ✅ |
| Library interface | ❌ | ✅ |
| Device scanning | ❌ | ✅ |
| Type safety | ⚠️ | ✅ |
| Input validation | ⚠️ | ✅ |
| Error handling | ⚠️ | ✅ |
| Logging support | ❌ | ✅ |
| Context managers | ❌ | ✅ |
| Read-only mode | ❌ | ✅ |
| Value deduplication | ✅ | ✅ |

## Safety Features

1. **Input Validation**: All offsets and values are validated before operations
2. **Type Checking**: Access types ensure correct data width operations
3. **Permission Checks**: Detects read-only resources and prevents writes
4. **Range Validation**: Ensures operations don't exceed mapped memory ranges
5. **Automatic Cleanup**: Context managers ensure proper resource cleanup
6. **Error Messages**: Clear, actionable error messages for diagnostics
7. **Logging**: Optional detailed logging for debugging

## Platform Requirements

- **OS**: Linux (Windows/macOS support is graceful but limited)
- **Python**: 3.7+
- **Permissions**: Typically requires root/sudo to access `/sys/bus/pci`

## Building for PyPI

```bash
# Install build tools
pip install build twine

# Build distribution
python -m build

# Upload to PyPI (after configuring credentials)
python -m twine upload dist/*
```

## Contributing

Contributions are welcome! Please ensure:
- Type hints are included
- Code is documented with docstrings
- Error handling is comprehensive
- Changes are backwards compatible

## License

GPL-2.0 - Compatible with the original C pcimem implementation

## References

- Original C pcimem by Bill Farrow
- PCI specification: https://en.wikipedia.org/wiki/PCI_configuration_space
- Linux PCI sysfs: https://www.kernel.org/doc/html/latest/PCI/

## Troubleshooting

### "Permission denied" error
```bash
# Use sudo
sudo pypcimem /sys/bus/pci/devices/0000:00:1f.3/resource0 0x100
```

### "Resource path does not exist"
```bash
# Verify the device path exists
ls -la /sys/bus/pci/devices/

# Use scanning to find valid devices
pypcimem --scan
```

### "No read permission"
Some PCI resources may not be directly readable. Try using a privileged account:
```bash
sudo pypcimem /sys/bus/pci/devices/0000:00:1f.3/resource0 0x100
```
