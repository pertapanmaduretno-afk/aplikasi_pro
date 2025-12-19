import json
from pathlib import Path
from typing import Optional, List, Dict, Any


class MediaSize:
    """Represents a paper/media size configuration."""
    
    def __init__(
        self,
        width_mm: float,
        height_mm: float,
        margin_mm: float,
        dpi: int,
        orientation: str
    ):
        """
        Initialize a MediaSize.
        
        Args:
            width_mm: Width in millimeters
            height_mm: Height in millimeters
            margin_mm: Margin in millimeters
            dpi: Dots per inch (300 or 600)
            orientation: 'portrait' or 'landscape'
        """
        self.width_mm = width_mm
        self.height_mm = height_mm
        self.margin_mm = margin_mm
        self.dpi = dpi
        self.orientation = orientation
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary representation."""
        return {
            "width_mm": self.width_mm,
            "height_mm": self.height_mm,
            "margin_mm": self.margin_mm,
            "dpi": self.dpi,
            "orientation": self.orientation
        }
    
    @staticmethod
    def from_dict(data: Dict[str, Any]) -> "MediaSize":
        """Create MediaSize from dictionary."""
        return MediaSize(
            width_mm=data["width_mm"],
            height_mm=data["height_mm"],
            margin_mm=data["margin_mm"],
            dpi=data["dpi"],
            orientation=data["orientation"]
        )


class MediaConfig:
    """Manages media configuration loading, validation, and storage."""
    
    def __init__(self):
        self.config: Dict[str, MediaSize] = {}
        self.config_path: Optional[Path] = None
    
    def load(self, filename: str) -> None:
        """
        Load media configuration from JSON file.
        
        Args:
            filename: Path to the media.json file
            
        Raises:
            FileNotFoundError: If file doesn't exist
            ValueError: If JSON is invalid or required fields are missing
        """
        self.config_path = Path(filename)
        
        if not self.config_path.exists():
            raise FileNotFoundError(f"Media configuration file not found: {filename}")
        
        try:
            with open(self.config_path, 'r') as f:
                data = json.load(f)
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON in {filename}: {e}")
        
        self.config.clear()
        
        for name, config_data in data.items():
            if not config_data:  # Skip empty entries like "Custom": {}
                self.config[name] = None
                continue
            
            try:
                self._validate_config_entry(config_data)
                media_size = MediaSize.from_dict(config_data)
                self.config[name] = media_size
            except (KeyError, ValueError) as e:
                raise ValueError(f"Invalid configuration for '{name}': {e}")
    
    def _validate_config_entry(self, config_data: Dict[str, Any]) -> None:
        """
        Validate a configuration entry has all required fields.
        
        Args:
            config_data: Configuration dictionary to validate
            
        Raises:
            ValueError: If required fields are missing or invalid
        """
        required_fields = ["width_mm", "height_mm", "margin_mm", "dpi", "orientation"]
        
        for field in required_fields:
            if field not in config_data:
                raise ValueError(f"Missing required field: {field}")
        
        # Validate field types and values
        try:
            width = float(config_data["width_mm"])
            height = float(config_data["height_mm"])
            margin = float(config_data["margin_mm"])
            dpi = int(config_data["dpi"])
            orientation = str(config_data["orientation"])
            
            if width <= 0 or height <= 0:
                raise ValueError("width_mm and height_mm must be positive")
            
            if margin < 0:
                raise ValueError("margin_mm must be non-negative")
            
            if dpi not in (300, 600):
                raise ValueError("dpi must be 300 or 600")
            
            if orientation not in ("portrait", "landscape"):
                raise ValueError("orientation must be 'portrait' or 'landscape'")
        
        except (TypeError, ValueError) as e:
            raise ValueError(f"Invalid field type or value: {e}")
    
    def save(self, filename: str) -> None:
        """
        Save media configuration to JSON file.
        
        Args:
            filename: Path where to save the media.json file
        """
        config_data = {}
        
        for name, media_size in self.config.items():
            if media_size is None:
                config_data[name] = {}
            else:
                config_data[name] = media_size.to_dict()
        
        output_path = Path(filename)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_path, 'w') as f:
            json.dump(config_data, f, indent=2)
    
    def get_all_sizes(self) -> List[tuple[str, Optional[MediaSize]]]:
        """
        Get all configured sizes.
        
        Returns:
            List of (name, MediaSize) tuples
        """
        return list(self.config.items())
    
    def get_size_by_name(self, name: str) -> Optional[MediaSize]:
        """
        Get a specific media size by name.
        
        Args:
            name: Name of the media size
            
        Returns:
            MediaSize object or None if not found
        """
        return self.config.get(name)
    
    def create_custom_size(
        self,
        width: float,
        height: float,
        margin: float,
        dpi: int,
        orientation: str
    ) -> MediaSize:
        """
        Create a custom media size.
        
        Args:
            width: Width in millimeters
            height: Height in millimeters
            margin: Margin in millimeters
            dpi: Dots per inch (300 or 600)
            orientation: 'portrait' or 'landscape'
            
        Returns:
            Created MediaSize object
            
        Raises:
            ValueError: If dimensions or parameters are invalid
        """
        if not self.validate_dimensions(width, height):
            raise ValueError(
                f"Invalid dimensions: width={width}, height={height}. "
                "Both must be positive numbers."
            )
        
        if margin < 0:
            raise ValueError(f"Margin must be non-negative: {margin}")
        
        if dpi not in (300, 600):
            raise ValueError(f"DPI must be 300 or 600, got {dpi}")
        
        if orientation not in ("portrait", "landscape"):
            raise ValueError(
                f"Orientation must be 'portrait' or 'landscape', got {orientation}"
            )
        
        media_size = MediaSize(
            width_mm=width,
            height_mm=height,
            margin_mm=margin,
            dpi=dpi,
            orientation=orientation
        )
        
        return media_size
    
    @staticmethod
    def validate_dimensions(width: float, height: float) -> bool:
        """
        Validate paper dimensions.
        
        Args:
            width: Width in millimeters
            height: Height in millimeters
            
        Returns:
            True if dimensions are valid, False otherwise
        """
        try:
            width_num = float(width)
            height_num = float(height)
            return width_num > 0 and height_num > 0
        except (TypeError, ValueError):
            return False


def load_media_config(filename: str) -> MediaConfig:
    """
    Load and return a media configuration.
    
    Args:
        filename: Path to the media.json file
        
    Returns:
        Loaded MediaConfig object
        
    Raises:
        FileNotFoundError: If file doesn't exist
        ValueError: If configuration is invalid
    """
    config = MediaConfig()
    config.load(filename)
    return config
