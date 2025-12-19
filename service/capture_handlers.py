"""
Capture handlers for different print job formats (EMF, XPS, PDF).
"""
import os
import tempfile
import logging
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Optional, Tuple
import subprocess
import json

from core.job_metadata import JobMetadata, PrintFormat, JobStatus
from datetime import datetime

logger = logging.getLogger(__name__)


class BaseCaptureHandler(ABC):
    """Base class for print job capture handlers."""
    
    def __init__(self, temp_dir: str = None):
        self.temp_dir = temp_dir or tempfile.gettempdir()
        self.conversion_cache = {}
    
    @abstractmethod
    def can_handle(self, file_path: str) -> bool:
        """Check if this handler can process the given file."""
        pass
    
    @abstractmethod
    def extract_metadata(self, file_path: str) -> JobMetadata:
        """Extract metadata from the print job file."""
        pass
    
    @abstractmethod
    def convert_to_pdf(self, file_path: str, output_path: str) -> bool:
        """Convert print job to PDF format."""
        pass
    
    def create_temp_file(self, suffix: str) -> str:
        """Create a temporary file for processing."""
        fd, path = tempfile.mkstemp(suffix=suffix, dir=self.temp_dir)
        os.close(fd)
        return path
    
    def cleanup_temp_files(self, *file_paths: str):
        """Clean up temporary files."""
        for file_path in file_paths:
            try:
                if file_path and os.path.exists(file_path):
                    os.remove(file_path)
                    logger.debug(f"Cleaned up temp file: {file_path}")
            except OSError as e:
                logger.warning(f"Failed to cleanup temp file {file_path}: {e}")


class GDICaptureHandler(BaseCaptureHandler):
    """
    Handles GDI-based print jobs (EMF files from Office applications).
    Supports Word, Excel, and other GDI-based applications.
    """
    
    def __init__(self, temp_dir: str = None):
        super().__init__(temp_dir)
        # Windows GDI applications typically create EMF files
        self.supported_extensions = {'.emf'}
    
    def can_handle(self, file_path: str) -> bool:
        """Check if file is an EMF file."""
        if not file_path or not os.path.exists(file_path):
            return False
        
        file_ext = Path(file_path).suffix.lower()
        return file_ext in self.supported_extensions
    
    def extract_metadata(self, file_path: str) -> JobMetadata:
        """Extract metadata from EMF file."""
        logger.info(f"Extracting metadata from EMF file: {file_path}")
        
        try:
            # Get basic file info
            stat = os.stat(file_path)
            file_size = stat.st_size
            
            # EMF files typically contain vector graphics
            # We estimate page count based on file size (rough approximation)
            # Real implementation would parse EMF structures
            estimated_pages = max(1, file_size // (500 * 1024))  # ~500KB per page estimate
            
            # Default document dimensions (A4)
            default_width_mm = 210.0
            default_height_mm = 297.0
            
            # Try to determine source application from file path or context
            source_app = self._detect_source_app(file_path)
            
            return JobMetadata(
                source_app=source_app,
                timestamp=datetime.fromtimestamp(stat.st_ctime),
                page_count=estimated_pages,
                original_width_mm=default_width_mm,
                original_height_mm=default_height_mm,
                format=PrintFormat.EMF,
                file_path=file_path,
                metadata={
                    'file_size': file_size,
                    'detected_by': 'GDI handler'
                }
            )
            
        except Exception as e:
            logger.error(f"Failed to extract EMF metadata: {e}")
            raise
    
    def convert_to_pdf(self, file_path: str, output_path: str) -> bool:
        """Convert EMF to PDF."""
        logger.info(f"Converting EMF to PDF: {file_path} -> {output_path}")
        
        try:
            # Method 1: Try using Windows built-in tools if available
            if self._try_windows_conversion(file_path, output_path):
                return True
            
            # Method 2: Try Python libraries for EMF conversion
            if self._try_python_conversion(file_path, output_path):
                return True
            
            # Method 3: Fallback - create a basic PDF with placeholder
            return self._create_fallback_pdf(output_path)
            
        except Exception as e:
            logger.error(f"EMF to PDF conversion failed: {e}")
            return False
    
    def _detect_source_app(self, file_path: str) -> str:
        """Attempt to detect the source application."""
        file_name = os.path.basename(file_path).lower()
        path_parts = os.path.dirname(file_path).lower()
        
        if 'word' in path_parts or 'winword' in file_name:
            return "Microsoft Word"
        elif 'excel' in path_parts or 'excel' in file_name:
            return "Microsoft Excel"
        elif 'powerpoint' in path_parts or 'ppt' in file_name:
            return "Microsoft PowerPoint"
        else:
            return "GDI Application"
    
    def _try_windows_conversion(self, file_path: str, output_path: str) -> bool:
        """Try Windows-specific conversion tools."""
        try:
            # Try using printui or similar Windows tools
            # This is a placeholder - real implementation would use Windows APIs
            logger.debug("Attempting Windows-specific EMF conversion")
            return False
        except Exception:
            return False
    
    def _try_python_conversion(self, file_path: str, output_path: str) -> bool:
        """Try Python libraries for EMF conversion."""
        try:
            # Placeholder for EMF to PDF conversion
            # Real implementation would use libraries like:
            # - pywin32 for Windows APIs
            # - PIL for image conversion
            # - reportlab for PDF creation
            logger.debug("Attempting Python-based EMF conversion")
            
            # For now, create a simple placeholder PDF
            return self._create_fallback_pdf(output_path, f"Converted EMF from {file_path}")
            
        except Exception as e:
            logger.error(f"Python EMF conversion failed: {e}")
            return False
    
    def _create_fallback_pdf(self, output_path: str, content: str = "EMF Content") -> bool:
        """Create a basic PDF as fallback."""
        try:
            from reportlab.pdfgen import canvas
            from reportlab.lib.pagesizes import letter
            
            c = canvas.Canvas(output_path, pagesize=letter)
            width, height = letter
            
            c.drawString(100, height - 100, f"Converted Print Job")
            c.drawString(100, height - 130, f"Source: EMF Format")
            c.drawString(100, height - 160, f"Note: {content}")
            c.drawString(100, height - 200, "This is a placeholder PDF generated during conversion.")
            c.save()
            
            logger.info(f"Created fallback PDF: {output_path}")
            return True
            
        except ImportError:
            logger.warning("reportlab not available for fallback PDF creation")
            return False
        except Exception as e:
            logger.error(f"Fallback PDF creation failed: {e}")
            return False


class XpsCaptureHandler(BaseCaptureHandler):
    """
    Handles XPS-based print jobs from UWP applications.
    Supports Photos, Photo Viewer, and other XPS-generating apps.
    """
    
    def __init__(self, temp_dir: str = None):
        super().__init__(temp_dir)
        self.supported_extensions = {'.xps'}
    
    def can_handle(self, file_path: str) -> bool:
        """Check if file is an XPS file."""
        if not file_path or not os.path.exists(file_path):
            return False
        
        file_ext = Path(file_path).suffix.lower()
        return file_ext in self.supported_extensions
    
    def extract_metadata(self, file_path: str) -> JobMetadata:
        """Extract metadata from XPS file."""
        logger.info(f"Extracting metadata from XPS file: {file_path}")
        
        try:
            stat = os.stat(file_path)
            file_size = stat.st_size
            
            # XPS files are typically smaller and can contain multiple pages
            # Estimate page count based on file size
            estimated_pages = max(1, file_size // (300 * 1024))  # ~300KB per page estimate
            
            # Try to parse XPS structure for actual page count
            actual_pages = self._parse_xps_page_count(file_path)
            if actual_pages:
                estimated_pages = actual_pages
            
            # Default document dimensions
            default_width_mm = 210.0
            default_height_mm = 297.0
            
            # Try to get actual dimensions from XPS
            dimensions = self._get_xps_dimensions(file_path)
            if dimensions:
                width_mm, height_mm = dimensions
            else:
                width_mm, height_mm = default_width_mm, default_height_mm
            
            source_app = self._detect_source_app(file_path)
            
            return JobMetadata(
                source_app=source_app,
                timestamp=datetime.fromtimestamp(stat.st_ctime),
                page_count=estimated_pages,
                original_width_mm=width_mm,
                original_height_mm=height_mm,
                format=PrintFormat.XPS,
                file_path=file_path,
                metadata={
                    'file_size': file_size,
                    'detected_by': 'XPS handler'
                }
            )
            
        except Exception as e:
            logger.error(f"Failed to extract XPS metadata: {e}")
            raise
    
    def convert_to_pdf(self, file_path: str, output_path: str) -> bool:
        """Convert XPS to PDF."""
        logger.info(f"Converting XPS to PDF: {file_path} -> {output_path}")
        
        try:
            # Method 1: Try using Windows built-in tools
            if self._try_windows_xps_conversion(file_path, output_path):
                return True
            
            # Method 2: Try Python libraries
            if self._try_python_xps_conversion(file_path, output_path):
                return True
            
            # Method 3: Fallback
            return self._create_fallback_pdf(output_path, "Converted XPS Content")
            
        except Exception as e:
            logger.error(f"XPS to PDF conversion failed: {e}")
            return False
    
    def _parse_xps_page_count(self, file_path: str) -> Optional[int]:
        """Parse XPS file to get actual page count."""
        try:
            # XPS is a ZIP-based format, we can examine the structure
            import zipfile
            
            with zipfile.ZipFile(file_path, 'r') as xps_zip:
                # Look for Pages folder in XPS structure
                page_files = [f for f in xps_zip.namelist() if '/Pages/' in f and f.endswith('.fpage')]
                return len(page_files) if page_files else None
                
        except Exception as e:
            logger.debug(f"Could not parse XPS page count: {e}")
            return None
    
    def _get_xps_dimensions(self, file_path: str) -> Optional[Tuple[float, float]]:
        """Extract document dimensions from XPS file."""
        try:
            # This would parse XPS FixedDocument structure
            # Placeholder implementation
            return None
        except Exception:
            return None
    
    def _detect_source_app(self, file_path: str) -> str:
        """Detect source application for XPS file."""
        file_name = os.path.basename(file_path).lower()
        path_parts = os.path.dirname(file_path).lower()
        
        if 'photos' in path_parts or 'photo' in file_name:
            return "Photos"
        elif 'photo viewer' in path_parts:
            return "Photo Viewer"
        else:
            return "XPS Application"
    
    def _try_windows_xps_conversion(self, file_path: str, output_path: str) -> bool:
        """Try Windows-specific XPS to PDF conversion."""
        try:
            # Windows 10+ has built-in XPS to PDF conversion
            # This would use Windows APIs or command-line tools
            logger.debug("Attempting Windows-specific XPS conversion")
            return False
        except Exception:
            return False
    
    def _try_python_xps_conversion(self, file_path: str, output_path: str) -> bool:
        """Try Python libraries for XPS conversion."""
        try:
            # Placeholder for XPS to PDF conversion
            # Real implementation would use libraries like:
            # - Pillow for image processing
            # - pdf2image for conversion
            logger.debug("Attempting Python-based XPS conversion")
            return self._create_fallback_pdf(output_path, "Converted XPS Document")
            
        except Exception as e:
            logger.error(f"Python XPS conversion failed: {e}")
            return False
    
    def _create_fallback_pdf(self, output_path: str, content: str = "XPS Content") -> bool:
        """Create a basic PDF as fallback."""
        try:
            from reportlab.pdfgen import canvas
            from reportlab.lib.pagesizes import letter
            
            c = canvas.Canvas(output_path, pagesize=letter)
            width, height = letter
            
            c.drawString(100, height - 100, "Converted XPS Document")
            c.drawString(100, height - 130, f"Source: XPS Format")
            c.drawString(100, height - 160, f"Note: {content}")
            c.drawString(100, height - 200, "This is a placeholder PDF generated during XPS conversion.")
            c.save()
            
            logger.info(f"Created XPS fallback PDF: {output_path}")
            return True
            
        except ImportError:
            logger.warning("reportlab not available for XPS fallback PDF creation")
            return False
        except Exception as e:
            logger.error(f"XPS fallback PDF creation failed: {e}")
            return False


class PdfCaptureHandler(BaseCaptureHandler):
    """
    Handles PDF print jobs captured before printing.
    These are already PDF files that need metadata extraction.
    """
    
    def __init__(self, temp_dir: str = None):
        super().__init__(temp_dir)
        self.supported_extensions = {'.pdf'}
    
    def can_handle(self, file_path: str) -> bool:
        """Check if file is a PDF file."""
        if not file_path or not os.path.exists(file_path):
            return False
        
        file_ext = Path(file_path).suffix.lower()
        return file_ext in self.supported_extensions
    
    def extract_metadata(self, file_path: str) -> JobMetadata:
        """Extract metadata from PDF file."""
        logger.info(f"Extracting metadata from PDF file: {file_path}")
        
        try:
            stat = os.stat(file_path)
            file_size = stat.st_size
            
            # Extract actual PDF metadata
            pdf_info = self._extract_pdf_info(file_path)
            
            page_count = pdf_info.get('page_count', 1)
            width_mm = pdf_info.get('width_mm', 210.0)  # Default A4
            height_mm = pdf_info.get('height_mm', 297.0)
            source_app = pdf_info.get('source_app', 'PDF Application')
            
            return JobMetadata(
                source_app=source_app,
                timestamp=datetime.fromtimestamp(stat.st_ctime),
                page_count=page_count,
                original_width_mm=width_mm,
                original_height_mm=height_mm,
                format=PrintFormat.PDF,
                file_path=file_path,
                metadata={
                    'file_size': file_size,
                    'detected_by': 'PDF handler',
                    'pdf_info': pdf_info
                }
            )
            
        except Exception as e:
            logger.error(f"Failed to extract PDF metadata: {e}")
            raise
    
    def convert_to_pdf(self, file_path: str, output_path: str) -> bool:
        """PDF is already in target format, just copy or optimize."""
        logger.info(f"Processing PDF (copy/optimize): {file_path} -> {output_path}")
        
        try:
            # For PDFs, we can either copy the file or optimize it
            # For now, just copy the file
            import shutil
            shutil.copy2(file_path, output_path)
            
            logger.info(f"PDF processed successfully: {output_path}")
            return True
            
        except Exception as e:
            logger.error(f"PDF processing failed: {e}")
            return False
    
    def _extract_pdf_info(self, file_path: str) -> dict:
        """Extract detailed information from PDF file."""
        try:
            # Try using PyPDF2 or similar library
            try:
                import PyPDF2
                
                with open(file_path, 'rb') as file:
                    pdf_reader = PyPDF2.PdfReader(file)
                    
                    page_count = len(pdf_reader.pages)
                    
                    # Try to get page dimensions from first page
                    first_page = pdf_reader.pages[0]
                    width = float(first_page.mediabox.width)
                    height = float(first_page.mediabox.height)
                    
                    # Convert points to mm (1 point = 0.352778 mm)
                    width_mm = width * 0.352778
                    height_mm = height * 0.352778
                    
                    # Try to extract PDF metadata
                    metadata = pdf_reader.metadata
                    source_app = "PDF Document"
                    
                    if metadata:
                        creator = metadata.get('/Creator', '')
                        producer = metadata.get('/Producer', '')
                        if creator:
                            source_app = creator
                        elif producer:
                            source_app = producer
                    
                    return {
                        'page_count': page_count,
                        'width_mm': width_mm,
                        'height_mm': height_mm,
                        'source_app': source_app,
                        'pdf_version': pdf_reader.pdf_header,
                        'metadata': dict(metadata) if metadata else {}
                    }
                    
            except ImportError:
                logger.warning("PyPDF2 not available for PDF parsing")
                # Fallback to basic estimation
                return {
                    'page_count': 1,
                    'width_mm': 210.0,
                    'height_mm': 297.0,
                    'source_app': 'PDF Document'
                }
                
        except Exception as e:
            logger.error(f"Failed to extract PDF info: {e}")
            return {
                'page_count': 1,
                'width_mm': 210.0,
                'height_mm': 297.0,
                'source_app': 'PDF Document'
            }


class CaptureHandlerFactory:
    """Factory for creating appropriate capture handlers."""
    
    def __init__(self, temp_dir: str = None):
        self.handlers = [
            PdfCaptureHandler(temp_dir),
            XpsCaptureHandler(temp_dir),
            GDICaptureHandler(temp_dir)
        ]
    
    def get_handler(self, file_path: str) -> Optional[BaseCaptureHandler]:
        """Get appropriate handler for file type."""
        for handler in self.handlers:
            if handler.can_handle(file_path):
                return handler
        return None
    
    def get_all_handlers(self) -> list:
        """Get all available handlers."""
        return self.handlers
    
    def process_file(self, file_path: str) -> Optional[JobMetadata]:
        """Process a file and return metadata if successful."""
        handler = self.get_handler(file_path)
        if not handler:
            logger.warning(f"No handler found for file: {file_path}")
            return None
        
        try:
            metadata = handler.extract_metadata(file_path)
            logger.info(f"Successfully processed file: {file_path}")
            return metadata
        except Exception as e:
            logger.error(f"Failed to process file {file_path}: {e}")
            return None
    
    def convert_to_pdf(self, file_path: str, output_path: str) -> bool:
        """Convert file to PDF using appropriate handler."""
        handler = self.get_handler(file_path)
        if not handler:
            logger.warning(f"No handler found for conversion: {file_path}")
            return False
        
        return handler.convert_to_pdf(file_path, output_path)