"""Job Metadata Module

Handles print job metadata and tracking information.
"""

from datetime import datetime


class JobMetadata:
    """Metadata for a print job."""
    
    def __init__(self, job_id):
        self.job_id = job_id
        self.timestamp = datetime.now()
        self.status = "pending"
        self.document_name = None
        self.user = None
        self.pages = 0
        self.copies = 1
    
    def to_dict(self):
        """Convert metadata to dictionary."""
        return {
            'job_id': self.job_id,
            'timestamp': self.timestamp.isoformat(),
            'status': self.status,
            'document_name': self.document_name,
            'user': self.user,
            'pages': self.pages,
            'copies': self.copies
        }
