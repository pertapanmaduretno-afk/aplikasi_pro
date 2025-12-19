"""Job Monitor Module

Monitors and tracks print job status and metadata.
"""


class JobMonitor:
    """Monitors print job status and lifecycle."""
    
    def __init__(self):
        self.jobs = {}
    
    def add_job(self, job_id, metadata):
        """Add a new job to monitor."""
        self.jobs[job_id] = metadata
    
    def remove_job(self, job_id):
        """Remove a completed job from monitoring."""
        if job_id in self.jobs:
            del self.jobs[job_id]
