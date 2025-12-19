"""
Epson-specific RAW formatting
Handles ESC/P-Raster, ESC/P2, and other Epson printer protocols
"""

import struct
import io
from typing import Tuple, Dict, Any, Optional

try:
    from PIL import Image, ImageFilter, ImageEnhance
    import numpy as np
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False
    # Mock for development
    class ImageMock:
        pass
    
    class Image:
        @staticmethod
        def open(*args, **kwargs): pass
        def convert(self, *args, **kwargs): return self
        def resize(self, *args, **kwargs): return self
        class Resampling:
            LANCZOS = 1
    
    class ImageFilter:
        class UnsharpMask:
            def __init__(self, *args, **kwargs): pass
    
    class ImageEnhance:
        class Contrast:
            def __init__(self, image): self.image = image
            def enhance(self, factor): return self.image
    
    class np:
        @staticmethod
        def array(*args, **kwargs): pass
        @staticmethod
        def clip(*args, **kwargs): pass
        @staticmethod
        def vstack(*args, **kwargs): return None
        @staticmethod
        def hstack(*args, **kwargs): return None
        @staticmethod
        def mean(*args, **kwargs): return None

from utils.logging import get_logger


class EpsonFormatter:
    """Formats data for Epson printers using ESC/P-Raster protocol"""
    
    def __init__(self):
        self.logger = get_logger()
        
        # Epson command constants
        self.ESC = b'\x1b'
        self.FS = b'\x1c'
        self.GS = b'\x1d'
        
        # Media size settings (in dots at 360 DPI)
        self.media_settings = {
            'A4': {'width_dots': 2551, 'height_dots': 3508},  # 210mm x 297mm at 360 DPI
            'A3': {'width_dots': 3508, 'height_dots': 4836},  # 297mm x 420mm at 360 DPI
            'Letter': {'width_dots': 2550, 'height_dots': 3300},  # 8.5" x 11" at 300 DPI
            'Legal': {'width_dots': 2550, 'height_dots': 4200},   # 8.5" x 14" at 300 DPI
            'A5': {'width_dots': 1748, 'height_dots': 2480},     # 148mm x 210mm at 300 DPI
            'A6': {'width_dots': 1240, 'height_dots': 1748}      # 105mm x 148mm at 300 DPI
        }
        
        # Quality settings
        self.quality_modes = {
            'draft': 0,
            'standard': 1,
            'best': 2
        }
    
    def format_for_epson(self, image_data: bytes, media_size: str = 'A4') -> bytes:
        """
        Format image data for Epson printer
        
        Args:
            image_data: Raw image bytes (PNG, BMP, etc.)
            media_size: Target media size ('A4', 'A3', 'Letter', etc.)
            
        Returns:
            Formatted RAW data for Epson printer
        """
        try:
            # Load and process image
            image = self._load_and_process_image(image_data)
            
            # Get media settings
            media_info = self.media_settings.get(media_size, self.media_settings['A4'])
            
            # Resize image to fit media
            processed_image = self._resize_for_media(image, media_info)
            
            # Convert to Epson raster format
            raster_data = self._convert_to_raster(processed_image, media_size)
            
            # Add Epson-specific headers and commands
            complete_data = self._add_epson_header(raster_data, media_info)
            complete_data = self._add_epson_footer(complete_data)
            
            self.logger.log_raw_data_info("Epson", len(complete_data), "ESC/P-Raster")
            
            return complete_data
            
        except Exception as e:
            self.logger.log_error("EPSON_FORMAT_FAILED", f"Failed to format for Epson: {e}", e)
            raise
    
    def add_epson_header(self, image_data: bytes) -> bytes:
        """
        Add Epson printer initialization sequence
        
        Args:
            image_data: Raw image data
            
        Returns:
            Data with Epson header commands
        """
        try:
            header = b''
            
            # Reset printer
            header += self.ESC + b'@'
            
            # Select ESC/P-Raster mode
            header += self.ESC + b'(R' + b'\x08\x00RESET'  # ESC(P command
            
            # Initialize graphics mode
            header += self.GS + b'(s'  # GS(s for graphics mode
            header += struct.pack('<BB', 1, 1)  # Unit in dots, horizontal/vertical pitch
            
            # Set quality mode (standard)
            header += self.ESC + b'(s' + struct.pack('<BB', 2, 1)  # Graphics quality
            
            # Set media size
            header += self.GS + b'(C'  # GS(C for media control
            header += struct.pack('<BBBB', 4, 0, 1, 1)  # Media settings
            
            # Initialize color mode if needed
            header += self.FS + b'!'  # FS! for color printing
            
            return header + image_data
            
        except Exception as e:
            self.logger.log_error("EPSON_HEADER_FAILED", f"Failed to add Epson header: {e}", e)
            return image_data
    
    def add_epson_footer(self, image_data: bytes) -> bytes:
        """
        Add Epson printer termination sequence
        
        Args:
            image_data: Complete image data with header
            
        Returns:
            Data with Epson footer commands
        """
        try:
            footer = b''
            
            # Form feed
            footer += self.ESC + b'J'  # Print and feed paper
            
            # Reset printer settings
            footer += self.ESC + b'@'  # Initialize printer
            
            return image_data + footer
            
        except Exception as e:
            self.logger.log_error("EPSON_FOOTER_FAILED", f"Failed to add Epson footer: {e}", e)
            return image_data
    
    def _load_and_process_image(self, image_data: bytes):
        """Load image and prepare for processing"""
        try:
            image = Image.open(io.BytesIO(image_data))
            
            # Convert to RGB if necessary
            if image.mode != 'RGB':
                image = image.convert('RGB')
            
            return image
            
        except Exception as e:
            self.logger.log_error("IMAGE_LOAD_FAILED", f"Failed to load image: {e}", e)
            raise
    
    def _resize_for_media(self, image, media_info: Dict[str, int]):
        """Resize image to fit media while maintaining aspect ratio"""
        try:
            target_width = media_info['width_dots']
            target_height = media_info['height_dots']
            
            # Get current dimensions
            current_width, current_height = image.size
            
            # Calculate scaling factor to fit within media dimensions
            scale_w = target_width / current_width
            scale_h = target_height / current_height
            scale = min(scale_w, scale_h, 1.0)  # Don't upscale
            
            # Calculate new dimensions
            new_width = int(current_width * scale)
            new_height = int(current_height * scale)
            
            # Resize image
            resized = image.resize((new_width, new_height), Image.Resampling.LANCZOS)
            
            return resized
            
        except Exception as e:
            self.logger.log_error("IMAGE_RESIZE_FAILED", f"Failed to resize image: {e}", e)
            return image
    
    def _convert_to_raster(self, image, media_size: str) -> bytes:
        """Convert PIL image to Epson ESC/P-Raster format"""
        try:
            # Convert to grayscale
            gray_image = image.convert('L')
            
            # Convert to numpy array for easier processing
            img_array = np.array(gray_image)
            
            # Threshold for black/white (simplified, real Epson might need dithering)
            binary_array = (img_array < 128).astype(np.uint8) * 255
            
            # Convert to bytes with proper formatting for Epson
            width, height = image.size
            raster_bytes = b''
            
            # Process in 8-pixel high bands (Epson's native resolution)
            for y in range(0, height, 8):
                # Get 8-line band
                band = binary_array[y:y+8, :]
                
                # Pad band if necessary
                if band.shape[0] < 8:
                    padding = np.zeros((8 - band.shape[0], width), dtype=np.uint8)
                    band = np.vstack([band, padding])
                
                # Convert band to bytes (8 pixels per byte, vertical stacking)
                for x in range(width):
                    byte_value = 0
                    for bit in range(8):
                        if bit < band.shape[0] and band[bit, x]:
                            byte_value |= (1 << (7 - bit))
                    raster_bytes += bytes([byte_value])
            
            return raster_bytes
            
        except Exception as e:
            self.logger.log_error("RASTER_CONVERSION_FAILED", f"Failed to convert to raster: {e}", e)
            raise
    
    def _add_epson_header(self, raster_data: bytes, media_info: Dict[str, int]) -> bytes:
        """Add comprehensive Epson header with raster data preparation"""
        try:
            header = b''
            
            # Printer reset
            header += self.ESC + b'@'
            
            # Initialize graphics mode
            header += self.GS + b'(G'  # Enter graphics mode
            header += struct.pack('<BB', 2, 0)  # Start graphics
            
            # Set raster graphics mode
            header += self.ESC + b'*' + bytes([33])  # ESC* mode 33 = raster graphics
            
            # Set data transmission format
            header += self.ESC + b'$' + b'\x00\x00'  # Set left margin
            header += self.ESC + b'\\' + struct.pack('<H', 100)  # Set right margin
            
            return header + raster_data
            
        except Exception as e:
            self.logger.log_error("EPSON_RASTER_HEADER_FAILED", f"Failed to add raster header: {e}", e)
            return raster_data
    
    def get_epson_settings(self, media_size: str, quality: str = 'standard') -> Dict[str, Any]:
        """Get Epson-specific settings for given media and quality"""
        try:
            media_info = self.media_settings.get(media_size, self.media_settings['A4'])
            quality_mode = self.quality_modes.get(quality, self.quality_modes['standard'])
            
            settings = {
                'media_size': media_size,
                'width_dots': media_info['width_dots'],
                'height_dots': media_info['height_dots'],
                'quality_mode': quality_mode,
                'dpi': 360,  # Standard Epson DPI
                'color_mode': 'color' if quality != 'draft' else 'monochrome',
                'paper_type': 'plain'  # Default paper type
            }
            
            return settings
            
        except Exception as e:
            self.logger.log_error("EPSON_SETTINGS_FAILED", f"Failed to get Epson settings: {e}", e)
            return {}


class EpsonFormatterESCP2(EpsonFormatter):
    """Extended ESC/P2 specific formatting"""
    
    def format_for_epson_escp2(self, image_data: bytes, media_size: str = 'A4') -> bytes:
        """
        Format using ESC/P2 protocol (older Epson printers)
        
        Args:
            image_data: Raw image bytes
            media_size: Target media size
            
        Returns:
            Formatted RAW data for ESC/P2 printers
        """
        try:
            # Load image
            image = self._load_and_process_image(image_data)
            
            # Process for ESC/P2 specific requirements
            processed_image = self._resize_for_media(image, self.media_settings.get(media_size, self.media_settings['A4']))
            
            # ESC/P2 specific formatting
            escp2_data = self._convert_to_escp2_raster(processed_image)
            
            # Add ESC/P2 header
            escp2_data = self._add_escp2_header(escp2_data)
            
            self.logger.log_raw_data_info("Epson ESC/P2", len(escp2_data), "ESC/P2")
            
            return escp2_data
            
        except Exception as e:
            self.logger.log_error("ESC/P2_FORMAT_FAILED", f"Failed to format for ESC/P2: {e}", e)
            raise
    
    def _convert_to_escp2_raster(self, image) -> bytes:
        """Convert image to ESC/P2 raster format"""
        try:
            # ESC/P2 has different byte ordering and compression
            gray_image = image.convert('L')
            img_array = np.array(gray_image)
            
            # ESC/P2 uses different thresholding
            binary_array = (img_array < 100).astype(np.uint8) * 255
            
            width, height = image.size
            raster_bytes = b''
            
            # Process in vertical strips (ESC/P2 format)
            for x in range(0, width, 8):
                strip = binary_array[:, x:x+8]
                if strip.shape[1] < 8:
                    # Pad strip
                    padding = np.zeros((strip.shape[0], 8 - strip.shape[1]), dtype=np.uint8)
                    strip = np.hstack([strip, padding])
                
                # Convert strip to bytes
                for y in range(height):
                    byte_value = 0
                    for bit in range(min(8, strip.shape[1])):
                        if strip[y, bit]:
                            byte_value |= (1 << bit)
                    raster_bytes += bytes([byte_value])
            
            return raster_bytes
            
        except Exception as e:
            self.logger.log_error("ESC/P2_RASTER_FAILED", f"Failed to convert to ESC/P2 raster: {e}", e)
            raise
    
    def _add_escp2_header(self, raster_data: bytes) -> bytes:
        """Add ESC/P2 specific header"""
        try:
            header = b''
            
            # Reset and initialize
            header += self.ESC + b'@'
            
            # Set graphics mode for ESC/P2
            header += self.ESC + b'*' + bytes([0])  # ESC/P2 graphics mode 0
            
            # Set line spacing for graphics
            header += self.ESC + b'3' + bytes([24])  # 1/3 inch line spacing
            
            return header + raster_data
            
        except Exception as e:
            self.logger.log_error("ESC/P2_HEADER_FAILED", f"Failed to add ESC/P2 header: {e}", e)
            return raster_data