"""Core Module Tests

Unit tests for core functionality.
"""

import unittest
from core.constants import APP_NAME, APP_VERSION


class TestConstants(unittest.TestCase):
    """Test cases for constants module."""
    
    def test_app_name(self):
        """Test that app name is defined."""
        self.assertEqual(APP_NAME, "Virtual Printer")
    
    def test_app_version(self):
        """Test that app version is defined."""
        self.assertIsNotNone(APP_VERSION)


if __name__ == '__main__':
    unittest.main()
