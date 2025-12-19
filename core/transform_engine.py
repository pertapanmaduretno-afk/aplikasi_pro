from typing import Tuple
from .media_engine import MediaSize


# Conversion constants
MM_TO_INCHES = 1 / 25.4


def mm_to_pixels(mm: float, dpi: int) -> float:
    """
    Convert millimeters to pixels.
    
    Args:
        mm: Value in millimeters
        dpi: Dots per inch
        
    Returns:
        Value in pixels
    """
    inches = mm * MM_TO_INCHES
    pixels = inches * dpi
    return pixels


def pixels_to_mm(pixels: float, dpi: int) -> float:
    """
    Convert pixels to millimeters.
    
    Args:
        pixels: Value in pixels
        dpi: Dots per inch
        
    Returns:
        Value in millimeters
    """
    inches = pixels / dpi
    mm = inches / MM_TO_INCHES
    return mm


def scale_to_fit(
    document_size: Tuple[float, float],
    paper_size: MediaSize
) -> float:
    """
    Calculate scale factor to fit document on paper without distortion.
    
    Preserves aspect ratio of the document.
    
    Args:
        document_size: Tuple of (width_mm, height_mm) for the document
        paper_size: MediaSize object for the paper
        
    Returns:
        Scale factor (float) where 1.0 = original size
    """
    # Get usable area (paper minus margins)
    usable_width = paper_size.width_mm - (2 * paper_size.margin_mm)
    usable_height = paper_size.height_mm - (2 * paper_size.margin_mm)
    
    # Handle portrait/landscape orientation
    if paper_size.orientation == "landscape":
        usable_width, usable_height = usable_height, usable_width
    
    document_width, document_height = document_size
    
    # Calculate scale factors for width and height
    scale_width = usable_width / document_width if document_width > 0 else 1.0
    scale_height = usable_height / document_height if document_height > 0 else 1.0
    
    # Use the smaller scale factor to maintain aspect ratio
    scale_factor = min(scale_width, scale_height)
    
    # Ensure scale factor is at most 1.0 (don't enlarge)
    return min(scale_factor, 1.0)


def apply_margins(paper_size: MediaSize) -> Tuple[float, float]:
    """
    Calculate usable area after margin subtraction.
    
    Args:
        paper_size: MediaSize object
        
    Returns:
        Tuple of (usable_width_mm, usable_height_mm)
    """
    usable_width = paper_size.width_mm - (2 * paper_size.margin_mm)
    usable_height = paper_size.height_mm - (2 * paper_size.margin_mm)
    
    # Ensure usable area is non-negative
    usable_width = max(usable_width, 0)
    usable_height = max(usable_height, 0)
    
    return (usable_width, usable_height)


def center_content(
    document_size: Tuple[float, float],
    usable_area: Tuple[float, float],
    paper_size: MediaSize
) -> Tuple[float, float]:
    """
    Calculate positioning to center content on paper.
    
    Args:
        document_size: Tuple of (width_mm, height_mm) for the document (scaled)
        usable_area: Tuple of (width_mm, height_mm) for usable area
        paper_size: MediaSize object (for orientation and margins)
        
    Returns:
        Tuple of (x_offset_mm, y_offset_mm) from top-left corner
    """
    doc_width, doc_height = document_size
    usable_width, usable_height = usable_area
    
    # Calculate centering offsets within usable area
    offset_x = (usable_width - doc_width) / 2 if usable_width > doc_width else 0
    offset_y = (usable_height - doc_height) / 2 if usable_height > doc_height else 0
    
    # Add margins to get absolute position from paper edge
    absolute_x = paper_size.margin_mm + offset_x
    absolute_y = paper_size.margin_mm + offset_y
    
    return (absolute_x, absolute_y)


def apply_orientation(
    paper_size: MediaSize
) -> Tuple[float, float]:
    """
    Get the effective dimensions considering orientation.
    
    Swaps dimensions if landscape orientation.
    
    Args:
        paper_size: MediaSize object
        
    Returns:
        Tuple of (width_mm, height_mm) after orientation is applied
    """
    width = paper_size.width_mm
    height = paper_size.height_mm
    
    if paper_size.orientation == "landscape":
        # Swap dimensions for landscape
        width, height = height, width
    
    return (width, height)


def get_dimensions_in_pixels(
    width_mm: float,
    height_mm: float,
    dpi: int
) -> Tuple[float, float]:
    """
    Convert dimensions from millimeters to pixels.
    
    Args:
        width_mm: Width in millimeters
        height_mm: Height in millimeters
        dpi: Dots per inch
        
    Returns:
        Tuple of (width_px, height_px)
    """
    width_px = mm_to_pixels(width_mm, dpi)
    height_px = mm_to_pixels(height_mm, dpi)
    
    return (width_px, height_px)


def get_dimensions_in_mm(
    width_px: float,
    height_px: float,
    dpi: int
) -> Tuple[float, float]:
    """
    Convert dimensions from pixels to millimeters.
    
    Args:
        width_px: Width in pixels
        height_px: Height in pixels
        dpi: Dots per inch
        
    Returns:
        Tuple of (width_mm, height_mm)
    """
    width_mm = pixels_to_mm(width_px, dpi)
    height_mm = pixels_to_mm(height_px, dpi)
    
    return (width_mm, height_mm)
