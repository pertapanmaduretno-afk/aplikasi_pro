"""Constants Module

Application-wide constants and configuration values.
"""

APP_NAME = "Virtual Printer"
APP_VERSION = "1.0.0"
APP_AUTHOR = "Virtual Printer Team"

PRINTER_PORT = "VPRINTER:"
DEFAULT_PRINTER_NAME = "Virtual Printer"

SPOOL_PATH = r"C:\Windows\System32\spool\PRINTERS"
CONFIG_DIR = "config"
LOG_DIR = "logs"

SUPPORTED_FORMATS = [
    "PDF",
    "PostScript",
    "PCL",
    "XPS"
]

MEDIA_TYPES = [
    "Letter",
    "A4",
    "Legal",
    "A3",
    "Tabloid"
]

JOB_STATUS = {
    'PENDING': 0,
    'PROCESSING': 1,
    'COMPLETED': 2,
    'FAILED': 3,
    'CANCELLED': 4
}
