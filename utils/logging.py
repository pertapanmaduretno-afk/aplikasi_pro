"""
Structured logging system for RAW Print Sender
Provides comprehensive logging for print jobs, errors, and retry attempts.
"""

import os
import logging
import traceback
from datetime import datetime
from pathlib import Path
from typing import Optional


class PrintJobLogger:
    """Logger for RAW Print Sender operations"""
    
    def __init__(self, log_dir: Optional[str] = None):
        self.log_dir = Path(log_dir) if log_dir else Path(__file__).parent.parent / "logs"
        self.log_dir.mkdir(exist_ok=True)
        
        self.log_file = self.log_dir / "print_jobs.log"
        
        # Configure logger
        self.logger = logging.getLogger("raw_print_sender")
        self.logger.setLevel(logging.DEBUG)
        
        # Clear existing handlers
        self.logger.handlers.clear()
        
        # File handler
        file_handler = logging.FileHandler(self.log_file, encoding='utf-8')
        file_handler.setLevel(logging.DEBUG)
        
        # Console handler for critical errors
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.ERROR)
        
        # Formatter
        formatter = logging.Formatter(
            '%(asctime)s | %(levelname)-8s | %(name)s | %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        file_handler.setFormatter(formatter)
        console_handler.setFormatter(formatter)
        
        self.logger.addHandler(file_handler)
        self.logger.addHandler(console_handler)
    
    def log_job_sent(self, printer: str, job_id: int, image_path: str, status: str = "SENT") -> None:
        """Log when a print job is sent successfully"""
        self.logger.info(f"JOB_SENT | Printer: {printer} | Job ID: {job_id} | Image: {image_path} | Status: {status}")
    
    def log_job_status(self, printer: str, job_id: int, status: str, progress: Optional[int] = None) -> None:
        """Log job status updates"""
        progress_info = f" | Progress: {progress}%" if progress is not None else ""
        self.logger.debug(f"JOB_STATUS | Printer: {printer} | Job ID: {job_id} | Status: {status}{progress_info}")
    
    def log_error(self, error_type: str, message: str, exception: Optional[Exception] = None, context: Optional[str] = None) -> None:
        """Log errors with detailed information"""
        context_info = f" | Context: {context}" if context else ""
        if exception:
            tb = traceback.format_exception(type(exception), exception, exception.__traceback__)
            self.logger.error(f"ERROR | Type: {error_type} | Message: {message}{context_info} | Exception: {str(exception)} | Traceback: {''.join(tb)}")
        else:
            self.logger.error(f"ERROR | Type: {error_type} | Message: {message}{context_info}")
    
    def log_retry_attempt(self, printer: str, attempt_number: int, error: str, backoff_time: float) -> None:
        """Log retry attempts with exponential backoff information"""
        self.logger.warning(f"RETRY_ATTEMPT | Printer: {printer} | Attempt: {attempt_number} | Error: {error} | Backoff: {backoff_time:.2f}s")
    
    def log_printer_detection(self, printer_name: str, model_info: dict, detected_type: str) -> None:
        """Log printer detection results"""
        manufacturer = model_info.get('manufacturer', 'Unknown')
        model = model_info.get('model', 'Unknown')
        self.logger.info(f"PRINTER_DETECTED | Name: {printer_name} | Type: {detected_type} | Manufacturer: {manufacturer} | Model: {model}")
    
    def log_printer_offline(self, printer: str, error: str) -> None:
        """Log when printer is detected as offline"""
        self.logger.warning(f"PRINTER_OFFLINE | Printer: {printer} | Error: {error}")
    
    def log_raw_data_info(self, printer: str, data_size: int, format_type: str) -> None:
        """Log RAW data formatting information"""
        self.logger.debug(f"RAW_DATA | Printer: {printer} | Size: {data_size} bytes | Format: {format_type}")
    
    def log_spooler_api_call(self, api_function: str, printer: str, success: bool, error: Optional[str] = None) -> None:
        """Log Windows Spooler API calls"""
        status = "SUCCESS" if success else "FAILED"
        error_info = f" | Error: {error}" if error else ""
        self.logger.debug(f"SPOOLER_API | Function: {api_function} | Printer: {printer} | Status: {status}{error_info}")
    
    def log_critical_error(self, component: str, error: str, immediate_action_required: bool = True) -> None:
        """Log critical errors that require immediate attention"""
        action_info = " | IMMEDIATE ACTION REQUIRED" if immediate_action_required else ""
        self.logger.critical(f"CRITICAL_ERROR | Component: {component} | Error: {error}{action_info}")
    
    def log_test_result(self, test_name: str, printer_type: str, success: bool, details: Optional[str] = None) -> None:
        """Log test results"""
        status = "PASS" if success else "FAIL"
        details_info = f" | Details: {details}" if details else ""
        self.logger.info(f"TEST_RESULT | Test: {test_name} | Printer: {printer_type} | Status: {status}{details_info}")
    
    def get_log_file_path(self) -> str:
        """Get the current log file path"""
        return str(self.log_file)
    
    def clear_logs(self) -> None:
        """Clear all log files"""
        if self.log_file.exists():
            self.log_file.unlink()
    
    def get_recent_logs(self, lines: int = 100) -> list:
        """Get recent log entries"""
        try:
            with open(self.log_file, 'r', encoding='utf-8') as f:
                return f.readlines()[-lines:]
        except FileNotFoundError:
            return []


# Global logger instance
_global_logger: Optional[PrintJobLogger] = None


def get_logger() -> PrintJobLogger:
    """Get global logger instance"""
    global _global_logger
    if _global_logger is None:
        _global_logger = PrintJobLogger()
    return _global_logger


def log_job_sent(printer: str, job_id: int, image_path: str, status: str = "SENT") -> None:
    """Convenience function to log job sent"""
    get_logger().log_job_sent(printer, job_id, image_path, status)


def log_error(error_type: str, message: str, exception: Optional[Exception] = None, context: Optional[str] = None) -> None:
    """Convenience function to log errors"""
    get_logger().log_error(error_type, message, exception, context)


def log_retry_attempt(printer: str, attempt_number: int, error: str, backoff_time: float) -> None:
    """Convenience function to log retry attempts"""
    get_logger().log_retry_attempt(printer, attempt_number, error, backoff_time)


def get_log_file_path() -> str:
    """Convenience function to get log file path"""
    return get_logger().get_log_file_path()