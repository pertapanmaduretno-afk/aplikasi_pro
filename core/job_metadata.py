"""
Job metadata tracking for print job capture system.
"""
import uuid
from datetime import datetime
from enum import Enum
from typing import Optional, Dict, Any
import json


class PrintFormat(Enum):
    """Print job format types."""
    EMF = "EMF"
    XPS = "XPS"
    PDF = "PDF"


class JobStatus(Enum):
    """Print job processing status."""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class JobMetadata:
    """
    Tracks metadata for print jobs captured from various sources.
    
    Attributes:
        job_id: Unique identifier for the print job
        source_app: Name of the application that created the print job
        timestamp: When the print job was created
        page_count: Number of pages in the document
        original_width_mm: Document width in millimeters
        original_height_mm: Document height in millimeters
        format: Source format (EMF, XPS, PDF)
        status: Current processing status
        error_message: Optional error details if job failed
        file_path: Path to the source file
        converted_pdf_path: Path to converted PDF file
        metadata: Additional custom metadata
    """
    
    def __init__(
        self,
        source_app: str,
        timestamp: datetime,
        page_count: int,
        original_width_mm: float,
        original_height_mm: float,
        format: PrintFormat,
        file_path: str,
        job_id: Optional[str] = None,
        status: JobStatus = JobStatus.PENDING,
        error_message: Optional[str] = None,
        converted_pdf_path: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ):
        self.job_id = job_id or str(uuid.uuid4())
        self.source_app = source_app
        self.timestamp = timestamp
        self.page_count = page_count
        self.original_width_mm = original_width_mm
        self.original_height_mm = original_height_mm
        self.format = format
        self.status = status
        self.error_message = error_message
        self.file_path = file_path
        self.converted_pdf_path = converted_pdf_path
        self.metadata = metadata or {}
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert metadata to dictionary for JSON serialization."""
        return {
            'job_id': self.job_id,
            'source_app': self.source_app,
            'timestamp': self.timestamp.isoformat(),
            'page_count': self.page_count,
            'original_width_mm': self.original_width_mm,
            'original_height_mm': self.original_height_mm,
            'format': self.format.value,
            'status': self.status.value,
            'error_message': self.error_message,
            'file_path': self.file_path,
            'converted_pdf_path': self.converted_pdf_path,
            'metadata': self.metadata
        }
    
    def to_json(self) -> str:
        """Convert metadata to JSON string."""
        return json.dumps(self.to_dict(), indent=2)
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'JobMetadata':
        """Create JobMetadata from dictionary."""
        metadata = cls(
            job_id=data.get('job_id'),
            source_app=data['source_app'],
            timestamp=datetime.fromisoformat(data['timestamp']),
            page_count=data['page_count'],
            original_width_mm=data['original_width_mm'],
            original_height_mm=data['original_height_mm'],
            format=PrintFormat(data['format']),
            file_path=data['file_path'],
            status=JobStatus(data['status']),
            error_message=data.get('error_message'),
            converted_pdf_path=data.get('converted_pdf_path'),
            metadata=data.get('metadata', {})
        )
        return metadata
    
    @classmethod
    def from_json(cls, json_str: str) -> 'JobMetadata':
        """Create JobMetadata from JSON string."""
        data = json.loads(json_str)
        return cls.from_dict(data)
    
    def update_status(self, status: JobStatus, error_message: Optional[str] = None):
        """Update job status and optionally set error message."""
        self.status = status
        if error_message:
            self.error_message = error_message
    
    def mark_completed(self, converted_pdf_path: str):
        """Mark job as completed with converted PDF path."""
        self.status = JobStatus.COMPLETED
        self.converted_pdf_path = converted_pdf_path
        self.error_message = None
    
    def mark_failed(self, error_message: str):
        """Mark job as failed with error message."""
        self.status = JobStatus.FAILED
        self.error_message = error_message
    
    def get_file_size(self) -> Optional[int]:
        """Get size of the source file in bytes."""
        try:
            import os
            return os.path.getsize(self.file_path)
        except (OSError, AttributeError):
            return None
    
    def get_duration(self) -> Optional[float]:
        """Get processing duration in seconds if completed."""
        if self.status == JobStatus.COMPLETED:
            # This would be set by the processing system
            return self.metadata.get('processing_duration')
        return None
    
    def __repr__(self) -> str:
        return (f"JobMetadata(job_id={self.job_id[:8]}..., "
                f"app={self.source_app}, "
                f"format={self.format.value}, "
                f"status={self.status.value})")
    
    def __str__(self) -> str:
        return (f"Print Job {self.job_id[:8]}... from {self.source_app} "
                f"({self.format.value}, {self.page_count} pages) - {self.status.value}")