"""
RAW Print Sender - Main Component
Integrates printer detection, formatting, and Windows Spooler API for Epson & Canon printers
"""

import time
import os
from typing import Optional, Tuple, List, Dict, Any
from pathlib import Path

try:
    from PIL import Image
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False
    # Mock for development
    class ImageMock:
        pass
    
    class Image:
        @staticmethod
        def open(*args, **kwargs): pass
        def verify(self): pass

import random

from core.spooler_api import SpoolerAPI, SpoolerAPIError, JobInfo
from sender.printer_detect import PrinterDetector, PrinterType
from sender.epson_formatter import EpsonFormatter
from sender.canon_formatter import CanonFormatter
from utils.logging import get_logger


class PrintJobError(Exception):
    """Exception raised during print job operations"""
    pass


class PrinterOfflineError(PrintJobError):
    """Exception raised when printer is offline"""
    pass


class RawPrintSender:
    """Main RAW print sender for Epson & Canon printers"""
    
    def __init__(self):
        self.logger = get_logger()
        self.spooler_api = SpoolerAPI()
        self.printer_detector = PrinterDetector()
        self.epson_formatter = EpsonFormatter()
        self.canon_formatter = CanonFormatter()
        
        # Retry configuration
        self.max_retries = 3
        self.base_backoff = 1.0  # seconds
        self.max_backoff = 30.0  # seconds
        
        # Job tracking
        self.active_jobs = {}
        
    def send_raw_to_printer(self, image_path: str, printer_name: str, media_size: str = 'A4') -> int:
        """
        Send rendered PNG/BMP raster to printer via Windows Spooler API
        
        Args:
            image_path: Path to the rendered image file (PNG/BMP)
            printer_name: Name of the target printer
            media_size: Target media size ('A4', 'A3', 'Letter', etc.)
            
        Returns:
            Job ID assigned by the spooler
            
        Raises:
            PrintJobError: If the job cannot be sent
            PrinterOfflineError: If printer is offline
        """
        try:
            # Validate image file
            if not self._validate_image_file(image_path):
                raise PrintJobError(f"Invalid image file: {image_path}")
            
            # Detect printer and verify it's Epson or Canon
            model_info = self.printer_detector.detect_printer_model(printer_name)
            if not model_info:
                raise PrintJobError(f"Cannot detect printer: {printer_name}")
            
            printer_type = model_info.get('type', 'unknown')
            if printer_type not in ['epson', 'canon']:
                self.logger.log_error("UNSUPPORTED_PRINTER", f"Printer {printer_name} ({printer_type}) is not Epson or Canon", 
                                    context=f"Printer type: {printer_type}")
                raise PrintJobError(f"Unsupported printer type: {printer_type}")
            
            # Check if printer is available
            if not self._is_printer_available(printer_name):
                raise PrinterOfflineError(f"Printer {printer_name} is not available")
            
            # Load and format image data
            formatted_data = self._format_image_for_printer(image_path, printer_type, media_size)
            
            # Generate document name
            doc_name = self._generate_document_name(image_path)
            
            # Send via Spooler API
            job_id = self.spooler_api.send_raw_job(printer_name, formatted_data, doc_name)
            
            # Track job
            self._track_job(job_id, printer_name, image_path, media_size)
            
            self.logger.log_job_sent(printer_name, job_id, image_path, "QUEUED")
            return job_id
            
        except (PrintJobError, PrinterOfflineError):
            raise
        except Exception as e:
            error_msg = f"Failed to send print job to {printer_name}: {e}"
            self.logger.log_error("PRINT_JOB_FAILED", error_msg, e, f"Image: {image_path}, Printer: {printer_name}")
            raise PrintJobError(error_msg)
    
    def send_with_retry(self, image_path: str, printer_name: str, max_retries: Optional[int] = None) -> bool:
        """
        Send print job with automatic retry mechanism (3 retries with exponential backoff)
        
        Args:
            image_path: Path to the rendered image file
            printer_name: Name of the target printer
            max_retries: Maximum number of retry attempts (default: 3)
            
        Returns:
            True if job was sent successfully, False otherwise
        """
        if max_retries is None:
            max_retries = self.max_retries
        
        attempt = 0
        last_error = None
        
        while attempt <= max_retries:
            try:
                if attempt > 0:
                    # Calculate backoff time
                    backoff_time = min(self.base_backoff * (2 ** (attempt - 1)), self.max_backoff)
                    self.logger.log_retry_attempt(printer_name, attempt, str(last_error), backoff_time)
                    time.sleep(backoff_time)
                
                # Attempt to send job
                job_id = self.send_raw_to_printer(image_path, printer_name)
                
                self.logger.log_test_result("send_with_retry", printer_name, True, f"Job ID: {job_id}")
                return True
                
            except PrinterOfflineError as e:
                last_error = e
                self.logger.log_printer_offline(printer_name, str(e))
                
                # Only retry if we have attempts left
                if attempt < max_retries:
                    attempt += 1
                    continue
                else:
                    self.logger.log_test_result("send_with_retry", printer_name, False, f"Max retries reached: {e}")
                    return False
                
            except PrintJobError as e:
                last_error = e
                # For non-offline errors, don't retry (printer working but job invalid)
                self.logger.log_test_result("send_with_retry", printer_name, False, f"Job error (no retry): {e}")
                return False
                
            except Exception as e:
                last_error = e
                # For unexpected errors, retry if attempts left
                if attempt < max_retries:
                    attempt += 1
                    continue
                else:
                    self.logger.log_test_result("send_with_retry", printer_name, False, f"Unexpected error: {e}")
                    return False
        
        return False
    
    def get_job_status(self, job_id: int) -> Optional[Dict[str, Any]]:
        """
        Get status of a specific print job
        
        Args:
            job_id: Job ID to query
            
        Returns:
            Dictionary with job status information or None if job not found
        """
        try:
            if job_id not in self.active_jobs:
                return None
            
            job_info = self.active_jobs[job_id]
            printer_name = job_info['printer_name']
            
            # Get status from spooler
            job_details = self.spooler_api.get_job_status(printer_name, job_id)
            
            status_info = {
                'job_id': job_id,
                'printer_name': printer_name,
                'document_name': job_details.document_name,
                'status': job_details.status.name if job_details.status else 'UNKNOWN',
                'pages_printed': job_details.pages_printed,
                'position': job_details.position,
                'image_path': job_info['image_path'],
                'media_size': job_info['media_size'],
                'submitted_time': job_info['submitted_time']
            }
            
            self.logger.log_job_status(printer_name, job_id, status_info['status'])
            
            # Update active jobs if completed
            if status_info['status'] in ['COMPLETE', 'ERROR', 'CANCELLED']:
                self.active_jobs.pop(job_id, None)
            
            return status_info
            
        except SpoolerAPIError as e:
            self.logger.log_error("JOB_STATUS_FAILED", f"Failed to get job status for {job_id}: {e}", e)
            return None
        except Exception as e:
            self.logger.log_error("JOB_STATUS_ERROR", f"Unexpected error getting job status {job_id}: {e}", e)
            return None
    
    def cancel_job(self, job_id: int) -> bool:
        """
        Cancel a print job
        
        Args:
            job_id: Job ID to cancel
            
        Returns:
            True if cancellation was successful
        """
        try:
            if job_id not in self.active_jobs:
                return False
            
            job_info = self.active_jobs[job_id]
            printer_name = job_info['printer_name']
            
            success = self.spooler_api.cancel_job(printer_name, job_id)
            
            if success:
                self.active_jobs.pop(job_id, None)
                self.logger.log_job_status(printer_name, job_id, "CANCELLED")
            
            return success
            
        except SpoolerAPIError as e:
            self.logger.log_error("JOB_CANCEL_FAILED", f"Failed to cancel job {job_id}: {e}", e)
            return False
        except Exception as e:
            self.logger.log_error("JOB_CANCEL_ERROR", f"Unexpected error cancelling job {job_id}: {e}", e)
            return False
    
    def list_epson_printers(self) -> List[str]:
        """Get list of available Epson printers"""
        try:
            printers = self.printer_detector.list_available_printers()
            epson_printers = [p.name for p in printers if p.printer_type == PrinterType.EPSON]
            self.logger.log_critical_error("EPSON_PRINTERS", f"Found {len(epson_printers)} Epson printers")
            return epson_printers
        except Exception as e:
            self.logger.log_error("EPSON_LIST_FAILED", f"Failed to list Epson printers: {e}", e)
            return []
    
    def list_canon_printers(self) -> List[str]:
        """Get list of available Canon printers"""
        try:
            printers = self.printer_detector.list_available_printers()
            canon_printers = [p.name for p in printers if p.printer_type == PrinterType.CANON]
            self.logger.log_critical_error("CANON_PRINTERS", f"Found {len(canon_printers)} Canon printers")
            return canon_printers
        except Exception as e:
            self.logger.log_error("CANON_LIST_FAILED", f"Failed to list Canon printers: {e}", e)
            return []
    
    def get_supported_media_sizes(self, printer_name: str) -> List[str]:
        """
        Get supported media sizes for a specific printer
        
        Args:
            printer_name: Name of the printer
            
        Returns:
            List of supported media size names
        """
        try:
            capabilities = self.printer_detector.get_printer_capabilities(printer_name)
            return capabilities.get('media_sizes', ['A4', 'Letter'])
        except Exception as e:
            self.logger.log_error("MEDIA_SIZES_FAILED", f"Failed to get media sizes for {printer_name}: {e}", e)
            return ['A4', 'Letter']  # Fallback
    
    def get_job_history(self) -> List[Dict[str, Any]]:
        """Get history of processed jobs"""
        try:
            # This would typically be stored in a database
            # For now, return active jobs with their current status
            history = []
            for job_id, job_info in self.active_jobs.items():
                status = self.get_job_status(job_id)
                if status:
                    history.append(status)
            return history
        except Exception as e:
            self.logger.log_error("JOB_HISTORY_FAILED", f"Failed to get job history: {e}", e)
            return []
    
    def _validate_image_file(self, image_path: str) -> bool:
        """Validate that the image file exists and is in supported format"""
        try:
            path = Path(image_path)
            
            # Check if file exists
            if not path.exists():
                return False
            
            # Check file extension
            if path.suffix.lower() not in ['.png', '.bmp', '.jpg', '.jpeg']:
                return False
            
            # Try to open the image to verify it's valid
            with Image.open(path) as img:
                img.verify()  # Verify image integrity
            
            return True
            
        except Exception:
            return False
    
    def _is_printer_available(self, printer_name: str) -> bool:
        """Check if printer is available and not offline"""
        try:
            status_info = self.spooler_api.get_printer_status(printer_name)
            
            # Check for obvious offline indicators
            if 'error' in status_info.get('status', '').lower():
                return False
            
            # Additional checks based on Windows printer status
            # This would need to be more sophisticated in production
            return True
            
        except SpoolerAPIError:
            return False
        except Exception:
            return False
    
    def _format_image_for_printer(self, image_path: str, printer_type: str, media_size: str) -> bytes:
        """Format image data for specific printer type"""
        try:
            # Read image file
            with open(image_path, 'rb') as f:
                image_data = f.read()
            
            # Format based on printer type
            if printer_type == 'epson':
                formatted_data = self.epson_formatter.format_for_epson(image_data, media_size)
            elif printer_type == 'canon':
                formatted_data = self.canon_formatter.format_for_canon(image_data, media_size)
            else:
                raise PrintJobError(f"Unsupported printer type: {printer_type}")
            
            return formatted_data
            
        except Exception as e:
            self.logger.log_error("IMAGE_FORMAT_FAILED", f"Failed to format image for {printer_type}: {e}", e)
            raise PrintJobError(f"Failed to format image: {e}")
    
    def _generate_document_name(self, image_path: str) -> str:
        """Generate document name for print job"""
        try:
            path = Path(image_path)
            timestamp = time.strftime("%Y%m%d_%H%M%S")
            return f"RAW_Print_{path.stem}_{timestamp}"
        except Exception:
            return f"RAW_Print_Job_{random.randint(1000, 9999)}"
    
    def _track_job(self, job_id: int, printer_name: str, image_path: str, media_size: str) -> None:
        """Track active print job"""
        try:
            self.active_jobs[job_id] = {
                'printer_name': printer_name,
                'image_path': image_path,
                'media_size': media_size,
                'submitted_time': time.time()
            }
        except Exception as e:
            self.logger.log_error("JOB_TRACKING_FAILED", f"Failed to track job {job_id}: {e}", e)