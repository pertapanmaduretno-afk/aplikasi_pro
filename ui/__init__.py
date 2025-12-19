"""
UI Package for Virtual Printer Manager

This package contains all the UI components for the virtual printer management application.
"""

from .styles import ThemeManager, GridManager, theme
from .config_manager import ConfigManager, config_manager
from .printer_selector import PrinterSelector
from .preview_window import PreviewWindow
from .app import PrinterApp

__version__ = "1.0.0"
__all__ = [
    'ThemeManager',
    'GridManager', 
    'theme',
    'ConfigManager',
    'config_manager',
    'PrinterSelector',
    'PreviewWindow',
    'PrinterApp'
]
