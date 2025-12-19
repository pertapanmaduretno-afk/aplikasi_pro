import tkinter as tk
from tkinter import ttk, messagebox
import logging
import platform
from typing import List, Callable, Optional
import subprocess
import json
import os

class PrinterSelector:
    """Widget for selecting and managing printers"""
    
    def __init__(self, parent, callback: Optional[Callable[[str], None]] = None):
        """Initialize printer selector
        
        Args:
            parent: Parent widget
            callback: Optional callback function called when printer selection changes
        """
        self.parent = parent
        self.callback = callback
        self.selected_printer = ""
        self.logger = logging.getLogger(__name__)
        
        # Store printer list
        self.available_printers = []
        
        self._create_widgets()
        self.refresh_printer_list()
    
    def _create_widgets(self):
        """Create the printer selection widgets"""
        # Main container
        self.frame = ttk.Frame(self.parent)
        
        # Label
        self.label = ttk.Label(self.frame, text="Select Printer:", style='Heading.TLabel')
        self.label.grid(row=0, column=0, sticky='w', pady=(0, 5))
        
        # Dropdown frame
        dropdown_frame = ttk.Frame(self.frame)
        dropdown_frame.grid(row=1, column=0, sticky='ew')
        
        # Printer dropdown
        self.printer_var = tk.StringVar()
        self.printer_combo = ttk.Combobox(
            dropdown_frame,
            textvariable=self.printer_var,
            state="readonly",
            width=40,
            font=('Segoe UI', 9),
            style='Modern.TCombobox'
        )
        self.printer_combo.grid(row=0, column=0, sticky='ew', padx=(0, 5))
        
        # Refresh button
        self.refresh_btn = ttk.Button(
            dropdown_frame,
            text="🔄 Refresh",
            command=self.refresh_printer_list,
            style='Secondary.TButton'
        )
        self.refresh_btn.grid(row=0, column=1)
        
        # Configure grid weights
        dropdown_frame.grid_columnconfigure(0, weight=1)
        
        # Status label
        self.status_label = ttk.Label(
            self.frame,
            text="",
            style='Status.TLabel'
        )
        self.status_label.grid(row=2, column=0, sticky='ew', pady=(5, 0))
        
        # Bind selection change
        self.printer_combo.bind('<<ComboboxSelected>>', self._on_printer_select)
        self.printer_combo.bind('<KeyRelease>', self._on_printer_type)
        
        # Configure main frame grid
        self.frame.grid_columnconfigure(0, weight=1)
    
    def _on_printer_select(self, event=None):
        """Handle printer selection change"""
        selected = self.printer_var.get()
        self.selected_printer = selected
        
        # Update status
        if selected:
            self.status_label.config(text=f"Selected: {selected}")
            self.logger.info(f"Printer selected: {selected}")
        else:
            self.status_label.config(text="No printer selected")
        
        # Call callback if provided
        if self.callback:
            try:
                self.callback(selected)
            except Exception as e:
                self.logger.error(f"Error in printer selection callback: {e}")
    
    def _on_printer_type(self, event=None):
        """Handle typing in the dropdown (for filtering)"""
        # This allows typing to filter the dropdown list
        current_text = self.printer_var.get()
        if current_text and current_text in self.available_printers:
            self.selected_printer = current_text
            if self.callback:
                try:
                    self.callback(current_text)
                except Exception as e:
                    self.logger.error(f"Error in printer selection callback: {e}")
    
    def refresh_printer_list(self) -> bool:
        """Refresh the list of available printers
        
        Returns:
            bool: True if successful, False otherwise
        """
        self.logger.info("Refreshing printer list...")
        self.status_label.config(text="Detecting printers...")
        self.parent.update()
        
        try:
            # Detect printers based on operating system
            if platform.system() == "Windows":
                printers = self._detect_windows_printers()
            elif platform.system() == "Darwin":  # macOS
                printers = self._detect_macos_printers()
            elif platform.system() == "Linux":
                printers = self._detect_linux_printers()
            else:
                printers = self._detect_fallback_printers()
            
            self.available_printers = printers
            
            # Update dropdown
            self.printer_combo['values'] = printers
            
            # Set status
            if printers:
                self.status_label.config(text=f"Found {len(printers)} printer(s)")
                self.logger.info(f"Found {len(printers)} printers: {printers}")
            else:
                self.status_label.config(text="No printers detected")
                self.logger.warning("No printers found")
            
            return True
            
        except Exception as e:
            error_msg = f"Error detecting printers: {e}"
            self.logger.error(error_msg)
            self.status_label.config(text="Error detecting printers")
            messagebox.showwarning("Printer Detection", error_msg)
            return False
    
    def _detect_windows_printers(self) -> List[str]:
        """Detect printers on Windows"""
        printers = []
        
        try:
            # Try using Windows Management Instrumentation (WMI)
            import winreg
            
            # Look in registry for installed printers
            printer_keys = [
                r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\Print\Printers",
                r"SOFTWARE\Microsoft\Windows\CurrentVersion\Print\Printers"
            ]
            
            for key_path in printer_keys:
                try:
                    key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key_path)
                    i = 0
                    while True:
                        try:
                            printer_name = winreg.EnumValue(key, i)[0]
                            if printer_name and printer_name not in printers:
                                # Filter out system printers
                                if not any(x in printer_name.lower() for x in 
                                         ['microsoft print to pdf', 'fax', 'xps']):
                                    printers.append(printer_name)
                            i += 1
                        except OSError:
                            break
                    winreg.CloseKey(key)
                except FileNotFoundError:
                    continue
                except Exception as e:
                    self.logger.debug(f"Registry error: {e}")
                    continue
                    
        except ImportError:
            self.logger.debug("winreg not available")
        
        # Add common virtual printers
        common_printers = [
            "Microsoft Print to PDF",
            "Microsoft XPS Document Writer",
            "Fax",
            "OneNote",
            "Send To OneNote 2016"
        ]
        
        for printer in common_printers:
            if printer not in printers:
                printers.append(printer)
        
        # Try using subprocess as backup
        try:
            result = subprocess.run(
                ['wmic', 'printer', 'get', 'name'],
                capture_output=True, text=True, timeout=10
            )
            if result.returncode == 0:
                lines = result.stdout.strip().split('\n')[1:]  # Skip header
                for line in lines:
                    line = line.strip()
                    if line and line not in printers:
                        printers.append(line)
        except (subprocess.TimeoutExpired, FileNotFoundError, Exception) as e:
            self.logger.debug(f"WMIC command failed: {e}")
        
        return sorted(list(set(printers)))  # Remove duplicates and sort
    
    def _detect_macos_printers(self) -> List[str]:
        """Detect printers on macOS"""
        printers = []
        
        try:
            # Use lpstat command
            result = subprocess.run(
                ['lpstat', '-p'],
                capture_output=True, text=True, timeout=10
            )
            if result.returncode == 0:
                lines = result.stdout.strip().split('\n')
                for line in lines:
                    if line.startswith('printer '):
                        parts = line.split()
                        if len(parts) >= 2:
                            printer_name = parts[1]
                            printers.append(printer_name)
                            
        except (subprocess.TimeoutExpired, FileNotFoundError, Exception) as e:
            self.logger.debug(f"lpstat command failed: {e}")
        
        # Add macOS virtual printers
        virtual_printers = [
            "Print to PDF",
            "Print to iCloud",
            "Send to Books"
        ]
        
        for printer in virtual_printers:
            if printer not in printers:
                printers.append(printer)
        
        return sorted(printers)
    
    def _detect_linux_printers(self) -> List[str]:
        """Detect printers on Linux"""
        printers = []
        
        try:
            # Try using lpstat
            result = subprocess.run(
                ['lpstat', '-p'],
                capture_output=True, text=True, timeout=10
            )
            if result.returncode == 0:
                lines = result.stdout.strip().split('\n')
                for line in lines:
                    if line.startswith('printer '):
                        parts = line.split()
                        if len(parts) >= 2:
                            printer_name = parts[1]
                            printers.append(printer_name)
        except (subprocess.TimeoutExpired, FileNotFoundError, Exception) as e:
            self.logger.debug(f"lpstat command failed: {e}")
        
        # Add Linux virtual printers
        virtual_printers = [
            "Print to PDF",
            "CUPS-PDF",
            "Virtual PDF Printer"
        ]
        
        for printer in virtual_printers:
            if printer not in printers:
                printers.append(printer)
        
        return sorted(printers)
    
    def _detect_fallback_printers(self) -> List[str]:
        """Fallback printer detection for unknown systems"""
        return [
            "Generic Printer",
            "Virtual PDF Printer",
            "Print to File"
        ]
    
    def get_selected_printer(self) -> str:
        """Get the currently selected printer name
        
        Returns:
            str: Selected printer name or empty string
        """
        return self.selected_printer
    
    def set_selected_printer(self, printer_name: str) -> bool:
        """Set the selected printer by name
        
        Args:
            printer_name: Name of printer to select
            
        Returns:
            bool: True if successful, False if printer not found
        """
        if printer_name in self.available_printers:
            self.printer_var.set(printer_name)
            self.selected_printer = printer_name
            self._on_printer_select()
            return True
        return False
    
    def get_available_printers(self) -> List[str]:
        """Get list of all available printers
        
        Returns:
            List of printer names
        """
        return self.available_printers.copy()
    
    def bind_printer_change_callback(self, callback: Callable[[str], None]):
        """Bind a callback function for printer selection changes
        
        Args:
            callback: Function that receives the new printer name
        """
        self.callback = callback
    
    def add_virtual_printer(self, printer_name: str) -> bool:
        """Add a virtual printer to the list
        
        Args:
            printer_name: Name of virtual printer to add
            
        Returns:
            bool: True if added successfully
        """
        if printer_name and printer_name not in self.available_printers:
            self.available_printers.append(printer_name)
            self.available_printers.sort()
            self.printer_combo['values'] = self.available_printers
            self.logger.info(f"Added virtual printer: {printer_name}")
            return True
        return False
    
    def remove_virtual_printer(self, printer_name: str) -> bool:
        """Remove a virtual printer from the list
        
        Args:
            printer_name: Name of virtual printer to remove
            
        Returns:
            bool: True if removed successfully
        """
        if printer_name in self.available_printers:
            self.available_printers.remove(printer_name)
            self.printer_combo['values'] = self.available_printers
            self.logger.info(f"Removed virtual printer: {printer_name}")
            return True
        return False
    
    def pack(self, **kwargs):
        """Pack the widget (forward to frame)"""
        self.frame.pack(**kwargs)
    
    def grid(self, **kwargs):
        """Grid the widget (forward to frame)"""
        self.frame.grid(**kwargs)
    
    def place(self, **kwargs):
        """Place the widget (forward to frame)"""
        self.frame.place(**kwargs)
