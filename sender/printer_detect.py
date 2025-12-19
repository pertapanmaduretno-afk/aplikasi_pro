"""
Printer Detection Module
Detects connected printers, identifies manufacturer/model, and gets capabilities
"""

import os
import re
import subprocess
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass
from enum import Enum

try:
    import winreg
    import wmi
    WINDOWS_API_AVAILABLE = True
except ImportError:
    WINDOWS_API_AVAILABLE = False
    # Mock implementations for development/testing
    winreg = None
    wmi = None

from core.spooler_api import SpoolerAPI
from utils.logging import get_logger


class PrinterType(Enum):
    """Printer type classification"""
    EPSON = "epson"
    CANON = "canon"
    HP = "hp"
    BROTHER = "brother"
    LEXMARK = "lexmark"
    UNKNOWN = "unknown"


@dataclass
class PrinterModel:
    """Information about a printer model"""
    name: str
    manufacturer: str
    model: str
    printer_type: PrinterType
    connection_type: str  # USB, Network, etc.
    capabilities: Dict[str, any]
    driver_name: str
    port_name: str


class PrinterDetector:
    """Detects and identifies connected printers"""
    
    def __init__(self):
        self.logger = get_logger()
        self.spooler_api = SpoolerAPI()
        
        # Known manufacturer patterns for detection
        self.manufacturer_patterns = {
            PrinterType.EPSON: [
                r'.*epson.*', r'.*emp.*', r'.*stylus.*', r'.*workforce.*', 
                r'.*expression.*', r'.*vs.*', r'.*tm-.*', r'.*lx-.*'
            ],
            PrinterType.CANON: [
                r'.*canon.*', r'.*pixma.*', r'.*maxify.*', r'.*imageclass.*',
                r'.*imageformula.*', r'.*selphy.*', r'.*tr.*', r'.*ts.*'
            ],
            PrinterType.HP: [
                r'.*hp.*', r'.*hewlett.*packard.*', r'.*officejet.*', 
                r'.*photosmart.*', r'.*deskjet.*', r'.*laserjet.*', r'.*designjet.*'
            ],
            PrinterType.BROTHER: [
                r'.*brother.*', r'.*hl.*', r'.*mfc.*', r'.*dcp.*', r'.*pt.*'
            ],
            PrinterType.LEXMARK: [
                r'.*lexmark.*', r'.*x.*', r'.*z.*', r'.*c.*', r'.*e.*'
            ]
        }
        
        # Media size mappings
        self.media_sizes = {
            'A4': {'width': 210, 'height': 297},  # mm
            'A3': {'width': 297, 'height': 420},
            'Letter': {'width': 215.9, 'height': 279.4},
            'Legal': {'width': 215.9, 'height': 355.6},
            'A5': {'width': 148, 'height': 210},
            'A6': {'width': 105, 'height': 148}
        }
    
    def list_available_printers(self) -> List[PrinterModel]:
        """
        Get list of all available printers with their information
        
        Returns:
            List of PrinterModel objects
        """
        try:
            printer_models = []
            raw_printers = self.spooler_api.get_printer_list()
            
            for raw_printer in raw_printers:
                try:
                    printer_model = self._build_printer_model(raw_printer)
                    if printer_model:
                        printer_models.append(printer_model)
                except Exception as e:
                    self.logger.log_error("PRINTER_DETECTION_FAILED", f"Failed to detect printer {raw_printer.name}", e)
                    continue
            
            self.logger.log_critical_error("PRINTER_DETECTION", f"Found {len(printer_models)} printers")
            return printer_models
            
        except Exception as e:
            self.logger.log_error("PRINTER_LIST_FAILED", "Failed to get printer list", e)
            return []
    
    def detect_printer_model(self, printer_name: str) -> Optional[Dict[str, any]]:
        """
        Detect detailed model information for a specific printer
        
        Args:
            printer_name: Name of the printer
            
        Returns:
            Dictionary with model information or None if detection fails
        """
        try:
            # Get basic info from spooler
            printer_status = self.spooler_api.get_printer_status(printer_name)
            
            # Get detailed info from registry/WMI
            model_info = self._get_detailed_printer_info(printer_name)
            
            if not model_info:
                return None
            
            # Classify printer type
            printer_type = self._classify_printer_type(model_info)
            
            # Get capabilities
            capabilities = self._get_printer_capabilities(printer_name, model_info)
            
            result = {
                'name': printer_name,
                'manufacturer': model_info.get('manufacturer', 'Unknown'),
                'model': model_info.get('model', 'Unknown'),
                'type': printer_type.value,
                'connection_type': model_info.get('connection_type', 'Unknown'),
                'driver_name': model_info.get('driver_name', 'Unknown'),
                'port_name': model_info.get('port_name', 'Unknown'),
                'capabilities': capabilities,
                'status': printer_status.get('status', 'Unknown')
            }
            
            self.logger.log_printer_detection(printer_name, result, printer_type.value)
            return result
            
        except Exception as e:
            self.logger.log_error("MODEL_DETECTION_FAILED", f"Failed to detect model for {printer_name}", e)
            return None
    
    def is_epson(self, printer_name: str) -> bool:
        """
        Check if printer is an Epson
        
        Args:
            printer_name: Name of the printer
            
        Returns:
            True if printer is detected as Epson
        """
        return self._check_printer_type(printer_name, PrinterType.EPSON)
    
    def is_canon(self, printer_name: str) -> bool:
        """
        Check if printer is a Canon
        
        Args:
            printer_name: Name of the printer
            
        Returns:
            True if printer is detected as Canon
        """
        return self._check_printer_type(printer_name, PrinterType.CANON)
    
    def get_printer_capabilities(self, printer_name: str) -> Dict[str, any]:
        """
        Get detailed capabilities of a specific printer
        
        Args:
            printer_name: Name of the printer
            
        Returns:
            Dictionary with printer capabilities
        """
        try:
            model_info = self.detect_printer_model(printer_name)
            if model_info:
                return model_info.get('capabilities', {})
            
            # Fallback to basic detection
            return self._get_basic_capabilities(printer_name)
            
        except Exception as e:
            self.logger.log_error("CAPABILITY_DETECTION_FAILED", f"Failed to get capabilities for {printer_name}", e)
            return {}
    
    def _build_printer_model(self, raw_printer) -> Optional[PrinterModel]:
        """Build PrinterModel from raw printer info"""
        try:
            # Get detailed info
            model_info = self.detect_printer_model(raw_printer.name)
            
            if not model_info:
                return None
            
            return PrinterModel(
                name=raw_printer.name,
                manufacturer=model_info.get('manufacturer', 'Unknown'),
                model=model_info.get('model', 'Unknown'),
                printer_type=PrinterType(model_info.get('type', 'unknown')),
                connection_type=model_info.get('connection_type', 'Unknown'),
                capabilities=model_info.get('capabilities', {}),
                driver_name=model_info.get('driver_name', raw_printer.driver_name),
                port_name=model_info.get('port_name', raw_printer.port_name)
            )
            
        except Exception as e:
            self.logger.log_error("MODEL_BUILD_FAILED", f"Failed to build model for {raw_printer.name}", e)
            return None
    
    def _get_detailed_printer_info(self, printer_name: str) -> Optional[Dict[str, any]]:
        """Get detailed printer information from registry or WMI"""
        try:
            # Try WMI first
            if WINDOWS_API_AVAILABLE and wmi:
                info = self._get_wmi_info(printer_name)
                if info:
                    return info
            
            # Fallback to registry
            if WINDOWS_API_AVAILABLE and winreg:
                info = self._get_registry_info(printer_name)
                if info:
                    return info
            
            # Fallback to basic info
            return self._get_basic_printer_info(printer_name)
            
        except Exception as e:
            self.logger.log_error("DETAILED_INFO_FAILED", f"Failed to get detailed info for {printer_name}", e)
            return None
    
    def _get_wmi_info(self, printer_name: str) -> Optional[Dict[str, any]]:
        """Get printer info using WMI"""
        try:
            c = wmi.WMI()
            for printer in c.Win32_Printer():
                if printer.Name == printer_name or printer_name in printer.Name:
                    return {
                        'manufacturer': getattr(printer, 'DriverName', 'Unknown'),
                        'model': getattr(printer, 'Default', 'Unknown'),
                        'connection_type': self._determine_connection_type(printer),
                        'driver_name': getattr(printer, 'DriverName', 'Unknown'),
                        'port_name': getattr(printer, 'PortName', 'Unknown')
                    }
            return None
        except Exception as e:
            self.logger.log_error("WMI_INFO_FAILED", f"WMI info failed for {printer_name}", e)
            return None
    
    def _get_registry_info(self, printer_name: str) -> Optional[Dict[str, any]]:
        """Get printer info from Windows registry"""
        try:
            info = {}
            
            # Open registry key for printers
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, 
                               r"SYSTEM\CurrentControlSet\Control\Print\Printers") as key:
                
                # Search for printer subkey
                i = 0
                while True:
                    try:
                        subkey_name = winreg.EnumKey(key, i)
                        subkey_path = rf"SYSTEM\CurrentControlSet\Control\Print\Printers\{subkey_name}"
                        
                        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, subkey_path) as subkey:
                            # Try to match printer name
                            try:
                                printer_name_data = winreg.QueryValueEx(subkey, "Name")[0]
                                if printer_name in printer_name_data or subkey_name in printer_name:
                                    
                                    # Get driver info
                                    try:
                                        driver_name = winreg.QueryValueEx(subkey, "Driver")[0]
                                        info['driver_name'] = driver_name
                                    except:
                                        pass
                                    
                                    # Get port info
                                    try:
                                        port_name = winreg.QueryValueEx(subkey, "Port")[0]
                                        info['port_name'] = port_name
                                    except:
                                        pass
                                    
                                    info['registry_key'] = subkey_name
                                    break
                                    
                            except FileNotFoundError:
                                pass
                                
                    except OSError:
                        break
                    
                    i += 1
            
            return info if info else None
            
        except Exception as e:
            self.logger.log_error("REGISTRY_INFO_FAILED", f"Registry info failed for {printer_name}", e)
            return None
    
    def _get_basic_printer_info(self, printer_name: str) -> Dict[str, any]:
        """Get basic printer info from available sources"""
        return {
            'manufacturer': self._extract_manufacturer_from_name(printer_name),
            'model': 'Unknown',
            'connection_type': 'Unknown',
            'driver_name': 'Unknown',
            'port_name': 'Unknown'
        }
    
    def _classify_printer_type(self, model_info: Dict[str, any]) -> PrinterType:
        """Classify printer type based on manufacturer and model"""
        # Check manufacturer field
        manufacturer = model_info.get('manufacturer', '').lower()
        driver_name = model_info.get('driver_name', '').lower()
        printer_name = model_info.get('name', '').lower()
        
        # Combine all text for pattern matching
        text_to_search = f"{manufacturer} {driver_name} {printer_name}"
        
        for printer_type, patterns in self.manufacturer_patterns.items():
            for pattern in patterns:
                if re.match(pattern, text_to_search, re.IGNORECASE):
                    return printer_type
        
        return PrinterType.UNKNOWN
    
    def _check_printer_type(self, printer_name: str, target_type: PrinterType) -> bool:
        """Check if printer matches a specific type"""
        try:
            model_info = self.detect_printer_model(printer_name)
            if not model_info:
                return False
            
            detected_type = PrinterType(model_info.get('type', 'unknown'))
            return detected_type == target_type
            
        except Exception as e:
            self.logger.log_error("TYPE_CHECK_FAILED", f"Failed to check type for {printer_name}", e)
            return False
    
    def _get_printer_capabilities(self, printer_name: str, model_info: Dict[str, any]) -> Dict[str, any]:
        """Get printer capabilities"""
        try:
            capabilities = {
                'media_sizes': list(self.media_sizes.keys()),
                'color_support': True,
                'duplex_support': False,
                'resolution_dpi': 300,
                'max_print_width': 210,  # mm
                'max_print_height': 297  # mm
            }
            
            # Try to get more detailed capabilities
            if WINDOWS_API_AVAILABLE and wmi:
                detailed_caps = self._get_wmi_capabilities(printer_name)
                if detailed_caps:
                    capabilities.update(detailed_caps)
            
            return capabilities
            
        except Exception as e:
            self.logger.log_error("CAPABILITY_GET_FAILED", f"Failed to get capabilities for {printer_name}", e)
            return {}
    
    def _get_basic_capabilities(self, printer_name: str) -> Dict[str, any]:
        """Get basic capabilities without detailed detection"""
        return {
            'media_sizes': ['A4', 'Letter'],
            'color_support': True,
            'duplex_support': False,
            'resolution_dpi': 300
        }
    
    def _get_wmi_capabilities(self, printer_name: str) -> Optional[Dict[str, any]]:
        """Get detailed capabilities using WMI"""
        try:
            c = wmi.WMI()
            for printer in c.Win32_Printer():
                if printer.Name == printer_name or printer_name in printer.Name:
                    caps = {
                        'color_support': not getattr(printer, 'Monochrome', True),
                        'duplex_support': bool(getattr(printer, 'Duplex', False)),
                    }
                    return caps
            return None
        except Exception as e:
            self.logger.log_error("WMI_CAPABILITIES_FAILED", f"WMI capabilities failed for {printer_name}", e)
            return None
    
    def _determine_connection_type(self, printer) -> str:
        """Determine printer connection type"""
        try:
            port_name = getattr(printer, 'PortName', '').upper()
            
            if any(usb in port_name for usb in ['USB', 'UBS']):
                return 'USB'
            elif any(net in port_name for net in ['TCP', 'IP', 'NETWORK']):
                return 'Network'
            elif 'LPT' in port_name:
                return 'Parallel'
            elif any(serial in port_name for serial in ['COM', 'SERIAL']):
                return 'Serial'
            else:
                return 'Unknown'
        except:
            return 'Unknown'
    
    def _extract_manufacturer_from_name(self, printer_name: str) -> str:
        """Extract manufacturer name from printer name"""
        name_lower = printer_name.lower()
        
        if 'epson' in name_lower:
            return 'Epson'
        elif 'canon' in name_lower:
            return 'Canon'
        elif 'hp' in name_lower or 'hewlett' in name_lower:
            return 'HP'
        elif 'brother' in name_lower:
            return 'Brother'
        elif 'lexmark' in name_lower:
            return 'Lexmark'
        else:
            return 'Unknown'