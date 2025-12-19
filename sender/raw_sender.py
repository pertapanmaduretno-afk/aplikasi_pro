"""Raw Sender Module

Sends raw print data to physical printers.
"""


class RawSender:
    """Sends raw data directly to printer ports."""
    
    def __init__(self):
        self.printer_name = None
    
    def send_to_printer(self, data, printer_name):
        """Send raw data to the specified printer."""
        self.printer_name = printer_name
    
    def get_printer_status(self):
        """Get the status of the target printer."""
        pass
