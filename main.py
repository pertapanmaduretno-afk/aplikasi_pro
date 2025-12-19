"""Main Entry Point for Virtual Printer Application

This module serves as the main entry point for the virtual printer application.
It can run in different modes: UI mode, service mode, or command-line mode.
"""

import sys
import argparse
from utils.logging import setup_logging
from core.constants import APP_NAME, APP_VERSION


def main():
    """Main entry point for the application."""
    parser = argparse.ArgumentParser(
        description=f"{APP_NAME} v{APP_VERSION}",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    
    parser.add_argument(
        '--service',
        action='store_true',
        help='Run as background service'
    )
    
    parser.add_argument(
        '--ui',
        action='store_true',
        help='Run with graphical user interface (default)'
    )
    
    parser.add_argument(
        '--log-level',
        choices=['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL'],
        default='INFO',
        help='Set logging level'
    )
    
    parser.add_argument(
        '--version',
        action='version',
        version=f'{APP_NAME} {APP_VERSION}'
    )
    
    args = parser.parse_args()
    
    logger = setup_logging(log_level=getattr(__import__('logging'), args.log_level))
    logger.info(f"Starting {APP_NAME} v{APP_VERSION}")
    
    try:
        if args.service:
            logger.info("Running in service mode")
            from service.background_service import BackgroundService
            service = BackgroundService()
            service.start()
        else:
            logger.info("Running in UI mode")
            from ui.app import Application
            app = Application()
            app.run()
    except KeyboardInterrupt:
        logger.info("Received keyboard interrupt, shutting down...")
        sys.exit(0)
    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        sys.exit(1)


if __name__ == '__main__':
    main()
