"""
Windows Spooler API wrapper using pywin32
Provides low-level access to Windows printing system for RAW data transmission.
"""

import time
import ctypes
from ctypes import wintypes
from typing import Optional, Tuple, Dict, Any
from dataclasses import dataclass
from enum import Enum

try:
    import win32print
    import win32api
    import win32con
    WINDOWS_API_AVAILABLE = True
except ImportError:
    WINDOWS_API_AVAILABLE = False
    # Mock implementations for development/testing
    win32print = None
    win32api = None
    win32con = None

from utils.logging import get_logger


class JobStatus(Enum):
    """Print job status enumeration"""
    PAUSED = 1
    ERROR = 2
    DELETING = 3
    SPOOLING = 4
    PRINTING = 5
    OFFLINE = 6
    PAPERJAM = 7
    PAPEROUT = 8
    MANUALFEED = 9
    PAPERPROBLEM = 10
    OFFLINE_ = 11
    IOACTIVE = 12
    BUSY = 13
    PRINTING_ = 14
    OUTPUTBINFULL = 15
    NOTAVAILABLE = 16
    WAITING = 17
    PROCESSING = 18
    STAPCLED = 19
    ERROR_ = 20
    DOCKED = 21
    FORCEDOUTPUT = 22


@dataclass
class JobInfo:
    """Information about a print job"""
    job_id: int
    document_name: str
    status: JobStatus
    pages_printed: int = 0
    position: int = 0
    submitted_time: Optional[float] = None


@dataclass
class PrinterInfo:
    """Information about a printer"""
    name: str
    share_name: str = ""
    driver_name: str = ""
    port_name: str = ""
    comment: str = ""
    location: str = ""
    attributes: int = 0
    status: int = 0
    c_jobs: int = 0
    priority: int = 1


class SpoolerAPIError(Exception):
    """Exception raised by Spooler API operations"""
    pass


class SpoolerAPI:
    """Windows Spooler API wrapper for RAW print operations"""
    
    def __init__(self):
        self.logger = get_logger()
        
        if not WINDOWS_API_AVAILABLE:
            self.logger.log_error("WINDOWS_API_UNAVAILABLE", "pywin32 not available, using mock implementations")
            self._mock_mode = True
        else:
            self._mock_mode = False
    
    def send_raw_job(self, printer_name: str, job_data: bytes, doc_name: str, 
                    priority: int = 1) -> int:
        """
        Send RAW data to printer via Windows Spooler API
        
        Args:
            printer_name: Name of the target printer
            job_data: Raw print data bytes
            doc_name: Document name for job tracking
            priority: Job priority (1-99, default 1)
            
        Returns:
            Job ID assigned by the spooler
            
        Raises:
            SpoolerAPIError: If job submission fails
        """
        try:
            if self._mock_mode:
                return self._mock_send_raw_job(printer_name, job_data, doc_name)
            
            # Open printer
            handle = win32print.OpenPrinter(printer_name)
            try:
                # Create document info
                doc_info = (
                    doc_name,     # Document name
                    None,         # Output file
                    None          # Data type
                )
                
                # Start document
                job_handle = win32print.StartDocPrinter(handle, 1, doc_info)
                try:
                    # Start page
                    win32print.StartPagePrinter(handle)
                    
                    # Write RAW data
                    bytes_written = win32print.WritePrinter(handle, job_data)
                    
                    # End page
                    win32print.EndPagePrinter(handle)
                    
                    # End document
                    win32print.EndDocPrinter(handle)
                    
                    # Get job ID from handle
                    job_id = job_handle
                    
                    self.logger.log_spooler_api_call("send_raw_job", printer_name, True)
                    self.logger.log_job_sent(printer_name, job_id, doc_name, "QUEUED")
                    
                    return job_id
                    
                except Exception as e:
                    try:
                        win32print.EndDocPrinter(handle)
                    except:
                        pass
                    raise SpoolerAPIError(f"Failed to complete document: {e}")
                    
            finally:
                win32print.ClosePrinter(handle)
                
        except Exception as e:
            error_msg = f"Failed to send RAW job to {printer_name}: {e}"
            self.logger.log_spooler_api_call("send_raw_job", printer_name, False, str(e))
            self.logger.log_error("SPOOLER_SEND_FAILED", error_msg, e, f"Printer: {printer_name}")
            raise SpoolerAPIError(error_msg)
    
    def get_job_status(self, printer_name: str, job_id: int) -> JobInfo:
        """
        Get status of a specific print job
        
        Args:
            printer_name: Name of the printer
            job_id: Job ID to query
            
        Returns:
            JobInfo object with current status
            
        Raises:
            SpoolerAPIError: If status query fails
        """
        try:
            if self._mock_mode:
                return self._mock_get_job_status(printer_name, job_id)
            
            # Open printer
            handle = win32print.OpenPrinter(printer_name)
            try:
                # Get job information
                job_info = win32print.GetJob(handle, job_id, 2)
                
                # Convert to our format
                status_value = job_info.get('Status', 0)
                
                # Map Windows status to our enum
                if status_value & win32print.JOB_STATUS_PAUSED:
                    status = JobStatus.PAUSED
                elif status_value & win32print.JOB_STATUS_ERROR:
                    status = JobStatus.ERROR
                elif status_value & win32print.JOB_STATUS_OFFLINE:
                    status = JobStatus.OFFLINE
                elif status_value & win32print.JOB_STATUS_PAPERJAM:
                    status = JobStatus.PAPERJAM
                elif status_value & win32print.JOB_STATUS_PAPEROUT:
                    status = JobStatus.PAPEROUT
                elif status_value & win32print.JOB_STATUS_PRINTING:
                    status = JobStatus.PRINTING
                elif status_value & win32print.JOB_STATUS_COMPLETE:
                    status = JobStatus.SPOCLING  # Job completed
                else:
                    status = JobStatus.WAITING
                
                job_info_obj = JobInfo(
                    job_id=job_id,
                    document_name=job_info.get('Document', 'Unknown'),
                    status=status,
                    pages_printed=job_info.get('PagesPrinted', 0),
                    position=job_info.get('Position', 0)
                )
                
                self.logger.log_spooler_api_call("get_job_status", printer_name, True)
                return job_info_obj
                
            finally:
                win32print.ClosePrinter(handle)
                
        except Exception as e:
            error_msg = f"Failed to get job status for {printer_name}, job {job_id}: {e}"
            self.logger.log_spooler_api_call("get_job_status", printer_name, False, str(e))
            self.logger.log_error("SPOOLER_STATUS_FAILED", error_msg, e, f"Printer: {printer_name}, Job: {job_id}")
            raise SpoolerAPIError(error_msg)
    
    def cancel_job(self, printer_name: str, job_id: int) -> bool:
        """
        Cancel a print job
        
        Args:
            printer_name: Name of the printer
            job_id: Job ID to cancel
            
        Returns:
            True if successful, False otherwise
            
        Raises:
            SpoolerAPIError: If cancellation fails
        """
        try:
            if self._mock_mode:
                return self._mock_cancel_job(printer_name, job_id)
            
            # Open printer
            handle = win32print.OpenPrinter(printer_name)
            try:
                # Cancel job
                win32print.SetJob(handle, job_id, 0, None, win32print.JOB_CONTROL_CANCEL)
                
                self.logger.log_spooler_api_call("cancel_job", printer_name, True)
                self.logger.log_job_status(printer_name, job_id, "CANCELLED")
                return True
                
            finally:
                win32print.ClosePrinter(handle)
                
        except Exception as e:
            error_msg = f"Failed to cancel job {job_id} on {printer_name}: {e}"
            self.logger.log_spooler_api_call("cancel_job", printer_name, False, str(e))
            self.logger.log_error("SPOOLER_CANCEL_FAILED", error_msg, e, f"Printer: {printer_name}, Job: {job_id}")
            raise SpoolerAPIError(error_msg)
    
    def pause_job(self, printer_name: str, job_id: int) -> bool:
        """
        Pause a print job
        
        Args:
            printer_name: Name of the printer
            job_id: Job ID to pause
            
        Returns:
            True if successful, False otherwise
        """
        try:
            if self._mock_mode:
                return True
            
            handle = win32print.OpenPrinter(printer_name)
            try:
                win32print.SetJob(handle, job_id, 0, None, win32print.JOB_CONTROL_PAUSE)
                self.logger.log_job_status(printer_name, job_id, "PAUSED")
                return True
            finally:
                win32print.ClosePrinter(handle)
        except Exception as e:
            error_msg = f"Failed to pause job {job_id} on {printer_name}: {e}"
            self.logger.log_error("SPOOLER_PAUSE_FAILED", error_msg, e, f"Printer: {printer_name}, Job: {job_id}")
            return False
    
    def resume_job(self, printer_name: str, job_id: int) -> bool:
        """
        Resume a paused print job
        
        Args:
            printer_name: Name of the printer
            job_id: Job ID to resume
            
        Returns:
            True if successful, False otherwise
        """
        try:
            if self._mock_mode:
                return True
            
            handle = win32print.OpenPrinter(printer_name)
            try:
                win32print.SetJob(handle, job_id, 0, None, win32print.JOB_CONTROL_RESUME)
                self.logger.log_job_status(printer_name, job_id, "RESUMED")
                return True
            finally:
                win32print.ClosePrinter(handle)
        except Exception as e:
            error_msg = f"Failed to resume job {job_id} on {printer_name}: {e}"
            self.logger.log_error("SPOOLER_RESUME_FAILED", error_msg, e, f"Printer: {printer_name}, Job: {job_id}")
            return False
    
    def get_printer_list(self) -> list:
        """
        Get list of available printers
        
        Returns:
            List of PrinterInfo objects
        """
        try:
            if self._mock_mode:
                return self._mock_get_printer_list()
            
            printers = []
            for printer in win32print.EnumPrinters(win32print.PRINTER_ENUM_LOCAL | win32print.PRINTER_ENUM_CONNECTIONS):
                printer_info = PrinterInfo(
                    name=printer[2],
                    share_name=printer[1],
                    driver_name=printer[0],
                    comment=printer[7] if len(printer) > 7 else "",
                    location=printer[6] if len(printer) > 6 else "",
                    attributes=printer[3] if len(printer) > 3 else 0,
                    status=printer[4] if len(printer) > 4 else 0,
                    c_jobs=printer[5] if len(printer) > 5 else 0,
                    priority=printer[0] if len(printer) > 0 else 1
                )
                printers.append(printer_info)
            
            self.logger.log_spooler_api_call("get_printer_list", "system", True)
            return printers
            
        except Exception as e:
            error_msg = f"Failed to get printer list: {e}"
            self.logger.log_spooler_api_call("get_printer_list", "system", False, str(e))
            self.logger.log_error("SPOOLER_LIST_FAILED", error_msg, e)
            return []
    
    def get_printer_status(self, printer_name: str) -> Dict[str, Any]:
        """
        Get detailed printer status
        
        Args:
            printer_name: Name of the printer
            
        Returns:
            Dictionary with printer status information
        """
        try:
            if self._mock_mode:
                return {"status": "Ready", "jobs": 0, "paper": "Ready"}
            
            handle = win32print.OpenPrinter(printer_name)
            try:
                info = win32print.GetPrinter(handle, 2)
                return {
                    "name": info.get('pPrinterName', printer_name),
                    "status": info.get('Status', 'Unknown'),
                    "jobs": info.get('cJobs', 0),
                    "attributes": info.get('Attributes', 0),
                    "priority": info.get('Priority', 1),
                    "default": bool(info.get('Attributes', 0) & win32print.PRINTER_ATTRIBUTE_DEFAULT)
                }
            finally:
                win32print.ClosePrinter(handle)
                
        except Exception as e:
            error_msg = f"Failed to get printer status for {printer_name}: {e}"
            self.logger.log_error("SPOOLER_STATUS_FAILED", error_msg, e, f"Printer: {printer_name}")
            return {"status": "Error", "error": str(e)}
    
    # Mock implementations for development/testing
    def _mock_send_raw_job(self, printer_name: str, job_data: bytes, doc_name: str) -> int:
        """Mock implementation for send_raw_job"""
        import random
        job_id = random.randint(1000, 9999)
        self.logger.log_critical_error("MOCK_MODE", f"Using mock send_raw_job for printer {printer_name}, job ID {job_id}")
        return job_id
    
    def _mock_get_job_status(self, printer_name: str, job_id: int) -> JobInfo:
        """Mock implementation for get_job_status"""
        return JobInfo(
            job_id=job_id,
            document_name="Mock Document",
            status=JobStatus.PRINTING,
            pages_printed=1
        )
    
    def _mock_cancel_job(self, printer_name: str, job_id: int) -> bool:
        """Mock implementation for cancel_job"""
        self.logger.log_critical_error("MOCK_MODE", f"Using mock cancel_job for printer {printer_name}, job {job_id}")
        return True
    
    def _mock_get_printer_list(self) -> list:
        """Mock implementation for get_printer_list"""
        mock_printers = [
            PrinterInfo("Mock Epson Printer"),
            PrinterInfo("Mock Canon Printer"),
            PrinterInfo("Mock HP Printer")
        ]
        self.logger.log_critical_error("MOCK_MODE", "Using mock printer list")
        return mock_printers