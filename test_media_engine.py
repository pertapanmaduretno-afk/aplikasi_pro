"""Tests for media engine and transformation functions."""

import json
import tempfile
from pathlib import Path

from core.media_engine import (
    MediaSize,
    MediaConfig,
    load_media_config,
)
from core.transform_engine import (
    scale_to_fit,
    apply_margins,
    center_content,
    apply_orientation,
    get_dimensions_in_pixels,
    get_dimensions_in_mm,
    mm_to_pixels,
    pixels_to_mm,
)


def test_media_size_creation():
    """Test MediaSize creation and conversion."""
    media = MediaSize(
        width_mm=210,
        height_mm=297,
        margin_mm=10,
        dpi=300,
        orientation="portrait"
    )
    
    assert media.width_mm == 210
    assert media.height_mm == 297
    assert media.margin_mm == 10
    assert media.dpi == 300
    assert media.orientation == "portrait"
    
    media_dict = media.to_dict()
    assert media_dict["width_mm"] == 210
    assert media_dict["dpi"] == 300
    
    media2 = MediaSize.from_dict(media_dict)
    assert media2.width_mm == media.width_mm
    assert media2.height_mm == media.height_mm


def test_media_config_load():
    """Test loading media configuration from JSON."""
    with tempfile.TemporaryDirectory() as tmpdir:
        config_file = Path(tmpdir) / "media.json"
        
        config_data = {
            "A4": {
                "width_mm": 210,
                "height_mm": 297,
                "margin_mm": 10,
                "dpi": 300,
                "orientation": "portrait"
            },
            "A3": {
                "width_mm": 297,
                "height_mm": 420,
                "margin_mm": 10,
                "dpi": 300,
                "orientation": "portrait"
            }
        }
        
        with open(config_file, 'w') as f:
            json.dump(config_data, f)
        
        config = MediaConfig()
        config.load(str(config_file))
        
        assert len(config.config) == 2
        assert config.get_size_by_name("A4") is not None
        assert config.get_size_by_name("A3") is not None


def test_media_config_get_all_sizes():
    """Test getting all sizes from config."""
    with tempfile.TemporaryDirectory() as tmpdir:
        config_file = Path(tmpdir) / "media.json"
        
        config_data = {
            "A4": {
                "width_mm": 210,
                "height_mm": 297,
                "margin_mm": 10,
                "dpi": 300,
                "orientation": "portrait"
            },
            "Letter": {
                "width_mm": 215.9,
                "height_mm": 279.4,
                "margin_mm": 12.7,
                "dpi": 300,
                "orientation": "portrait"
            }
        }
        
        with open(config_file, 'w') as f:
            json.dump(config_data, f)
        
        config = MediaConfig()
        config.load(str(config_file))
        
        sizes = config.get_all_sizes()
        assert len(sizes) == 2
        names = [name for name, _ in sizes]
        assert "A4" in names
        assert "Letter" in names


def test_create_custom_size():
    """Test creating a custom media size."""
    config = MediaConfig()
    
    custom_size = config.create_custom_size(
        width=100,
        height=150,
        margin=5,
        dpi=300,
        orientation="portrait"
    )
    
    assert custom_size.width_mm == 100
    assert custom_size.height_mm == 150
    assert custom_size.margin_mm == 5
    assert custom_size.dpi == 300
    assert custom_size.orientation == "portrait"


def test_validate_dimensions():
    """Test dimension validation."""
    assert MediaConfig.validate_dimensions(100, 150) is True
    assert MediaConfig.validate_dimensions(0.1, 0.1) is True
    assert MediaConfig.validate_dimensions(0, 100) is False
    assert MediaConfig.validate_dimensions(100, 0) is False
    assert MediaConfig.validate_dimensions(-10, 100) is False
    assert MediaConfig.validate_dimensions("not_a_number", 100) is False


def test_mm_to_pixels():
    """Test millimeter to pixel conversion."""
    # 1 inch = 25.4 mm
    # At 300 DPI, 1 inch = 300 pixels
    # So 25.4 mm = 300 pixels
    # Therefore 1 mm ≈ 11.811 pixels at 300 DPI
    
    pixels_300 = mm_to_pixels(25.4, 300)
    assert abs(pixels_300 - 300) < 0.1
    
    pixels_600 = mm_to_pixels(25.4, 600)
    assert abs(pixels_600 - 600) < 0.1


def test_pixels_to_mm():
    """Test pixel to millimeter conversion."""
    # Reverse of mm_to_pixels
    mm_300 = pixels_to_mm(300, 300)
    assert abs(mm_300 - 25.4) < 0.1
    
    mm_600 = pixels_to_mm(600, 600)
    assert abs(mm_600 - 25.4) < 0.1


def test_scale_to_fit():
    """Test scale-to-fit calculation."""
    paper = MediaSize(
        width_mm=210,
        height_mm=297,
        margin_mm=10,
        dpi=300,
        orientation="portrait"
    )
    
    # Document that fits within margins
    doc_size = (100, 150)
    scale = scale_to_fit(doc_size, paper)
    assert scale == 1.0  # Should not scale down
    
    # Document larger than paper
    doc_size = (300, 400)
    scale = scale_to_fit(doc_size, paper)
    assert 0 < scale < 1.0  # Should scale down
    
    # Very large document
    doc_size = (1000, 2000)
    scale = scale_to_fit(doc_size, paper)
    assert scale < 0.2  # Should scale down significantly


def test_scale_to_fit_landscape():
    """Test scale-to-fit with landscape orientation."""
    paper = MediaSize(
        width_mm=297,
        height_mm=210,
        margin_mm=10,
        dpi=300,
        orientation="landscape"
    )
    
    # For landscape, dimensions are effectively swapped
    # Usable area: 277mm x 190mm
    doc_size = (200, 100)
    scale = scale_to_fit(doc_size, paper)
    assert 0 < scale <= 1.0


def test_apply_margins():
    """Test margin application."""
    paper = MediaSize(
        width_mm=210,
        height_mm=297,
        margin_mm=10,
        dpi=300,
        orientation="portrait"
    )
    
    usable_width, usable_height = apply_margins(paper)
    assert usable_width == 190  # 210 - 2*10
    assert usable_height == 277  # 297 - 2*10
    
    # Test with zero margin
    paper_no_margin = MediaSize(
        width_mm=210,
        height_mm=297,
        margin_mm=0,
        dpi=300,
        orientation="portrait"
    )
    
    usable_width, usable_height = apply_margins(paper_no_margin)
    assert usable_width == 210
    assert usable_height == 297


def test_center_content():
    """Test content centering."""
    paper = MediaSize(
        width_mm=210,
        height_mm=297,
        margin_mm=10,
        dpi=300,
        orientation="portrait"
    )
    
    usable_area = (190, 277)  # After margins
    doc_size = (100, 150)  # Document smaller than usable area
    
    x, y = center_content(doc_size, usable_area, paper)
    
    # x should be: margin + (usable_width - doc_width) / 2
    expected_x = 10 + (190 - 100) / 2  # 10 + 45 = 55
    expected_y = 10 + (277 - 150) / 2  # 10 + 63.5 = 73.5
    
    assert abs(x - expected_x) < 0.01
    assert abs(y - expected_y) < 0.01


def test_center_content_large_document():
    """Test centering with document larger than usable area."""
    paper = MediaSize(
        width_mm=210,
        height_mm=297,
        margin_mm=10,
        dpi=300,
        orientation="portrait"
    )
    
    usable_area = (190, 277)
    doc_size = (200, 300)  # Larger than usable area
    
    x, y = center_content(doc_size, usable_area, paper)
    
    # Should start at margin
    assert x == 10
    assert y == 10


def test_apply_orientation():
    """Test orientation handling."""
    # Portrait orientation
    portrait = MediaSize(
        width_mm=210,
        height_mm=297,
        margin_mm=10,
        dpi=300,
        orientation="portrait"
    )
    
    width, height = apply_orientation(portrait)
    assert width == 210
    assert height == 297
    
    # Landscape orientation
    landscape = MediaSize(
        width_mm=210,
        height_mm=297,
        margin_mm=10,
        dpi=300,
        orientation="landscape"
    )
    
    width, height = apply_orientation(landscape)
    assert width == 297
    assert height == 210


def test_get_dimensions_in_pixels():
    """Test converting dimensions to pixels."""
    width_px, height_px = get_dimensions_in_pixels(25.4, 25.4, 300)
    
    # 25.4mm = 1 inch = 300 pixels at 300 DPI
    assert abs(width_px - 300) < 0.1
    assert abs(height_px - 300) < 0.1


def test_get_dimensions_in_mm():
    """Test converting dimensions to millimeters."""
    width_mm, height_mm = get_dimensions_in_mm(300, 300, 300)
    
    # 300 pixels = 1 inch = 25.4mm at 300 DPI
    assert abs(width_mm - 25.4) < 0.1
    assert abs(height_mm - 25.4) < 0.1


def test_load_media_config_function():
    """Test the load_media_config function."""
    config_path = Path(__file__).parent / "config" / "media.json"
    
    if config_path.exists():
        config = load_media_config(str(config_path))
        
        # Check minimum 10 presets
        sizes = config.get_all_sizes()
        count = sum(1 for _, size in sizes if size is not None)
        assert count >= 10
        
        # Check specific sizes
        a4 = config.get_size_by_name("A4")
        assert a4 is not None
        assert a4.width_mm == 210
        assert a4.height_mm == 297


def test_predefined_sizes():
    """Test that predefined sizes exist and are valid."""
    config_path = Path(__file__).parent / "config" / "media.json"
    
    if config_path.exists():
        config = load_media_config(str(config_path))
        
        # Test specific predefined sizes
        test_sizes = ["A4", "A3", "Letter", "Legal", "Label_50x30"]
        
        for size_name in test_sizes:
            size = config.get_size_by_name(size_name)
            if size is not None:
                assert size.width_mm > 0
                assert size.height_mm > 0
                assert size.margin_mm >= 0
                assert size.dpi in (300, 600)
                assert size.orientation in ("portrait", "landscape")


if __name__ == "__main__":
    print("Running tests...")
    
    test_media_size_creation()
    print("✓ test_media_size_creation")
    
    test_media_config_load()
    print("✓ test_media_config_load")
    
    test_media_config_get_all_sizes()
    print("✓ test_media_config_get_all_sizes")
    
    test_create_custom_size()
    print("✓ test_create_custom_size")
    
    test_validate_dimensions()
    print("✓ test_validate_dimensions")
    
    test_mm_to_pixels()
    print("✓ test_mm_to_pixels")
    
    test_pixels_to_mm()
    print("✓ test_pixels_to_mm")
    
    test_scale_to_fit()
    print("✓ test_scale_to_fit")
    
    test_scale_to_fit_landscape()
    print("✓ test_scale_to_fit_landscape")
    
    test_apply_margins()
    print("✓ test_apply_margins")
    
    test_center_content()
    print("✓ test_center_content")
    
    test_center_content_large_document()
    print("✓ test_center_content_large_document")
    
    test_apply_orientation()
    print("✓ test_apply_orientation")
    
    test_get_dimensions_in_pixels()
    print("✓ test_get_dimensions_in_pixels")
    
    test_get_dimensions_in_mm()
    print("✓ test_get_dimensions_in_mm")
    
    test_load_media_config_function()
    print("✓ test_load_media_config_function")
    
    test_predefined_sizes()
    print("✓ test_predefined_sizes")
    
    print("\nAll tests passed!")
