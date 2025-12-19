# Custom Media Configuration Engine

A JSON-based custom media (paper size) engine with comprehensive transformation functions for document processing and printing.

## Overview

This engine provides:
- **Media Configuration Management**: Load and manage predefined paper sizes and custom dimensions
- **Transformation Functions**: Scale, center, apply margins, and handle orientation
- **DPI Support**: 300 and 600 DPI precision
- **Dimension Precision**: All calculations with ±1mm tolerance

## Components

### 1. Configuration File (`config/media.json`)

Defines paper sizes with their properties:

```json
{
  "A4": {
    "width_mm": 210,
    "height_mm": 297,
    "margin_mm": 10,
    "dpi": 300,
    "orientation": "portrait"
  }
}
```

**Predefined Sizes** (minimum 10):
- A3, A4, A5
- Letter, Legal
- Tabloid
- Business Card (90x50)
- Label (50x30)
- Ticket (80x120)
- Envelope DL
- Custom (placeholder for user-defined sizes)

### 2. Media Engine (`core/media_engine.py`)

#### `MediaSize` Class
Represents a paper/media configuration with dimensions, margins, DPI, and orientation.

```python
media = MediaSize(
    width_mm=210,
    height_mm=297,
    margin_mm=10,
    dpi=300,
    orientation="portrait"
)
```

#### `MediaConfig` Class
Manages loading, validation, and storage of media configurations.

**Key Methods:**
- `load(filename)` - Load configuration from JSON file
- `save(filename)` - Save configuration to JSON file
- `get_all_sizes()` - Get all configured sizes
- `get_size_by_name(name)` - Get specific size by name
- `create_custom_size(width, height, margin, dpi, orientation)` - Create custom size
- `validate_dimensions(width, height)` - Validate paper dimensions

#### Utility Functions
- `load_media_config(filename)` - Convenience function to load configuration

### 3. Transform Engine (`core/transform_engine.py`)

Transformation functions for document and media handling.

#### Core Transformation Functions

**`scale_to_fit(document_size, paper_size)`**
- Calculates scale factor to fit document on paper
- Preserves aspect ratio
- Doesn't enlarge documents (max scale = 1.0)

Example:
```python
from core.transform_engine import scale_to_fit

scale = scale_to_fit((100, 150), paper_size)  # Returns 0.8 to fit
```

**`apply_margins(paper_size)`**
- Calculates usable area after margin subtraction
- Returns (usable_width_mm, usable_height_mm)

Example:
```python
from core.transform_engine import apply_margins

usable_width, usable_height = apply_margins(paper_size)
```

**`center_content(document_size, usable_area, paper_size)`**
- Calculates positioning to center content on paper
- Returns (x_offset_mm, y_offset_mm) from top-left corner

Example:
```python
from core.transform_engine import center_content

x, y = center_content((100, 150), (190, 277), paper_size)
```

**`apply_orientation(paper_size)`**
- Gets effective dimensions considering orientation
- Swaps dimensions for landscape orientation
- Returns (width_mm, height_mm)

Example:
```python
from core.transform_engine import apply_orientation

width, height = apply_orientation(paper_size)
```

#### Dimension Conversion Functions

**`mm_to_pixels(mm, dpi)`**
- Converts millimeters to pixels
- Returns pixels as float

**`pixels_to_mm(pixels, dpi)`**
- Converts pixels to millimeters
- Returns millimeters as float

**`get_dimensions_in_pixels(width_mm, height_mm, dpi)`**
- Converts dimension pair to pixels
- Returns (width_px, height_px)

**`get_dimensions_in_mm(width_px, height_px, dpi)`**
- Converts dimension pair to millimeters
- Returns (width_mm, height_mm)

## Usage Examples

### Loading Media Configuration

```python
from core.media_engine import load_media_config

# Load configuration
config = load_media_config("config/media.json")

# Get specific size
a4 = config.get_size_by_name("A4")
print(f"A4 dimensions: {a4.width_mm}mm x {a4.height_mm}mm")

# Get all sizes
all_sizes = config.get_all_sizes()
for name, size in all_sizes:
    if size:  # Skip None entries like "Custom"
        print(f"{name}: {size.width_mm}mm x {size.height_mm}mm")
```

### Creating Custom Sizes

```python
from core.media_engine import MediaConfig

config = MediaConfig()
config.load("config/media.json")

# Create custom size
custom = config.create_custom_size(
    width=100,
    height=150,
    margin=5,
    dpi=300,
    orientation="portrait"
)
```

### Transforming Documents

```python
from core.transform_engine import (
    scale_to_fit,
    apply_margins,
    center_content,
    apply_orientation,
    get_dimensions_in_pixels
)

# Get paper
paper = config.get_size_by_name("A4")

# Document to fit
doc_size = (150, 200)  # mm

# 1. Calculate scale to fit
scale = scale_to_fit(doc_size, paper)
scaled_doc = (doc_size[0] * scale, doc_size[1] * scale)

# 2. Get usable area (accounting for margins)
usable_area = apply_margins(paper)

# 3. Center content
x_offset, y_offset = center_content(scaled_doc, usable_area, paper)

# 4. Get dimensions in pixels
width_px, height_px = get_dimensions_in_pixels(paper.width_mm, paper.height_mm, paper.dpi)
```

## Specifications

### Supported Dimensions
- All dimensions in millimeters (mm)
- Minimum supported: 0.1mm
- Maximum: Unlimited (practical limits apply)

### Supported DPI
- 300 DPI (standard)
- 600 DPI (high quality)

### Supported Orientations
- Portrait: Width < Height
- Landscape: Width > Height

### Precision
- Calculations maintain ±1mm tolerance
- Pixel calculations derived from precise DPI conversion
- 1 inch = 25.4mm (industry standard)

## Testing

Run the test suite:

```bash
python test_media_engine.py
```

Tests cover:
- MediaSize creation and conversion
- Configuration loading and validation
- Dimension calculations
- Scale-to-fit with aspect ratio preservation
- Margin application
- Content centering (portrait and landscape)
- Orientation handling
- DPI conversions (300 and 600)
- Predefined size validation (minimum 10 sizes)

## File Structure

```
project/
├── config/
│   └── media.json              # Media configuration file
├── core/
│   ├── __init__.py             # Package initialization
│   ├── media_engine.py         # Media configuration management
│   └── transform_engine.py     # Transformation functions
├── test_media_engine.py        # Comprehensive test suite
├── README.md                   # This file
├── .gitignore                  # Git ignore rules
└── __init__.py                 # Root package initialization
```

## API Reference

### MediaSize

```python
class MediaSize:
    width_mm: float
    height_mm: float
    margin_mm: float
    dpi: int  # 300 or 600
    orientation: str  # "portrait" or "landscape"
    
    def to_dict() -> Dict[str, Any]
    @staticmethod
    def from_dict(data: Dict[str, Any]) -> MediaSize
```

### MediaConfig

```python
class MediaConfig:
    def load(filename: str) -> None
    def save(filename: str) -> None
    def get_all_sizes() -> List[tuple[str, Optional[MediaSize]]]
    def get_size_by_name(name: str) -> Optional[MediaSize]
    def create_custom_size(width, height, margin, dpi, orientation) -> MediaSize
    @staticmethod
    def validate_dimensions(width: float, height: float) -> bool
```

## Error Handling

The engine validates all inputs and raises appropriate exceptions:

- `FileNotFoundError`: Configuration file not found
- `ValueError`: Invalid JSON, missing fields, or invalid values
- Invalid dimensions or DPI values are caught and reported clearly

## Performance Considerations

- Configuration loading is efficient for typical use (10-100 sizes)
- Transformations are O(1) operations with minimal overhead
- No external dependencies beyond Python standard library
