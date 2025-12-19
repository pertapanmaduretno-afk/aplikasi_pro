"""Logging Utilities Module

Provides logging configuration and utilities for the application.
"""

import logging
import os
from datetime import datetime


def setup_logging(log_dir="logs", log_level=logging.INFO):
    """Setup logging configuration for the application."""
    if not os.path.exists(log_dir):
        os.makedirs(log_dir)
    
    log_file = os.path.join(log_dir, f"virtual_printer_{datetime.now().strftime('%Y%m%d')}.log")
    
    logging.basicConfig(
        level=log_level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_file),
            logging.StreamHandler()
        ]
    )
    
    return logging.getLogger(__name__)


def get_logger(name):
    """Get a logger instance for a specific module."""
    return logging.getLogger(name)
