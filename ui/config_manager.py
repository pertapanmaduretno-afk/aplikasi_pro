import json
import os
from typing import Dict, List, Optional, Any
import logging

class ConfigManager:
    """Manage save/load preset configurations for printer settings"""
    
    def __init__(self, config_dir: str = "config"):
        """Initialize configuration manager
        
        Args:
            config_dir: Directory to store configuration files
        """
        self.config_dir = config_dir
        self.presets_file = os.path.join(config_dir, "presets.json")
        self.logger = logging.getLogger(__name__)
        
        # Ensure config directory exists
        os.makedirs(config_dir, exist_ok=True)
        
        # Initialize presets file if it doesn't exist
        if not os.path.exists(self.presets_file):
            self._initialize_presets_file()
    
    def _initialize_presets_file(self):
        """Create initial presets.json file"""
        initial_data = {"presets": {}}
        try:
            with open(self.presets_file, 'w', encoding='utf-8') as f:
                json.dump(initial_data, f, indent=2, ensure_ascii=False)
            self.logger.info("Initialized presets.json file")
        except Exception as e:
            self.logger.error(f"Failed to initialize presets file: {e}")
    
    def _load_presets_data(self) -> Dict[str, Any]:
        """Load presets data from JSON file"""
        try:
            with open(self.presets_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except FileNotFoundError:
            self.logger.warning("Presets file not found, creating new one")
            self._initialize_presets_file()
            return {"presets": {}}
        except json.JSONDecodeError as e:
            self.logger.error(f"Invalid JSON in presets file: {e}")
            return {"presets": {}}
        except Exception as e:
            self.logger.error(f"Error loading presets: {e}")
            return {"presets": {}}
    
    def _save_presets_data(self, data: Dict[str, Any]) -> bool:
        """Save presets data to JSON file"""
        try:
            with open(self.presets_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            return True
        except Exception as e:
            self.logger.error(f"Failed to save presets: {e}")
            return False
    
    def save_preset(self, preset_name: str, config_dict: Dict[str, Any]) -> bool:
        """Save a configuration preset
        
        Args:
            preset_name: Name of the preset
            config_dict: Configuration dictionary to save
            
        Returns:
            bool: True if saved successfully
        """
        if not preset_name or not preset_name.strip():
            self.logger.error("Preset name cannot be empty")
            return False
        
        preset_name = preset_name.strip()
        
        # Load existing data
        data = self._load_presets_data()
        
        # Add or update preset
        data["presets"][preset_name] = {
            **config_dict,
            "created": self._get_timestamp(),
            "modified": self._get_timestamp()
        }
        
        # Save data
        success = self._save_presets_data(data)
        
        if success:
            self.logger.info(f"Preset '{preset_name}' saved successfully")
        else:
            self.logger.error(f"Failed to save preset '{preset_name}'")
        
        return success
    
    def load_preset(self, preset_name: str) -> Optional[Dict[str, Any]]:
        """Load a configuration preset
        
        Args:
            preset_name: Name of the preset to load
            
        Returns:
            Dict containing configuration or None if not found
        """
        if not preset_name:
            self.logger.warning("No preset name provided for loading")
            return None
        
        data = self._load_presets_data()
        
        if preset_name in data["presets"]:
            preset_data = data["presets"][preset_name].copy()
            # Remove metadata fields
            preset_data.pop("created", None)
            preset_data.pop("modified", None)
            
            self.logger.info(f"Preset '{preset_name}' loaded successfully")
            return preset_data
        else:
            self.logger.warning(f"Preset '{preset_name}' not found")
            return None
    
    def list_all_presets(self) -> List[str]:
        """Get list of all available preset names
        
        Returns:
            List of preset names
        """
        data = self._load_presets_data()
        preset_names = list(data["presets"].keys())
        preset_names.sort()  # Sort alphabetically
        
        self.logger.debug(f"Found {len(preset_names)} presets")
        return preset_names
    
    def delete_preset(self, preset_name: str) -> bool:
        """Delete a configuration preset
        
        Args:
            preset_name: Name of the preset to delete
            
        Returns:
            bool: True if deleted successfully
        """
        if not preset_name:
            self.logger.warning("No preset name provided for deletion")
            return False
        
        data = self._load_presets_data()
        
        if preset_name in data["presets"]:
            del data["presets"][preset_name]
            success = self._save_presets_data(data)
            
            if success:
                self.logger.info(f"Preset '{preset_name}' deleted successfully")
            else:
                self.logger.error(f"Failed to delete preset '{preset_name}'")
            
            return success
        else:
            self.logger.warning(f"Preset '{preset_name}' not found for deletion")
            return False
    
    def get_preset_info(self, preset_name: str) -> Optional[Dict[str, Any]]:
        """Get detailed information about a preset including metadata
        
        Args:
            preset_name: Name of the preset
            
        Returns:
            Dict containing preset info with metadata or None
        """
        if not preset_name:
            return None
        
        data = self._load_presets_data()
        return data["presets"].get(preset_name)
    
    def preset_exists(self, preset_name: str) -> bool:
        """Check if a preset exists
        
        Args:
            preset_name: Name to check
            
        Returns:
            bool: True if preset exists
        """
        data = self._load_presets_data()
        return preset_name in data["presets"]
    
    def _get_timestamp(self) -> str:
        """Get current timestamp for metadata"""
        from datetime import datetime
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    def export_presets(self, export_path: str) -> bool:
        """Export all presets to a file
        
        Args:
            export_path: Path to export file
            
        Returns:
            bool: True if export successful
        """
        try:
            data = self._load_presets_data()
            with open(export_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            self.logger.info(f"Presets exported to {export_path}")
            return True
        except Exception as e:
            self.logger.error(f"Failed to export presets: {e}")
            return False
    
    def import_presets(self, import_path: str, overwrite: bool = False) -> bool:
        """Import presets from a file
        
        Args:
            import_path: Path to import file
            overwrite: Whether to overwrite existing presets
            
        Returns:
            bool: True if import successful
        """
        try:
            with open(import_path, 'r', encoding='utf-8') as f:
                import_data = json.load(f)
            
            if "presets" not in import_data:
                self.logger.error("Invalid import file format")
                return False
            
            current_data = self._load_presets_data()
            imported_count = 0
            skipped_count = 0
            
            for name, preset_data in import_data["presets"].items():
                if name in current_data["presets"] and not overwrite:
                    skipped_count += 1
                    continue
                
                current_data["presets"][name] = {
                    **preset_data,
                    "imported": self._get_timestamp()
                }
                imported_count += 1
            
            success = self._save_presets_data(current_data)
            
            if success:
                self.logger.info(f"Imported {imported_count} presets, skipped {skipped_count}")
            else:
                self.logger.error("Failed to save imported presets")
            
            return success
            
        except Exception as e:
            self.logger.error(f"Failed to import presets: {e}")
            return False

# Create global config manager instance
config_manager = ConfigManager()
