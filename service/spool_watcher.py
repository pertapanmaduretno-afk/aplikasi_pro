"""Spool Watcher Module

Monitors the Windows print spooler for new print jobs.
"""


class SpoolWatcher:
    """Watches the Windows print spooler directory for new print jobs."""
    
    def __init__(self):
        self.running = False
    
    def start(self):
        """Start watching the spool directory."""
        self.running = True
    
    def stop(self):
        """Stop watching the spool directory."""
        self.running = False
