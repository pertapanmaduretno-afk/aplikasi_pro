"""Capture Handlers Module

Handles the capture of print jobs in various formats.
"""


class CaptureHandler:
    """Base class for handling captured print jobs."""
    
    def capture(self, job_path):
        """Capture a print job from the spooler."""
        raise NotImplementedError("Subclasses must implement capture()")
    
    def process(self, job_data):
        """Process captured job data."""
        raise NotImplementedError("Subclasses must implement process()")
