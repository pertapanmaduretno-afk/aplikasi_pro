# Virtual Printer Creation & Installation Scripts

A comprehensive solution for creating and managing virtual printers on Windows 10 & 11 systems using PowerShell scripts and Python API wrapper.

## Features

- ✅ Virtual printer creation using Windows Print Spooler API (WMI)
- ✅ Virtual printer deletion with cleanup
- ✅ Python API wrapper for easy integration
- ✅ Compatible with Windows 10 and Windows 11
- ✅ Admin privilege handling and validation
- ✅ Comprehensive error handling and logging
- ✅ Printer query and information retrieval
- ✅ WMI-based printer operations

## Project Structure

```
.
├── installer/
│   ├── install_printer.ps1      # PowerShell script to create virtual printer
│   └── uninstall_printer.ps1    # PowerShell script to remove virtual printer
├── core/
│   ├── __init__.py              # Python package initialization
│   └── virtual_printer_api.py   # Python API wrapper
└── README.md                    # This file
```

## Requirements

- **Operating System**: Windows 10 or Windows 11
- **PowerShell**: 5.0 or later (built into Windows 10/11)
- **Python**: 3.7 or later
- **Permissions**: Administrator privileges required for printer creation/deletion

## Installation

1. Clone or download this repository
2. Ensure you have administrator access
3. No additional dependencies required for PowerShell scripts
4. For Python API: Works with standard library only

## Usage

### PowerShell Scripts

#### Install Virtual Printer

```powershell
# Run as Administrator
cd .\installer
.\install_printer.ps1

# With custom name and port
.\install_printer.ps1 -PrinterName "My Custom Printer" -PortName "VirtualPort:"
```

**Parameters:**
- `-PrinterName`: Name of the virtual printer (default: "Virtual Custom Printer")
- `-PortName`: Port name (default: "VirtualPort:")

**Returns:**
- Exit code 0: Success
- Exit code 1: Failure

#### Uninstall Virtual Printer

```powershell
# Run as Administrator
cd .\installer
.\uninstall_printer.ps1

# With custom name
.\uninstall_printer.ps1 -PrinterName "My Custom Printer"

# Keep the port
.\uninstall_printer.ps1 -RemovePort $false
```

**Parameters:**
- `-PrinterName`: Name of the virtual printer (default: "Virtual Custom Printer")
- `-RemovePort`: Remove associated port (default: $true)

**Returns:**
- Exit code 0: Success
- Exit code 1: Failure

### Python API

#### Basic Usage

```python
from core import VirtualPrinterAPI, PrinterAlreadyExistsError

# Initialize the API
api = VirtualPrinterAPI()

# Create a virtual printer
try:
    api.create_virtual_printer()
    print("Printer created successfully!")
except PrinterAlreadyExistsError:
    print("Printer already exists")
except Exception as e:
    print(f"Error: {e}")

# Check if printer exists
if api.check_printer_exists():
    print("Printer exists!")
    
    # Get printer information
    info = api.get_printer_info()
    if info:
        print(f"Printer Name: {info.name}")
        print(f"Driver: {info.driver}")
        print(f"Port: {info.port}")
        print(f"Status: {info.status}")

# List all printers
all_printers = api.list_all_printers()
print(f"Available printers: {all_printers}")

# Delete the printer
api.delete_virtual_printer()
print("Printer deleted successfully!")
```

#### Advanced Usage

```python
from core import VirtualPrinterAPI, create_printer, delete_printer, printer_exists

# Using convenience functions
if not printer_exists("My Printer"):
    create_printer("My Printer", port_type="FILE:")

# Get default printer
api = VirtualPrinterAPI()
default = api.get_default_printer()
print(f"Default printer: {default}")

# Set a specific printer as default
api.set_default_printer("My Printer")

# Export printer info as JSON
info = api.get_printer_info()
print(info.to_json())
```

#### Exception Handling

```python
from core import (
    VirtualPrinterAPI,
    PrinterAlreadyExistsError,
    PrinterNotFoundError,
    AdminPrivilegesError,
    PrinterOperationError
)

api = VirtualPrinterAPI()

try:
    api.create_virtual_printer()
except PrinterAlreadyExistsError as e:
    print(f"Printer already exists: {e}")
except AdminPrivilegesError as e:
    print(f"Admin privileges required: {e}")
except PrinterOperationError as e:
    print(f"Operation failed: {e}")
except Exception as e:
    print(f"Unexpected error: {e}")
```

## API Reference

### VirtualPrinterAPI Class

#### Constructor
```python
VirtualPrinterAPI(printer_name="Virtual Custom Printer", scripts_path=None, enable_logging=True)
```

#### Methods

##### `create_virtual_printer(name=None, port_type="FILE:") -> bool`
Create a new virtual printer.
- **Parameters:**
  - `name`: Printer name (uses default if not provided)
  - `port_type`: Port type for the printer
- **Returns:** True on success
- **Raises:** PrinterAlreadyExistsError, AdminPrivilegesError, PrinterOperationError

##### `delete_virtual_printer(name=None, remove_port=True) -> bool`
Delete a virtual printer.
- **Parameters:**
  - `name`: Printer name (uses default if not provided)
  - `remove_port`: Whether to remove associated port
- **Returns:** True on success
- **Raises:** PrinterNotFoundError, AdminPrivilegesError, PrinterOperationError

##### `check_printer_exists(name=None) -> bool`
Check if a printer exists.
- **Parameters:**
  - `name`: Printer name (uses default if not provided)
- **Returns:** True if printer exists, False otherwise

##### `list_all_printers() -> List[str]`
List all available printers.
- **Returns:** List of printer names

##### `get_printer_info(name=None) -> Optional[PrinterInfo]`
Get detailed information about a printer.
- **Parameters:**
  - `name`: Printer name (uses default if not provided)
- **Returns:** PrinterInfo object or None if not found

##### `get_default_printer() -> Optional[str]`
Get the name of the default printer.
- **Returns:** Default printer name or None

##### `set_default_printer(name=None) -> bool`
Set a printer as the default.
- **Parameters:**
  - `name`: Printer name (uses default if not provided)
- **Returns:** True on success
- **Raises:** PrinterNotFoundError, PrinterOperationError

### PrinterInfo Data Class

```python
@dataclass
class PrinterInfo:
    name: str                           # Printer name
    driver: str                         # Driver name
    port: str                           # Port name
    status: str                         # Printer status
    is_shared: bool                     # Whether printer is shared
    is_published: bool                  # Whether printer is published
    capabilities: Optional[List[str]]   # Printer capabilities
    default: bool                       # Whether this is the default printer
```

**Methods:**
- `to_dict() -> Dict`: Convert to dictionary
- `to_json() -> str`: Convert to JSON string

### Exception Classes

- **VirtualPrinterException**: Base exception for all virtual printer errors
- **PrinterAlreadyExistsError**: Printer already exists
- **PrinterNotFoundError**: Printer not found
- **PrinterOperationError**: Operation failed
- **AdminPrivilegesError**: Admin privileges required

## Platform Compatibility

| Feature | Windows 10 | Windows 11 |
|---------|-----------|-----------|
| Create Printer | ✅ | ✅ |
| Delete Printer | ✅ | ✅ |
| Query Printers | ✅ | ✅ |
| Set Default | ✅ | ✅ |
| Admin Validation | ✅ | ✅ |

## Known Issues & Limitations

1. **Admin Privileges**: Administrator rights are required to create/delete printers
2. **Platform-Specific**: Only works on Windows 10 and later
3. **Port Cleanup**: Some custom ports may not be fully removable by standard APIs
4. **Print Spooler**: Requires Windows Print Spooler service to be running

## Troubleshooting

### "Admin privileges required"
- Run PowerShell as Administrator
- Run Python script from Administrator command prompt
- Ensure UAC (User Account Control) is not blocking the operation

### "Printer not found" or "Printer already exists"
- Check printer name spelling
- Verify printer exists in Settings > Devices > Printers & scanners
- Use `list_all_printers()` to see available printers

### Scripts not found
- Ensure the `installer` directory exists in the project root
- Verify script paths are correct
- Check file permissions

### WMI Query Errors
- Ensure Print Spooler service is running
- Check Windows Event Viewer for spooler errors
- Restart Print Spooler: `net stop spooler && net start spooler`

## Testing

The implementation provides:
- ✅ Full WMI integration for printer operations
- ✅ PowerShell script execution with error handling
- ✅ Comprehensive logging for debugging
- ✅ Exception hierarchy for proper error handling
- ✅ Platform validation before operations

## Security Considerations

1. **Admin Privileges**: Scripts require administrator privileges for security
2. **Script Execution**: Uses `-ExecutionPolicy Bypass` for unsigned scripts
3. **Input Validation**: Printer names are validated before WMI queries
4. **Error Messages**: Detailed logging for debugging (can be controlled)

## Contributing

When extending this project:
1. Follow existing code style and conventions
2. Add logging for all significant operations
3. Include proper error handling with custom exceptions
4. Update documentation with new features
5. Test on both Windows 10 and Windows 11

## License

This project is provided as-is for Windows virtual printer management.

## Support

For issues or questions:
1. Check the Troubleshooting section
2. Review the API Reference
3. Check Windows Event Viewer for spooler errors
4. Verify admin privileges are enabled
