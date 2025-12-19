"""
Example usage of the Virtual Printer API

This script demonstrates various operations with the virtual printer API.
Note: Must be run with administrator privileges on Windows 10 or 11.
"""

import sys
import os

# Add the project root to the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core import (
    VirtualPrinterAPI,
    PrinterAlreadyExistsError,
    PrinterNotFoundError,
    AdminPrivilegesError,
    PrinterOperationError,
)


def example_basic_operations():
    """Demonstrate basic printer operations."""
    print("=" * 60)
    print("EXAMPLE 1: Basic Printer Operations")
    print("=" * 60)
    
    api = VirtualPrinterAPI()
    
    # List all printers
    print("\n1. Listing all available printers...")
    printers = api.list_all_printers()
    for printer in printers:
        print(f"   - {printer}")
    
    # Get default printer
    print("\n2. Getting default printer...")
    default = api.get_default_printer()
    print(f"   Default printer: {default}")
    
    # Check if our virtual printer exists
    print("\n3. Checking if virtual printer exists...")
    exists = api.check_printer_exists()
    print(f"   Virtual printer exists: {exists}")


def example_create_printer():
    """Demonstrate creating a virtual printer."""
    print("\n" + "=" * 60)
    print("EXAMPLE 2: Creating a Virtual Printer")
    print("=" * 60)
    
    api = VirtualPrinterAPI()
    
    try:
        print("\n1. Creating virtual printer...")
        success = api.create_virtual_printer()
        print(f"   ✓ Virtual printer created successfully!")
        
        # Get printer info
        print("\n2. Getting printer information...")
        info = api.get_printer_info()
        if info:
            print(f"   Name: {info.name}")
            print(f"   Driver: {info.driver}")
            print(f"   Port: {info.port}")
            print(f"   Status: {info.status}")
            print(f"   Shared: {info.is_shared}")
            print(f"   Published: {info.is_published}")
            
            # Print as JSON
            print("\n3. Printer info as JSON:")
            print(f"   {info.to_json()}")
    
    except PrinterAlreadyExistsError as e:
        print(f"   ⚠ {e}")
    except AdminPrivilegesError as e:
        print(f"   ✗ {e}")
    except PrinterOperationError as e:
        print(f"   ✗ {e}")
    except Exception as e:
        print(f"   ✗ Unexpected error: {e}")


def example_delete_printer():
    """Demonstrate deleting a virtual printer."""
    print("\n" + "=" * 60)
    print("EXAMPLE 3: Deleting a Virtual Printer")
    print("=" * 60)
    
    api = VirtualPrinterAPI()
    
    try:
        print("\n1. Checking if printer exists...")
        if api.check_printer_exists():
            print("   ✓ Printer found")
            
            print("\n2. Deleting virtual printer...")
            success = api.delete_virtual_printer()
            print(f"   ✓ Virtual printer deleted successfully!")
            
            print("\n3. Verifying deletion...")
            exists = api.check_printer_exists()
            print(f"   Printer still exists: {exists}")
        else:
            print("   Printer does not exist, nothing to delete")
    
    except PrinterNotFoundError as e:
        print(f"   ⚠ {e}")
    except AdminPrivilegesError as e:
        print(f"   ✗ {e}")
    except PrinterOperationError as e:
        print(f"   ✗ {e}")
    except Exception as e:
        print(f"   ✗ Unexpected error: {e}")


def example_custom_printer():
    """Demonstrate creating a printer with a custom name."""
    print("\n" + "=" * 60)
    print("EXAMPLE 4: Custom Printer Creation")
    print("=" * 60)
    
    custom_name = "My Custom Virtual Printer"
    api = VirtualPrinterAPI(printer_name=custom_name)
    
    try:
        print(f"\n1. Creating printer with custom name: '{custom_name}'...")
        success = api.create_virtual_printer()
        print(f"   ✓ Custom printer created!")
        
        print("\n2. Verifying custom printer exists...")
        exists = api.check_printer_exists()
        print(f"   Custom printer exists: {exists}")
        
        print("\n3. Deleting custom printer...")
        success = api.delete_virtual_printer()
        print(f"   ✓ Custom printer deleted!")
    
    except PrinterAlreadyExistsError:
        print(f"   ⚠ Printer '{custom_name}' already exists")
    except AdminPrivilegesError as e:
        print(f"   ✗ {e}")
    except PrinterOperationError as e:
        print(f"   ✗ {e}")
    except Exception as e:
        print(f"   ✗ Unexpected error: {e}")


def example_set_default():
    """Demonstrate setting a printer as default."""
    print("\n" + "=" * 60)
    print("EXAMPLE 5: Setting Default Printer")
    print("=" * 60)
    
    api = VirtualPrinterAPI()
    
    try:
        # First, create a printer if it doesn't exist
        if not api.check_printer_exists():
            print("\n1. Creating virtual printer...")
            api.create_virtual_printer()
            print("   ✓ Virtual printer created")
        
        print("\n2. Setting as default printer...")
        success = api.set_default_printer()
        print(f"   ✓ Virtual printer set as default!")
        
        print("\n3. Verifying default printer...")
        default = api.get_default_printer()
        print(f"   Current default: {default}")
    
    except AdminPrivilegesError as e:
        print(f"   ✗ {e}")
    except PrinterOperationError as e:
        print(f"   ✗ {e}")
    except Exception as e:
        print(f"   ✗ Unexpected error: {e}")


def main():
    """Run all examples."""
    print("\n")
    print("╔" + "=" * 58 + "╗")
    print("║" + " " * 58 + "║")
    print("║" + "  Virtual Printer API - Usage Examples".center(58) + "║")
    print("║" + " " * 58 + "║")
    print("╚" + "=" * 58 + "╝")
    print()
    print("NOTE: These examples require administrator privileges on Windows 10/11")
    print()
    
    try:
        # Run examples
        example_basic_operations()
        
        # Uncomment below to run creation/deletion examples
        # example_create_printer()
        # example_delete_printer()
        # example_custom_printer()
        # example_set_default()
        
        print("\n" + "=" * 60)
        print("Examples completed successfully!")
        print("=" * 60)
    
    except Exception as e:
        print(f"\n✗ Fatal error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
