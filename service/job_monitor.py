"""
Main job processing pipeline for print job capture system.
Orchestrates: capture → render → send workflow with error handling and retries.
"""
import os
import json
import time
import logging
import threading
from pathlib import Path
from typing import Dict, Optional, List, Callable
from datetime import datetime, timedelta
import queue
import traceback
from concurrent.futures import ThreadPoolExecutor, as_completed

from core.job_metadata import JobMetadata, JobStatus, PrintFormat
from service.spool_watcher import SpoolWatcher
from service.capture_handlers import CaptureHandlerFactory

logger = logging.getLogger(__name__)


class JobProcessingError(Exception):
    """Custom exception for job processing errors."""
    pass


class JobMonitor:
    """
    Main orchestrator for print job capture and processing pipeline.
    
    Workflow:
    1. SpoolWatcher detects new print job files
    2. JobMonitor queues files for processing
    3. CaptureHandlers extract metadata and convert to PDF
    4. Job metadata is tracked throughout the process
    5. Failed jobs are retried with backoff
    6. Completed jobs are passed to output handler
    
    Features:
    - Concurrent job processing
    - Automatic retry with exponential backoff
    - Comprehensive error handling
    - Job status tracking
    - Resource cleanup
    """
    
    def __init__(
        self,
        output_dir: str = None,
        temp_dir: str = None,
        max_concurrent_jobs: int = 3,
        retry_attempts: int = 3,
        retry_delay_seconds: int = 5,
        job_timeout_seconds: int = 300,
        output_handler: Optional[Callable[[JobMetadata], None]] = None
    ):
        # Directories
        self.output_dir = output_dir or os.path.join(os.getcwd(), 'captured_jobs')
        self.temp_dir = temp_dir or os.path.join(os.getcwd(), 'temp_jobs')
        self._ensure_directories()
        
        # Processing configuration
        self.max_concurrent_jobs = max_concurrent_jobs
        self.retry_attempts = retry_attempts
        self.retry_delay_seconds = retry_delay_seconds
        self.job_timeout_seconds = job_timeout_seconds
        
        # Core components
        self.capture_factory = CaptureHandlerFactory(temp_dir=temp_dir)
        self.spool_watcher: Optional[SpoolWatcher] = None
        
        # Job tracking
        self.active_jobs: Dict[str, JobMetadata] = {}
        self.completed_jobs: Dict[str, JobMetadata] = {}
        self.failed_jobs: Dict[str, JobMetadata] = {}
        self.job_queue = queue.Queue()
        self.metadata_store_path = os.path.join(self.output_dir, 'job_metadata.json')
        
        # Threading
        self.processing_lock = threading.Lock()
        self.executor: Optional[ThreadPoolExecutor] = None
        self.is_processing = False
        self.processing_thread: Optional[threading.Thread] = None
        
        # Statistics
        self.stats = {
            'jobs_detected': 0,
            'jobs_processed': 0,
            'jobs_completed': 0,
            'jobs_failed': 0,
            'jobs_retried': 0,
            'start_time': None,
            'last_activity': None
        }
        
        # Output handler
        self.output_handler = output_handler or self._default_output_handler
        
        # Load existing metadata
        self._load_metadata_store()
    
    def _ensure_directories(self):
        """Ensure required directories exist."""
        for directory in [self.output_dir, self.temp_dir]:
            os.makedirs(directory, exist_ok=True)
            logger.debug(f"Ensured directory exists: {directory}")
    
    def start_monitoring(self):
        """Start the job monitoring and processing system."""
        with self.processing_lock:
            if self.is_processing:
                logger.warning("Job monitor is already running")
                return
            
            self.is_processing = True
            self.stats['start_time'] = datetime.now()
            self.stats['last_activity'] = datetime.now()
        
        # Initialize spool watcher
        self.spool_watcher = SpoolWatcher(
            job_detected_callback=self._on_job_detected
        )
        
        # Start spool monitoring
        self.spool_watcher.start_monitoring()
        
        # Start processing thread
        self.processing_thread = threading.Thread(target=self._processing_loop, daemon=True)
        self.processing_thread.start()
        
        # Start metadata persistence thread
        self._start_metadata_persistence()
        
        logger.info("Job monitor started successfully")
    
    def stop_monitoring(self):
        """Stop the job monitoring and processing system."""
        with self.processing_lock:
            if not self.is_processing:
                logger.warning("Job monitor is not running")
                return
            
            self.is_processing = False
        
        # Stop spool watcher
        if self.spool_watcher:
            self.spool_watcher.stop_monitoring()
        
        # Wait for processing thread to finish
        if self.processing_thread and self.processing_thread.is_alive():
            self.processing_thread.join(timeout=10)
        
        # Shutdown executor
        if self.executor:
            self.executor.shutdown(wait=True)
        
        # Save metadata before shutdown
        self._save_metadata_store()
        
        logger.info("Job monitor stopped")
    
    def _on_job_detected(self, file_path: str):
        """Handle newly detected print job."""
        try:
            with self.processing_lock:
                self.stats['jobs_detected'] += 1
                self.stats['last_activity'] = datetime.now()
            
            logger.info(f"Queuing job for processing: {file_path}")
            
            # Queue job for processing
            self.job_queue.put((file_path, datetime.now()))
            
        except Exception as e:
            logger.error(f"Error queuing job {file_path}: {e}")
    
    def _processing_loop(self):
        """Main job processing loop."""
        logger.info("Started job processing loop")
        
        try:
            # Initialize thread pool executor
            with ThreadPoolExecutor(max_workers=self.max_concurrent_jobs) as executor:
                self.executor = executor
                future_to_job = {}
                
                while self.is_processing:
                    try:
                        # Get next job from queue with timeout
                        try:
                            file_path, queued_time = self.job_queue.get(timeout=1)
                        except queue.Empty:
                            continue
                        
                        # Submit job for processing
                        future = executor.submit(self._process_job, file_path, queued_time)
                        future_to_job[future] = file_path
                        
                        # Check for completed futures
                        completed_futures = []
                        for future in as_completed(future_to_job.keys(), timeout=0.1):
                            completed_futures.append(future)
                            file_path = future_to_job[future]
                            
                            try:
                                result = future.result(timeout=self.job_timeout_seconds)
                                if result:
                                    logger.info(f"Job processed successfully: {file_path}")
                                else:
                                    logger.error(f"Job processing failed: {file_path}")
                            except Exception as e:
                                logger.error(f"Job processing error {file_path}: {e}")
                        
                        # Remove completed futures
                        for future in completed_futures:
                            future_to_job.pop(future, None)
                    
                    except Exception as e:
                        logger.error(f"Error in processing loop: {e}")
                        time.sleep(1)
        
        except Exception as e:
            logger.error(f"Fatal error in processing loop: {e}")
        finally:
            logger.info("Job processing loop ended")
    
    def _process_job(self, file_path: str, queued_time: datetime) -> bool:
        """Process a single print job with retry logic."""
        job_start_time = datetime.now()
        
        try:
            # Create initial job metadata
            handler = self.capture_factory.get_handler(file_path)
            if not handler:
                logger.error(f"No handler found for file: {file_path}")
                return False
            
            # Extract metadata
            job_metadata = handler.extract_metadata(file_path)
            if not job_metadata:
                logger.error(f"Failed to extract metadata from: {file_path}")
                return False
            
            # Update job status
            job_metadata.update_status(JobStatus.PROCESSING)
            
            # Add to active jobs
            with self.processing_lock:
                self.active_jobs[job_metadata.job_id] = job_metadata
            
            # Convert to PDF
            pdf_output_path = self._get_output_pdf_path(job_metadata)
            conversion_success = self._convert_with_retry(job_metadata, pdf_output_path)
            
            if not conversion_success:
                raise JobProcessingError("Failed to convert job to PDF")
            
            # Mark as completed
            job_metadata.mark_completed(pdf_output_path)
            
            # Move to completed jobs
            with self.processing_lock:
                self.active_jobs.pop(job_metadata.job_id, None)
                self.completed_jobs[job_metadata.job_id] = job_metadata
                self.stats['jobs_processed'] += 1
                self.stats['jobs_completed'] += 1
                self.stats['last_activity'] = datetime.now()
            
            # Calculate processing time
            processing_time = (datetime.now() - job_start_time).total_seconds()
            job_metadata.metadata['processing_duration'] = processing_time
            job_metadata.metadata['queue_wait_time'] = (job_start_time - queued_time).total_seconds()
            
            # Handle output
            try:
                self.output_handler(job_metadata)
            except Exception as e:
                logger.error(f"Error in output handler: {e}")
            
            logger.info(f"Job completed successfully: {job_metadata.job_id} in {processing_time:.2f}s")
            return True
        
        except Exception as e:
            error_msg = f"Job processing failed for {file_path}: {str(e)}"
            logger.error(error_msg)
            logger.error(traceback.format_exc())
            
            # Mark job as failed
            job_metadata = self._get_or_create_failed_job_metadata(file_path, str(e))
            job_metadata.mark_failed(str(e))
            
            with self.processing_lock:
                self.active_jobs.pop(job_metadata.job_id, None)
                self.failed_jobs[job_metadata.job_id] = job_metadata
                self.stats['jobs_processed'] += 1
                self.stats['jobs_failed'] += 1
                self.stats['last_activity'] = datetime.now()
            
            return False
    
    def _convert_with_retry(self, job_metadata: JobMetadata, output_path: str) -> bool:
        """Convert job to PDF with retry logic."""
        for attempt in range(self.retry_attempts):
            try:
                logger.info(f"Converting job {job_metadata.job_id} (attempt {attempt + 1}/{self.retry_attempts})")
                
                success = self.capture_factory.convert_to_pdf(
                    job_metadata.file_path, output_path
                )
                
                if success:
                    return True
                else:
                    raise JobProcessingError("Conversion returned false")
            
            except Exception as e:
                logger.warning(f"Conversion attempt {attempt + 1} failed: {e}")
                
                if attempt < self.retry_attempts - 1:
                    # Wait before retry with exponential backoff
                    delay = self.retry_delay_seconds * (2 ** attempt)
                    logger.info(f"Retrying in {delay} seconds...")
                    time.sleep(delay)
                    
                    with self.processing_lock:
                        self.stats['jobs_retried'] += 1
                else:
                    logger.error(f"All conversion attempts failed for job {job_metadata.job_id}")
        
        return False
    
    def _get_or_create_failed_job_metadata(self, file_path: str, error_message: str) -> JobMetadata:
        """Get existing job metadata or create new one for failed job."""
        # Try to find existing job metadata
        for job_metadata in list(self.active_jobs.values()):
            if job_metadata.file_path == file_path:
                return job_metadata
        
        # Create minimal metadata for failed job
        try:
            handler = self.capture_factory.get_handler(file_path)
            if handler:
                return handler.extract_metadata(file_path)
            else:
                # Create minimal metadata
                return JobMetadata(
                    source_app="Unknown",
                    timestamp=datetime.now(),
                    page_count=1,
                    original_width_mm=210.0,
                    original_height_mm=297.0,
                    format=PrintFormat.PDF,  # Default
                    file_path=file_path,
                    error_message=error_message
                )
        except Exception:
            # Fallback metadata
            return JobMetadata(
                source_app="Unknown",
                timestamp=datetime.now(),
                page_count=1,
                original_width_mm=210.0,
                original_height_mm=297.0,
                format=PrintFormat.PDF,
                file_path=file_path,
                error_message=error_message
            )
    
    def _get_output_pdf_path(self, job_metadata: JobMetadata) -> str:
        """Generate output PDF path for job metadata."""
        timestamp = job_metadata.timestamp.strftime("%Y%m%d_%H%M%S")
        safe_app_name = "".join(c for c in job_metadata.source_app if c.isalnum() or c in (' ', '-', '_')).rstrip()
        safe_app_name = safe_app_name.replace(' ', '_')
        
        filename = f"{timestamp}_{safe_app_name}_{job_metadata.job_id[:8]}.pdf"
        return os.path.join(self.output_dir, filename)
    
    def _default_output_handler(self, job_metadata: JobMetadata):
        """Default output handler - just logs completion."""
        logger.info(f"Job output: {job_metadata}")
    
    def _start_metadata_persistence(self):
        """Start background thread for metadata persistence."""
        def persist_metadata():
            while self.is_processing:
                try:
                    time.sleep(30)  # Save every 30 seconds
                    self._save_metadata_store()
                except Exception as e:
                    logger.error(f"Error persisting metadata: {e}")
        
        threading.Thread(target=persist_metadata, daemon=True).start()
    
    def _save_metadata_store(self):
        """Save all job metadata to persistent storage."""
        try:
            all_jobs = {
                'active_jobs': {job_id: job.to_dict() for job_id, job in self.active_jobs.items()},
                'completed_jobs': {job_id: job.to_dict() for job_id, job in self.completed_jobs.items()},
                'failed_jobs': {job_id: job.to_dict() for job_id, job in self.failed_jobs.items()},
                'stats': self.stats.copy()
            }
            
            # Update stats
            if 'start_time' in all_jobs['stats'] and all_jobs['stats']['start_time']:
                all_jobs['stats']['start_time'] = all_jobs['stats']['start_time'].isoformat()
            if 'last_activity' in all_jobs['stats'] and all_jobs['stats']['last_activity']:
                all_jobs['stats']['last_activity'] = all_jobs['stats']['last_activity'].isoformat()
            
            with open(self.metadata_store_path, 'w') as f:
                json.dump(all_jobs, f, indent=2, default=str)
            
            logger.debug("Metadata store saved successfully")
            
        except Exception as e:
            logger.error(f"Failed to save metadata store: {e}")
    
    def _load_metadata_store(self):
        """Load job metadata from persistent storage."""
        try:
            if not os.path.exists(self.metadata_store_path):
                return
            
            with open(self.metadata_store_path, 'r') as f:
                data = json.load(f)
            
            # Load completed and failed jobs
            for job_dict in data.get('completed_jobs', {}).values():
                try:
                    job = JobMetadata.from_dict(job_dict)
                    self.completed_jobs[job.job_id] = job
                except Exception as e:
                    logger.warning(f"Failed to load completed job: {e}")
            
            for job_dict in data.get('failed_jobs', {}).values():
                try:
                    job = JobMetadata.from_dict(job_dict)
                    self.failed_jobs[job.job_id] = job
                except Exception as e:
                    logger.warning(f"Failed to load failed job: {e}")
            
            # Load stats (without datetime objects)
            stats = data.get('stats', {})
            for key in ['jobs_detected', 'jobs_processed', 'jobs_completed', 'jobs_failed', 'jobs_retried']:
                if key in stats:
                    self.stats[key] = stats[key]
            
            logger.info(f"Loaded {len(self.completed_jobs)} completed and {len(self.failed_jobs)} failed jobs")
            
        except Exception as e:
            logger.error(f"Failed to load metadata store: {e}")
    
    def get_status(self) -> dict:
        """Get comprehensive status of the job monitoring system."""
        with self.processing_lock:
            uptime = None
            if self.stats['start_time']:
                uptime = (datetime.now() - self.stats['start_time']).total_seconds()
            
            return {
                'is_monitoring': self.is_processing,
                'spool_watcher_running': self.spool_watcher.is_running() if self.spool_watcher else False,
                'active_jobs_count': len(self.active_jobs),
                'completed_jobs_count': len(self.completed_jobs),
                'failed_jobs_count': len(self.failed_jobs),
                'queue_size': self.job_queue.qsize(),
                'stats': {
                    **self.stats,
                    'uptime_seconds': uptime,
                    'start_time': self.stats['start_time'].isoformat() if self.stats['start_time'] else None,
                    'last_activity': self.stats['last_activity'].isoformat() if self.stats['last_activity'] else None
                },
                'directories': {
                    'output_dir': self.output_dir,
                    'temp_dir': self.temp_dir,
                    'metadata_store': self.metadata_store_path
                }
            }
    
    def get_active_jobs(self) -> List[JobMetadata]:
        """Get list of currently active jobs."""
        with self.processing_lock:
            return list(self.active_jobs.values())
    
    def get_completed_jobs(self, limit: int = None) -> List[JobMetadata]:
        """Get list of completed jobs."""
        with self.processing_lock:
            jobs = list(self.completed_jobs.values())
            return jobs[-limit:] if limit else jobs
    
    def get_failed_jobs(self, limit: int = None) -> List[JobMetadata]:
        """Get list of failed jobs."""
        with self.processing_lock:
            jobs = list(self.failed_jobs.values())
            return jobs[-limit:] if limit else jobs
    
    def retry_failed_job(self, job_id: str) -> bool:
        """Retry a failed job."""
        with self.processing_lock:
            if job_id not in self.failed_jobs:
                logger.warning(f"Failed job not found: {job_id}")
                return False
            
            job = self.failed_jobs.pop(job_id)
            job.update_status(JobStatus.PENDING)
            
            # Queue for retry
            self.job_queue.put((job.file_path, datetime.now()))
            
            logger.info(f"Retrying failed job: {job_id}")
            return True
    
    def cleanup_old_jobs(self, older_than_hours: int = 24):
        """Clean up old completed and failed jobs."""
        cutoff_time = datetime.now() - timedelta(hours=older_than_hours)
        
        with self.processing_lock:
            # Clean up old completed jobs
            old_completed = [
                job_id for job_id, job in self.completed_jobs.items()
                if job.timestamp < cutoff_time
            ]
            
            for job_id in old_completed:
                job = self.completed_jobs.pop(job_id)
                self._cleanup_job_files(job)
            
            # Clean up old failed jobs
            old_failed = [
                job_id for job_id, job in self.failed_jobs.items()
                if job.timestamp < cutoff_time
            ]
            
            for job_id in old_failed:
                job = self.failed_jobs.pop(job_id)
                self._cleanup_job_files(job)
            
            logger.info(f"Cleaned up {len(old_completed)} completed and {len(old_failed)} failed jobs")
    
    def _cleanup_job_files(self, job_metadata: JobMetadata):
        """Clean up files associated with a job."""
        try:
            # Clean up converted PDF if it exists
            if job_metadata.converted_pdf_path and os.path.exists(job_metadata.converted_pdf_path):
                os.remove(job_metadata.converted_pdf_path)
                logger.debug(f"Cleaned up PDF file: {job_metadata.converted_pdf_path}")
        except Exception as e:
            logger.warning(f"Failed to cleanup files for job {job_metadata.job_id}: {e}")


def main():
    """Example usage of JobMonitor."""
    import sys
    
    # Set up logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    def output_handler(job_metadata: JobMetadata):
        """Example output handler."""
        print(f"✅ Job completed: {job_metadata}")
        print(f"   Output: {job_metadata.converted_pdf_path}")
    
    # Create and start job monitor
    monitor = JobMonitor(output_handler=output_handler)
    
    try:
        print("🚀 Starting Print Job Capture System...")
        monitor.start_monitoring()
        
        # Keep running
        try:
            while True:
                time.sleep(5)
                status = monitor.get_status()
                print(f"📊 Status: {status['stats']['jobs_detected']} detected, "
                      f"{status['stats']['jobs_processed']} processed, "
                      f"{status['stats']['jobs_completed']} completed, "
                      f"{status['active_jobs_count']} active")
        except KeyboardInterrupt:
            print("\n🛑 Shutting down...")
            
    except Exception as e:
        print(f"❌ Error: {e}")
        sys.exit(1)
    finally:
        monitor.stop_monitoring()


if __name__ == "__main__":
    main()