"""
Windows Print Spooler monitor for detecting new print jobs.
Uses watchdog library for real-time file system event monitoring.
"""
import os
import time
import logging
import threading
from pathlib import Path
from typing import Set, Dict, Optional, Callable
from datetime import datetime
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler, FileModifiedEvent, FileCreatedEvent

logger = logging.getLogger(__name__)


class PrintJobFileHandler(FileSystemEventHandler):
    """File system event handler for print job files."""
    
    def __init__(self, job_detected_callback: Callable[[str], None]):
        super().__init__()
        self.job_detected_callback = job_detected_callback
        self.processed_files: Set[str] = set()
        self.pending_files: Dict[str, datetime] = {}
        self.lock = threading.Lock()
    
    def on_created(self, event):
        """Handle file creation events."""
        if event.is_directory:
            return
        
        file_path = event.src_path
        logger.debug(f"File created: {file_path}")
        
        # Add to pending files with timestamp
        with self.lock:
            self.pending_files[file_path] = datetime.now()
        
        # Start monitoring file for completion
        self._monitor_file_completion(file_path)
    
    def on_modified(self, event):
        """Handle file modification events."""
        if event.is_directory:
            return
        
        file_path = event.src_path
        logger.debug(f"File modified: {file_path}")
        
        # Update modification time
        with self.lock:
            if file_path in self.pending_files:
                self.pending_files[file_path] = datetime.now()
    
    def _monitor_file_completion(self, file_path: str):
        """Monitor file until writing is complete."""
        def check_file_stability():
            """Check if file writing has completed."""
            time.sleep(2)  # Wait 2 seconds for initial writes
            
            while True:
                with self.lock:
                    if file_path not in self.pending_files:
                        return  # File was already processed
                    
                    last_modified = self.pending_files[file_path]
                    time_since_mod = (datetime.now() - last_modified).total_seconds()
                    
                    # If file hasn't been modified for 3 seconds, consider it complete
                    if time_since_mod > 3:
                        break
                
                time.sleep(1)
            
            # Check if file exists and is accessible
            if os.path.exists(file_path) and os.path.getsize(file_path) > 0:
                try:
                    # Verify file is not being written to
                    with open(file_path, 'rb') as f:
                        f.read(1024)  # Try to read first 1KB
                    
                    # File appears stable, notify callback
                    logger.info(f"Print job file detected and stable: {file_path}")
                    self.job_detected_callback(file_path)
                    
                except (IOError, OSError) as e:
                    logger.warning(f"File not ready for processing: {file_path} - {e}")
                finally:
                    with self.lock:
                        self.pending_files.pop(file_path, None)
        
        # Run file stability check in separate thread
        threading.Thread(target=check_file_stability, daemon=True).start()


class SpoolWatcher:
    """
    Monitors Windows Print Spooler for new print job files.
    
    Features:
    - Real-time file system monitoring using watchdog
    - Handles concurrent file access
    - Tracks job status and file completion
    - Supports multiple spool directories
    - Thread-safe operations
    """
    
    def __init__(
        self,
        spool_directories: list = None,
        virtual_printer_patterns: list = None,
        job_detected_callback: Optional[Callable[[str], None]] = None
    ):
        # Default Windows Print Spooler directories
        self.spool_directories = spool_directories or self._get_default_spool_dirs()
        
        # Patterns to identify virtual printer output files
        self.virtual_printer_patterns = virtual_printer_patterns or [
            '*.emf', '*.xps', '*.pdf',  # Common print formats
            '*print*.tmp', '*print*.spool',  # Temporary spool files
            '*virtual*', '*printer*'  # Virtual printer indicators
        ]
        
        self.job_detected_callback = job_detected_callback or self._default_job_callback
        self.observers: Dict[str, Observer] = {}
        self.is_monitoring = False
        self.monitoring_thread: Optional[threading.Thread] = None
        self.lock = threading.Lock()
        
        # Statistics
        self.jobs_detected = 0
        self.jobs_processed = 0
        self.start_time = None
    
    def _get_default_spool_dirs(self) -> list:
        """Get default Windows Print Spooler directories."""
        default_dirs = [
            r"C:\Windows\System32\spool\PRINTERS",
            r"C:\Windows\System32\spool\PRINTERS\[VIRTUAL_PRINTER_NAME]",  # Virtual printer specific
        ]
        
        # Add user-specific spool directories
        try:
            import getpass
            username = getpass.getuser()
            user_spool = rf"C:\Users\{username}\AppData\Local\Microsoft\Windows\FileHistory"
            default_dirs.append(user_spool)
        except Exception:
            pass
        
        return [d for d in default_dirs if d]
    
    def start_monitoring(self):
        """Start monitoring spool directories for new print jobs."""
        with self.lock:
            if self.is_monitoring:
                logger.warning("Spool watcher is already running")
                return
            
            self.is_monitoring = True
            self.start_time = datetime.now()
            self.jobs_detected = 0
            self.jobs_processed = 0
        
        # Start monitoring in separate thread
        self.monitoring_thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self.monitoring_thread.start()
        
        logger.info(f"Started monitoring spool directories: {self.spool_directories}")
    
    def stop_monitoring(self):
        """Stop monitoring spool directories."""
        with self.lock:
            if not self.is_monitoring:
                logger.warning("Spool watcher is not running")
                return
            
            self.is_monitoring = False
        
        # Stop all observers
        for name, observer in list(self.observers.items()):
            try:
                observer.stop()
                observer.join(timeout=5)
                logger.debug(f"Stopped observer for {name}")
            except Exception as e:
                logger.error(f"Error stopping observer for {name}: {e}")
        
        self.observers.clear()
        
        logger.info("Stopped monitoring spool directories")
    
    def _monitor_loop(self):
        """Main monitoring loop."""
        try:
            # Set up observers for each spool directory
            for spool_dir in self.spool_directories:
                if not os.path.exists(spool_dir):
                    logger.warning(f"Spool directory does not exist: {spool_dir}")
                    continue
                
                try:
                    # Create observer for this directory
                    event_handler = PrintJobFileHandler(self._on_job_detected)
                    observer = Observer()
                    observer.schedule(event_handler, spool_dir, recursive=True)
                    observer.start()
                    
                    self.observers[spool_dir] = observer
                    logger.debug(f"Started monitoring: {spool_dir}")
                    
                except Exception as e:
                    logger.error(f"Failed to start monitoring {spool_dir}: {e}")
            
            # Keep monitoring until stopped
            while self.is_monitoring:
                time.sleep(1)
                
                # Check observer health
                self._check_observer_health()
            
        except Exception as e:
            logger.error(f"Monitoring loop error: {e}")
        finally:
            # Clean up observers
            for observer in self.observers.values():
                try:
                    observer.stop()
                    observer.join(timeout=5)
                except Exception as e:
                    logger.error(f"Error cleaning up observer: {e}")
            self.observers.clear()
    
    def _check_observer_health(self):
        """Check health of all observers."""
        unhealthy_observers = []
        
        for spool_dir, observer in self.observers.items():
            if not observer.is_alive():
                logger.warning(f"Observer unhealthy for {spool_dir}")
                unhealthy_observers.append(spool_dir)
        
        # Restart unhealthy observers
        for spool_dir in unhealthy_observers:
            try:
                if spool_dir in self.observers:
                    old_observer = self.observers[spool_dir]
                    old_observer.stop()
                    old_observer.join(timeout=5)
                
                # Restart observer
                if os.path.exists(spool_dir):
                    event_handler = PrintJobFileHandler(self._on_job_detected)
                    new_observer = Observer()
                    new_observer.schedule(event_handler, spool_dir, recursive=True)
                    new_observer.start()
                    
                    self.observers[spool_dir] = new_observer
                    logger.info(f"Restarted observer for {spool_dir}")
                
            except Exception as e:
                logger.error(f"Failed to restart observer for {spool_dir}: {e}")
                self.observers.pop(spool_dir, None)
    
    def _on_job_detected(self, file_path: str):
        """Handle detected print job file."""
        try:
            # Check if file matches virtual printer patterns
            if not self._is_virtual_printer_job(file_path):
                logger.debug(f"Ignoring non-virtual printer file: {file_path}")
                return
            
            # Verify file is complete and accessible
            if not self._is_file_complete(file_path):
                logger.warning(f"File not complete: {file_path}")
                return
            
            with self.lock:
                self.jobs_detected += 1
            
            logger.info(f"New print job detected: {file_path}")
            
            # Notify callback
            try:
                self.job_detected_callback(file_path)
                with self.lock:
                    self.jobs_processed += 1
            except Exception as e:
                logger.error(f"Error in job detected callback: {e}")
            
        except Exception as e:
            logger.error(f"Error handling detected job {file_path}: {e}")
    
    def _is_virtual_printer_job(self, file_path: str) -> bool:
        """Check if file matches virtual printer job patterns."""
        file_name = Path(file_path).name.lower()
        
        # Check if file extension or name matches patterns
        for pattern in self.virtual_printer_patterns:
            pattern = pattern.lower().replace('*', '')
            if pattern in file_name:
                return True
        
        # Check directory path for virtual printer indicators
        file_path_lower = file_path.lower()
        virtual_indicators = ['virtual', 'printer', 'capture', 'print']
        if any(indicator in file_path_lower for indicator in virtual_indicators):
            return True
        
        return False
    
    def _is_file_complete(self, file_path: str) -> bool:
        """Check if file is completely written and accessible."""
        try:
            # Check file exists and has content
            if not os.path.exists(file_path):
                return False
            
            file_size = os.path.getsize(file_path)
            if file_size == 0:
                return False
            
            # Try to open and read a small portion
            with open(file_path, 'rb') as f:
                f.read(1024)  # Read first 1KB
            
            # File appears complete
            return True
            
        except (IOError, OSError) as e:
            logger.debug(f"File not complete yet: {file_path} - {e}")
            return False
    
    def _default_job_callback(self, file_path: str):
        """Default callback for detected jobs."""
        logger.info(f"Detected print job: {file_path}")
        # In real implementation, this would queue the job for processing
    
    def get_status(self) -> dict:
        """Get monitoring status and statistics."""
        with self.lock:
            uptime = None
            if self.start_time:
                uptime = (datetime.now() - self.start_time).total_seconds()
            
            return {
                'is_monitoring': self.is_monitoring,
                'spool_directories': self.spool_directories,
                'observers_count': len(self.observers),
                'jobs_detected': self.jobs_detected,
                'jobs_processed': self.jobs_processed,
                'start_time': self.start_time.isoformat() if self.start_time else None,
                'uptime_seconds': uptime
            }
    
    def is_running(self) -> bool:
        """Check if spool watcher is currently running."""
        with self.lock:
            return self.is_monitoring and self.monitoring_thread and self.monitoring_thread.is_alive()
    
    def add_spool_directory(self, directory: str):
        """Add a new spool directory to monitor."""
        if directory not in self.spool_directories:
            self.spool_directories.append(directory)
            logger.info(f"Added spool directory: {directory}")
            
            # If monitoring, start observer for new directory
            if self.is_running():
                try:
                    event_handler = PrintJobFileHandler(self._on_job_detected)
                    observer = Observer()
                    observer.schedule(event_handler, directory, recursive=True)
                    observer.start()
                    self.observers[directory] = observer
                    logger.debug(f"Started monitoring new directory: {directory}")
                except Exception as e:
                    logger.error(f"Failed to start monitoring new directory {directory}: {e}")
    
    def remove_spool_directory(self, directory: str):
        """Remove a spool directory from monitoring."""
        if directory in self.spool_directories:
            self.spool_directories.remove(directory)
            logger.info(f"Removed spool directory: {directory}")
            
            # Stop observer for removed directory
            if directory in self.observers:
                try:
                    observer = self.observers[directory]
                    observer.stop()
                    observer.join(timeout=5)
                    self.observers.pop(directory)
                except Exception as e:
                    logger.error(f"Error stopping observer for {directory}: {e}")


def main():
    """Example usage of SpoolWatcher."""
    import sys
    
    # Set up logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    def job_callback(file_path: str):
        """Example job callback."""
        print(f"New print job detected: {file_path}")
        # Here you would queue the job for processing
    
    # Create spool watcher
    watcher = SpoolWatcher(job_detected_callback=job_callback)
    
    try:
        print("Starting print spooler monitor...")
        watcher.start_monitoring()
        
        # Keep running
        try:
            while True:
                time.sleep(1)
                status = watcher.get_status()
                print(f"Status: {status['jobs_detected']} jobs detected, {status['jobs_processed']} processed")
        except KeyboardInterrupt:
            print("\nShutting down...")
            
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)
    finally:
        watcher.stop_monitoring()


if __name__ == "__main__":
    main()