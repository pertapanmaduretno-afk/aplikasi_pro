"""
Virtual Printer Core Module

Provides Python API for managing virtual printers on Windows systems.
"""

from .virtual_printer_api import (
    VirtualPrinterAPI,
    PrinterInfo,
    VirtualPrinterException,
    PrinterAlreadyExistsError,
    PrinterNotFoundError,
    PrinterOperationError,
    AdminPrivilegesError,
    PrinterStatus,
    create_printer,
    delete_printer,
    printer_exists,
    list_printers,
)

__all__ = [
    "VirtualPrinterAPI",
    "PrinterInfo",
    "VirtualPrinterException",
    "PrinterAlreadyExistsError",
    "PrinterNotFoundError",
    "PrinterOperationError",
    "AdminPrivilegesError",
    "PrinterStatus",
    "create_printer",
    "delete_printer",
    "printer_exists",
    "list_printers",
]

__version__ = "1.0.0"
