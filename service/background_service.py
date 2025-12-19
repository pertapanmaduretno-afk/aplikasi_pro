"""Background Service Module

Main background service that orchestrates the virtual printer functionality.
"""

import time


class BackgroundService:
    """Main background service for the virtual printer."""
    
    def __init__(self):
        self.running = False
        self.watchers = []
    
    def start(self):
        """Start the background service."""
        self.running = True
        self._run()
    
    def stop(self):
        """Stop the background service."""
        self.running = False
    
    def _run(self):
        """Main service loop."""
        while self.running:
            time.sleep(1)
