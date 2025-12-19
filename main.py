#!/usr/bin/env python3
"""
Virtual Printer Manager - Main Entry Point

This is the main entry point for the Virtual Printer Manager application.
Run this script to start the GUI application.
"""

import sys
import os
import logging
from pathlib import Path

# Add the project root to the Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

def check_dependencies():
    """Check if required dependencies are available"""
    missing_deps = []
    
    try:
        import tkinter
    except ImportError:
        missing_deps.append("tkinter")
    
    try:
        import PIL
    except ImportError:
        missing_deps.append("Pillow (PIL)")
    
    if missing_deps:
        print("Missing required dependencies:")
        for dep in missing_deps:
            print(f"  - {dep}")
        print("\nInstall missing dependencies with:")
        print("  pip install " + " ".join(dep.replace("Pillow (PIL)", "Pillow") for dep in missing_deps))
        return False
    
    return True

def main():
    """Main entry point"""
    print("Virtual Printer Manager v1.0")
    print("=" * 40)
    
    # Check dependencies
    if not check_dependencies():
        sys.exit(1)
    
    try:
        # Import and run the application
        from ui.app import PrinterApp
        
        print("Starting application...")
        app = PrinterApp()
        app.run()
        
    except KeyboardInterrupt:
        print("\nApplication interrupted by user")
        sys.exit(0)
    except Exception as e:
        print(f"Error starting application: {e}")
        logging.error(f"Application startup failed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
