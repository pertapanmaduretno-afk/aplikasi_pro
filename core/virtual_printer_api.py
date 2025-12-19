"""
Virtual Printer API Wrapper

A Python wrapper for creating, managing, and interacting with virtual printers
on Windows systems (Windows 10 & 11). Provides a high-level interface to PowerShell
scripts and WMI operations.
"""

import os
import sys
import platform
import subprocess
import logging
import json
from typing import Dict, List, Optional, Tuple
from pathlib import Path
from dataclasses import dataclass, asdict
from enum import Enum


class PrinterStatus(Enum):
    """Enum for printer status codes."""
    UNKNOWN = -1
    IDLE = 0
    PRINTING = 1
    ERROR = 2
    DELETING = 3
    STOPPED = 4


class VirtualPrinterException(Exception):
    """Base exception for virtual printer operations."""
    pass


class PrinterAlreadyExistsError(VirtualPrinterException):
    """Raised when attempting to create a printer that already exists."""
    pass


class PrinterNotFoundError(VirtualPrinterException):
    """Raised when a printer is not found."""
    pass


class PrinterOperationError(VirtualPrinterException):
    """Raised when a printer operation fails."""
    pass


class AdminPrivilegesError(VirtualPrinterException):
    """Raised when the script requires admin privileges but doesn't have them."""
    pass


@dataclass
class PrinterInfo:
    """Data class for printer information."""
    name: str
    driver: str
    port: str
    status: str
    is_shared: bool
    is_published: bool
    capabilities: Optional[List[str]] = None
    default: bool = False

    def to_dict(self) -> Dict:
        """Convert to dictionary."""
        return asdict(self)

    def to_json(self) -> str:
        """Convert to JSON string."""
        return json.dumps(self.to_dict())


class VirtualPrinterAPI:
    """
    Python wrapper for virtual printer operations.
    
    Provides methods to create, delete, and query virtual printers on Windows systems.
    Uses PowerShell scripts and WMI for operations.
    """

    # Default printer name
    DEFAULT_PRINTER_NAME = "Virtual Custom Printer"
    DEFAULT_PORT_NAME = "VirtualPort:"

    def __init__(
        self,
        printer_name: str = DEFAULT_PRINTER_NAME,
        scripts_path: Optional[str] = None,
        enable_logging: bool = True
    ):
        """
        Initialize the Virtual Printer API.

        Args:
            printer_name: Name of the virtual printer to manage
            scripts_path: Path to the PowerShell scripts directory
            enable_logging: Whether to enable logging
        """
        self.printer_name = printer_name
        self.scripts_path = self._resolve_scripts_path(scripts_path)
        
        # Set up logging
        self.logger = self._setup_logging() if enable_logging else logging.getLogger(__name__)
        
        # Validate platform
        self._validate_platform()
        
        self.logger.info(f"Virtual Printer API initialized for printer: {self.printer_name}")

    @staticmethod
    def _setup_logging() -> logging.Logger:
        """Set up logging configuration."""
        logger = logging.getLogger("VirtualPrinterAPI")
        
        if not logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            handler.setFormatter(formatter)
            logger.addHandler(handler)
            logger.setLevel(logging.INFO)
        
        return logger

    def _resolve_scripts_path(self, provided_path: Optional[str]) -> Path:
        """
        Resolve the path to the PowerShell scripts.

        Args:
            provided_path: Optionally provided path to scripts

        Returns:
            Path to the scripts directory
        """
        if provided_path:
            scripts_dir = Path(provided_path)
            if scripts_dir.exists():
                return scripts_dir
            raise VirtualPrinterException(f"Scripts path not found: {provided_path}")
        
        # Try to find scripts in common locations
        current_dir = Path(__file__).parent.parent
        scripts_dir = current_dir / "installer"
        
        if scripts_dir.exists():
            return scripts_dir
        
        raise VirtualPrinterException(
            f"Scripts directory not found. Please provide scripts_path parameter."
        )

    def _validate_platform(self) -> None:
        """Validate that we're running on a Windows system."""
        if platform.system() != "Windows":
            raise VirtualPrinterException(
                f"Virtual Printer API only supports Windows. "
                f"Current platform: {platform.system()}"
            )
        
        # Check for Windows 10 or later
        try:
            release = platform.release()
            major_version = int(platform.version().split('.')[0])
            if major_version < 10:
                raise VirtualPrinterException(
                    f"Windows 10 or later is required. "
                    f"Current version: {platform.version()}"
                )
        except (ValueError, IndexError) as e:
            self.logger.warning(f"Could not fully validate Windows version: {e}")

    def _run_powershell_script(
        self,
        script_name: str,
        parameters: Optional[Dict[str, str]] = None
    ) -> Tuple[int, str, str]:
        """
        Execute a PowerShell script.

        Args:
            script_name: Name of the PowerShell script (without .ps1)
            parameters: Dictionary of parameters to pass to the script

        Returns:
            Tuple of (return_code, stdout, stderr)

        Raises:
            VirtualPrinterException: If script execution fails
        """
        script_path = self.scripts_path / f"{script_name}.ps1"
        
        if not script_path.exists():
            raise VirtualPrinterException(f"Script not found: {script_path}")
        
        # Build PowerShell command
        # Use -ExecutionPolicy Bypass to allow running unsigned scripts
        cmd = [
            "powershell.exe",
            "-ExecutionPolicy", "Bypass",
            "-File", str(script_path)
        ]
        
        # Add parameters
        if parameters:
            for key, value in parameters.items():
                cmd.extend([f"-{key}", str(value)])
        
        self.logger.debug(f"Executing PowerShell script: {script_name}")
        self.logger.debug(f"Command: {' '.join(cmd)}")
        
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=60
            )
            
            self.logger.debug(f"Script return code: {result.returncode}")
            
            if result.stdout:
                self.logger.debug(f"STDOUT: {result.stdout}")
            if result.stderr:
                self.logger.debug(f"STDERR: {result.stderr}")
            
            return result.returncode, result.stdout, result.stderr
        
        except subprocess.TimeoutExpired:
            raise VirtualPrinterException(
                f"PowerShell script execution timed out: {script_name}"
            )
        except Exception as e:
            raise VirtualPrinterException(
                f"Failed to execute PowerShell script: {str(e)}"
            )

    def _query_wmi(self, wmi_query: str) -> List[Dict]:
        """
        Execute a WMI query using PowerShell.

        Args:
            wmi_query: WMI query string

        Returns:
            List of dictionaries containing query results
        """
        ps_script = f"""
        $ErrorActionPreference = 'Stop'
        try {{
            $results = Get-WmiObject -Query "{wmi_query}"
            if ($results) {{
                foreach ($obj in @($results)) {{
                    $properties = @{{}}
                    foreach ($prop in $obj.PSObject.Properties) {{
                        $properties[$prop.Name] = $prop.Value
                    }}
                    $properties | ConvertTo-Json -Compress
                }}
            }}
        }}
        catch {{
            Write-Error "WMI query failed: $_"
            exit 1
        }}
        """
        
        cmd = [
            "powershell.exe",
            "-ExecutionPolicy", "Bypass",
            "-Command", ps_script
        ]
        
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=30
            )
            
            if result.returncode != 0:
                raise VirtualPrinterException(f"WMI query failed: {result.stderr}")
            
            results = []
            for line in result.stdout.strip().split('\n'):
                if line.strip():
                    try:
                        results.append(json.loads(line))
                    except json.JSONDecodeError:
                        pass
            
            return results
        
        except subprocess.TimeoutExpired:
            raise VirtualPrinterException("WMI query timed out")
        except Exception as e:
            raise VirtualPrinterException(f"WMI query execution failed: {str(e)}")

    def create_virtual_printer(
        self,
        name: Optional[str] = None,
        port_type: str = "FILE:"
    ) -> bool:
        """
        Create a virtual printer.

        Args:
            name: Name for the printer (uses self.printer_name if not provided)
            port_type: Type of port to use (default: "FILE:")

        Returns:
            True if successful

        Raises:
            PrinterAlreadyExistsError: If printer already exists
            AdminPrivilegesError: If admin privileges are required but not available
            PrinterOperationError: If creation fails
        """
        name = name or self.printer_name
        
        self.logger.info(f"Creating virtual printer: {name}")
        
        # Check if printer already exists
        if self.check_printer_exists(name):
            raise PrinterAlreadyExistsError(
                f"Printer '{name}' already exists. Use delete_virtual_printer() first."
            )
        
        # Run installation script
        parameters = {
            "PrinterName": name,
            "PortName": port_type
        }
        
        try:
            return_code, stdout, stderr = self._run_powershell_script(
                "install_printer",
                parameters
            )
            
            if return_code == 0:
                self.logger.info(f"Successfully created virtual printer: {name}")
                return True
            else:
                if "Administrator" in stderr or "admin" in stderr.lower():
                    raise AdminPrivilegesError(
                        "Administrator privileges are required to create a printer."
                    )
                raise PrinterOperationError(
                    f"Failed to create printer '{name}': {stderr}"
                )
        
        except VirtualPrinterException:
            raise
        except Exception as e:
            raise PrinterOperationError(f"Unexpected error creating printer: {str(e)}")

    def delete_virtual_printer(
        self,
        name: Optional[str] = None,
        remove_port: bool = True
    ) -> bool:
        """
        Delete a virtual printer.

        Args:
            name: Name of the printer to delete (uses self.printer_name if not provided)
            remove_port: Whether to also remove the associated port

        Returns:
            True if successful

        Raises:
            PrinterNotFoundError: If printer doesn't exist
            AdminPrivilegesError: If admin privileges are required but not available
            PrinterOperationError: If deletion fails
        """
        name = name or self.printer_name
        
        self.logger.info(f"Deleting virtual printer: {name}")
        
        # Check if printer exists
        if not self.check_printer_exists(name):
            raise PrinterNotFoundError(f"Printer '{name}' not found.")
        
        # Run uninstallation script
        parameters = {
            "PrinterName": name,
            "RemovePort": str(remove_port).lower()
        }
        
        try:
            return_code, stdout, stderr = self._run_powershell_script(
                "uninstall_printer",
                parameters
            )
            
            if return_code == 0:
                self.logger.info(f"Successfully deleted virtual printer: {name}")
                return True
            else:
                if "Administrator" in stderr or "admin" in stderr.lower():
                    raise AdminPrivilegesError(
                        "Administrator privileges are required to delete a printer."
                    )
                raise PrinterOperationError(
                    f"Failed to delete printer '{name}': {stderr}"
                )
        
        except VirtualPrinterException:
            raise
        except Exception as e:
            raise PrinterOperationError(f"Unexpected error deleting printer: {str(e)}")

    def check_printer_exists(self, name: Optional[str] = None) -> bool:
        """
        Check if a printer exists.

        Args:
            name: Name of the printer (uses self.printer_name if not provided)

        Returns:
            True if printer exists, False otherwise
        """
        name = name or self.printer_name
        
        try:
            wmi_query = f"SELECT * FROM Win32_Printer WHERE Name='{name}'"
            results = self._query_wmi(wmi_query)
            return len(results) > 0
        except Exception as e:
            self.logger.warning(f"Error checking printer existence: {str(e)}")
            return False

    def list_all_printers(self) -> List[str]:
        """
        List all available printers.

        Returns:
            List of printer names
        """
        try:
            wmi_query = "SELECT Name FROM Win32_Printer"
            results = self._query_wmi(wmi_query)
            printer_names = [result.get("Name", "Unknown") for result in results]
            self.logger.info(f"Found {len(printer_names)} printers")
            return printer_names
        except Exception as e:
            self.logger.error(f"Error listing printers: {str(e)}")
            return []

    def get_printer_info(self, name: Optional[str] = None) -> Optional[PrinterInfo]:
        """
        Get detailed information about a printer.

        Args:
            name: Name of the printer (uses self.printer_name if not provided)

        Returns:
            PrinterInfo object if printer exists, None otherwise
        """
        name = name or self.printer_name
        
        try:
            wmi_query = f"SELECT * FROM Win32_Printer WHERE Name='{name}'"
            results = self._query_wmi(wmi_query)
            
            if not results:
                self.logger.warning(f"Printer '{name}' not found")
                return None
            
            printer_data = results[0]
            
            # Map WMI properties to PrinterInfo
            info = PrinterInfo(
                name=printer_data.get("Name", name),
                driver=printer_data.get("DriverName", "Unknown"),
                port=printer_data.get("PortName", "Unknown"),
                status=printer_data.get("Status", "Unknown"),
                is_shared=printer_data.get("Shared", False),
                is_published=printer_data.get("Published", False),
                default=(printer_data.get("Default", False) == "True")
            )
            
            self.logger.info(f"Retrieved info for printer: {name}")
            return info
        
        except Exception as e:
            self.logger.error(f"Error getting printer info: {str(e)}")
            return None

    def get_default_printer(self) -> Optional[str]:
        """
        Get the name of the default printer.

        Returns:
            Name of the default printer or None
        """
        try:
            wmi_query = "SELECT Name FROM Win32_Printer WHERE Default=True"
            results = self._query_wmi(wmi_query)
            
            if results:
                default_printer = results[0].get("Name", None)
                self.logger.info(f"Default printer: {default_printer}")
                return default_printer
            
            return None
        except Exception as e:
            self.logger.warning(f"Error getting default printer: {str(e)}")
            return None

    def set_default_printer(self, name: Optional[str] = None) -> bool:
        """
        Set a printer as the default printer.

        Args:
            name: Name of the printer (uses self.printer_name if not provided)

        Returns:
            True if successful

        Raises:
            PrinterNotFoundError: If printer doesn't exist
            PrinterOperationError: If operation fails
        """
        name = name or self.printer_name
        
        self.logger.info(f"Setting default printer to: {name}")
        
        if not self.check_printer_exists(name):
            raise PrinterNotFoundError(f"Printer '{name}' not found.")
        
        ps_script = f"""
        $ErrorActionPreference = 'Stop'
        try {{
            (Get-WmiObject -Query "SELECT * FROM Win32_Printer WHERE Name='{name}'").SetDefaultPrinter()
            exit 0
        }}
        catch {{
            Write-Error "Failed to set default printer: $_"
            exit 1
        }}
        """
        
        cmd = [
            "powershell.exe",
            "-ExecutionPolicy", "Bypass",
            "-Command", ps_script
        ]
        
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=30
            )
            
            if result.returncode == 0:
                self.logger.info(f"Successfully set default printer to: {name}")
                return True
            else:
                raise PrinterOperationError(f"Failed to set default printer: {result.stderr}")
        
        except subprocess.TimeoutExpired:
            raise PrinterOperationError("Operation timed out")
        except Exception as e:
            raise PrinterOperationError(f"Error setting default printer: {str(e)}")


# Module-level functions for convenience
def create_printer(
    name: str = VirtualPrinterAPI.DEFAULT_PRINTER_NAME,
    port_type: str = "FILE:"
) -> bool:
    """
    Create a virtual printer using default configuration.

    Args:
        name: Name for the printer
        port_type: Type of port to use

    Returns:
        True if successful
    """
    api = VirtualPrinterAPI()
    return api.create_virtual_printer(name, port_type)


def delete_printer(name: str = VirtualPrinterAPI.DEFAULT_PRINTER_NAME) -> bool:
    """
    Delete a virtual printer.

    Args:
        name: Name of the printer to delete

    Returns:
        True if successful
    """
    api = VirtualPrinterAPI()
    return api.delete_virtual_printer(name)


def printer_exists(name: str = VirtualPrinterAPI.DEFAULT_PRINTER_NAME) -> bool:
    """
    Check if a virtual printer exists.

    Args:
        name: Name of the printer to check

    Returns:
        True if printer exists
    """
    api = VirtualPrinterAPI()
    return api.check_printer_exists(name)


def list_printers() -> List[str]:
    """
    List all available printers.

    Returns:
        List of printer names
    """
    api = VirtualPrinterAPI()
    return api.list_all_printers()


if __name__ == "__main__":
    # Example usage
    if len(sys.argv) > 1 and sys.argv[1] == "demo":
        api = VirtualPrinterAPI()
        print(f"All printers: {api.list_all_printers()}")
        print(f"Default printer: {api.get_default_printer()}")
