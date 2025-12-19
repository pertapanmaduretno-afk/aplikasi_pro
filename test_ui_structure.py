#!/usr/bin/env python3
"""
Test script to verify UI component structure without GUI dependencies
"""

import json
import os
import sys
from pathlib import Path

def test_file_structure():
    """Test that all required files exist"""
    print("Testing file structure...")
    
    required_files = [
        "main.py",
        "ui/__init__.py",
        "ui/app.py",
        "ui/styles.py",
        "ui/config_manager.py",
        "ui/printer_selector.py", 
        "ui/preview_window.py",
        "media.json",
        "requirements.txt",
        "README.md",
        ".gitignore"
    ]
    
    missing_files = []
    for file_path in required_files:
        if not os.path.exists(file_path):
            missing_files.append(file_path)
    
    if missing_files:
        print(f"✗ Missing files: {missing_files}")
        return False
    else:
        print("✓ All required files present")
        return True

def test_media_json():
    """Test media.json structure"""
    print("Testing media.json structure...")
    
    try:
        with open("media.json", 'r') as f:
            data = json.load(f)
        
        if 'paper_sizes' not in data:
            print("✗ Missing 'paper_sizes' key")
            return False
        
        paper_sizes = data['paper_sizes']
        if not isinstance(paper_sizes, list) or len(paper_sizes) == 0:
            print("✗ Invalid paper_sizes format")
            return False
        
        # Check first paper size structure
        first_paper = paper_sizes[0]
        required_keys = ['name', 'width', 'height', 'unit']
        for key in required_keys:
            if key not in first_paper:
                print(f"✗ Missing key '{key}' in paper size")
                return False
        
        print(f"✓ media.json valid with {len(paper_sizes)} paper sizes")
        for paper in paper_sizes:
            print(f"  - {paper['name']}: {paper['width']}×{paper['height']}{paper['unit']}")
        return True
        
    except Exception as e:
        print(f"✗ Error reading media.json: {e}")
        return False

def test_config_directory():
    """Test config directory structure"""
    print("Testing config directory...")
    
    if not os.path.exists("config"):
        print("✗ Config directory missing")
        return False
    
    print("✓ Config directory exists")
    return True

def test_python_syntax():
    """Test Python syntax of all modules"""
    print("Testing Python syntax...")
    
    python_files = [
        "main.py",
        "ui/__init__.py",
        "ui/app.py",
        "ui/styles.py",
        "ui/config_manager.py",
        "ui/printer_selector.py",
        "ui/preview_window.py"
    ]
    
    syntax_errors = []
    for file_path in python_files:
        try:
            with open(file_path, 'r') as f:
                code = f.read()
            compile(code, file_path, 'exec')
        except SyntaxError as e:
            syntax_errors.append(f"{file_path}: {e}")
        except Exception as e:
            syntax_errors.append(f"{file_path}: {e}")
    
    if syntax_errors:
        print("✗ Syntax errors found:")
        for error in syntax_errors:
            print(f"  - {error}")
        return False
    else:
        print("✓ All Python files have valid syntax")
        return True

def test_module_structure():
    """Test module structure and imports"""
    print("Testing module structure...")
    
    # Add current directory to Python path
    sys.path.insert(0, '.')
    
    # Test that modules can be imported (syntax check)
    modules_to_test = [
        "ui.styles",
        "ui.config_manager", 
        "ui.printer_selector",
        "ui.preview_window",
        "ui.app"
    ]
    
    import_errors = []
    for module_name in modules_to_test:
        try:
            # Just check if we can import the module for syntax
            __import__(module_name)
        except ImportError as e:
            # ImportError is expected if tkinter not available
            if "tkinter" not in str(e):
                import_errors.append(f"{module_name}: {e}")
        except Exception as e:
            import_errors.append(f"{module_name}: {e}")
    
    # Filter out tkinter-related errors (expected in headless environment)
    tkinter_errors = [e for e in import_errors if "tkinter" in e.lower()]
    other_errors = [e for e in import_errors if "tkinter" not in e.lower()]
    
    if other_errors:
        print("✗ Import errors found:")
        for error in other_errors:
            print(f"  - {error}")
        return False
    else:
        print("✓ Module structure valid (tkinter not available in this environment)")
        if tkinter_errors:
            print(f"  Note: {len(tkinter_errors)} tkinter-related import errors (expected)")
        return True

def test_requirements():
    """Test requirements.txt"""
    print("Testing requirements.txt...")
    
    if not os.path.exists("requirements.txt"):
        print("✗ requirements.txt missing")
        return False
    
    try:
        with open("requirements.txt", 'r') as f:
            content = f.read()
        
        if "Pillow" in content:
            print("✓ requirements.txt contains Pillow dependency")
            return True
        else:
            print("✗ requirements.txt missing Pillow dependency")
            return False
    except Exception as e:
        print(f"✗ Error reading requirements.txt: {e}")
        return False

def test_documentation():
    """Test documentation completeness"""
    print("Testing documentation...")
    
    if not os.path.exists("README.md"):
        print("✗ README.md missing")
        return False
    
    try:
        with open("README.md", 'r') as f:
            content = f.read()
        
        # Check for key sections
        required_sections = [
            "Features",
            "Installation", 
            "Usage",
            "Configuration",
            "Architecture"
        ]
        
        missing_sections = []
        for section in required_sections:
            if section not in content:
                missing_sections.append(section)
        
        if missing_sections:
            print(f"✗ Missing sections in README.md: {missing_sections}")
            return False
        else:
            print("✓ README.md contains all required sections")
            return True
            
    except Exception as e:
        print(f"✗ Error reading README.md: {e}")
        return False

def main():
    """Run all tests"""
    print("Virtual Printer Manager - UI Structure Test")
    print("=" * 50)
    
    tests = [
        test_file_structure,
        test_media_json,
        test_config_directory,
        test_python_syntax,
        test_module_structure,
        test_requirements,
        test_documentation
    ]
    
    passed = 0
    total = len(tests)
    
    for test in tests:
        print()
        if test():
            passed += 1
    
    print()
    print("=" * 50)
    print(f"Test Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("✅ All tests passed! UI structure is complete and valid.")
        print()
        print("To run the application:")
        print("1. Ensure you have a GUI environment (Windows/macOS/Linux desktop)")
        print("2. Install dependencies: pip install -r requirements.txt")
        print("3. Run: python main.py")
        return True
    else:
        print("❌ Some tests failed. Please check the errors above.")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
