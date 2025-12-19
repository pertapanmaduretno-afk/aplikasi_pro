"""Preview Window Module

Provides print job preview functionality.
"""


class PreviewWindow:
    """Window for previewing print jobs before sending to physical printer."""
    
    def __init__(self):
        self.current_job = None
    
    def show_preview(self, job_data):
        """Display preview of a print job."""
        self.current_job = job_data
    
    def close(self):
        """Close the preview window."""
        pass
