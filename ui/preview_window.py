import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from PIL import Image, ImageTk
import os
import logging
from typing import Optional, Dict, Any
import json

class PreviewWindow:
    """Widget for displaying print preview and handling zoom controls"""
    
    def __init__(self, parent, callback: Optional[callable] = None):
        """Initialize preview window
        
        Args:
            parent: Parent widget
            callback: Optional callback for when preview settings change
        """
        self.parent = parent
        self.callback = callback
        self.logger = logging.getLogger(__name__)
        
        # Preview state
        self.current_image: Optional[Image.Image] = None
        self.displayed_image: Optional[ImageTk.PhotoImage] = None
        self.zoom_factor = 1.0
        self.min_zoom = 0.1
        self.max_zoom = 5.0
        self.original_size = (0, 0)
        self.current_size = (0, 0)
        
        # Preview area dimensions
        self.preview_width = 600
        self.preview_height = 800
        
        # Current configuration for preview
        self.current_config = {}
        
        self._create_widgets()
        
        # Load default preview
        self._create_default_preview()
    
    def _create_widgets(self):
        """Create the preview window widgets"""
        # Main container frame
        self.frame = ttk.Frame(self.parent)
        
        # Top controls frame
        controls_frame = ttk.Frame(self.frame)
        controls_frame.grid(row=0, column=0, sticky='ew', pady=(0, 5))
        
        # Title
        title_label = ttk.Label(controls_frame, text="Print Preview", style='Title.TLabel')
        title_label.grid(row=0, column=0, sticky='w', padx=(0, 10))
        
        # Zoom controls
        zoom_frame = ttk.Frame(controls_frame)
        zoom_frame.grid(row=0, column=1, sticky='e')
        
        self.zoom_out_btn = ttk.Button(
            zoom_frame,
            text="🔍➖",
            command=self.zoom_out,
            width=4,
            style='Secondary.TButton'
        )
        self.zoom_out_btn.grid(row=0, column=0, padx=(0, 2))
        
        self.zoom_label = ttk.Label(
            zoom_frame,
            text="100%",
            width=6,
            anchor='center'
        )
        self.zoom_label.grid(row=0, column=1, padx=2)
        
        self.zoom_in_btn = ttk.Button(
            zoom_frame,
            text="🔍➕",
            command=self.zoom_in,
            width=4,
            style='Secondary.TButton'
        )
        self.zoom_in_btn.grid(row=0, column=2, padx=(2, 0))
        
        self.fit_btn = ttk.Button(
            zoom_frame,
            text="Fit",
            command=self.fit_to_window,
            width=6,
            style='Primary.TButton'
        )
        self.fit_btn.grid(row=0, column=3, padx=(10, 0))
        
        self.actual_size_btn = ttk.Button(
            zoom_frame,
            text="100%",
            command=self.set_actual_size,
            width=6,
            style='Primary.TButton'
        )
        self.actual_size_btn.grid(row=0, column=4, padx=(2, 0))
        
        # Preview canvas container
        canvas_container = ttk.Frame(self.frame)
        canvas_container.grid(row=1, column=0, sticky='nsew')
        
        # Canvas with scrollbars
        self.canvas = tk.Canvas(
            canvas_container,
            bg='white',
            highlightthickness=1,
            highlightbackground='gray',
            width=self.preview_width,
            height=self.preview_height
        )
        
        # Scrollbars
        v_scrollbar = ttk.Scrollbar(canvas_container, orient="vertical", command=self.canvas.yview)
        h_scrollbar = ttk.Scrollbar(canvas_container, orient="horizontal", command=self.canvas.xview)
        
        self.canvas.configure(yscrollcommand=v_scrollbar.set, xscrollcommand=h_scrollbar.set)
        
        # Grid canvas and scrollbars
        self.canvas.grid(row=0, column=0, sticky='nsew')
        v_scrollbar.grid(row=0, column=1, sticky='ns')
        h_scrollbar.grid(row=1, column=0, sticky='ew')
        
        # Configure container grid
        canvas_container.grid_columnconfigure(0, weight=1)
        canvas_container.grid_rowconfigure(0, weight=1)
        
        # Bottom info bar
        info_frame = ttk.Frame(self.frame)
        info_frame.grid(row=2, column=0, sticky='ew', pady=(5, 0))
        
        self.info_label = ttk.Label(
            info_frame,
            text="No image loaded",
            style='Status.TLabel'
        )
        self.info_label.grid(row=0, column=0, sticky='w')
        
        # File operations frame
        file_frame = ttk.Frame(info_frame)
        file_frame.grid(row=0, column=1, sticky='e')
        
        ttk.Button(
            file_frame,
            text="📁 Load",
            command=self.load_preview_image,
            style='Secondary.TButton'
        ).grid(row=0, column=0, padx=(10, 2))
        
        ttk.Button(
            file_frame,
            text="💾 Save",
            command=self.save_preview_image,
            style='Secondary.TButton'
        ).grid(row=0, column=1, padx=2)
        
        # Configure main frame grid
        self.frame.grid_columnconfigure(0, weight=1)
        self.frame.grid_rowconfigure(1, weight=1)
        
        # Bind canvas events
        self.canvas.bind("<MouseWheel>", self._on_mousewheel)
        self.canvas.bind("<Button-1>", self._on_canvas_click)
        
        # Bind keyboard shortcuts
        self.parent.bind('<Control-plus>', lambda e: self.zoom_in())
        self.parent.bind('<Control-minus>', lambda e: self.zoom_out())
        self.parent.bind('<Control-0>', lambda e: self.fit_to_window())
        self.parent.bind('<Control-1>', lambda e: self.set_actual_size())
        
    def _create_default_preview(self):
        """Create a default preview showing paper layout"""
        try:
            # Create a simple paper layout preview
            width, height = 400, 600
            
            # Create white background
            image = Image.new('RGB', (width, height), 'white')
            
            # Add border
            from PIL import ImageDraw
            draw = ImageDraw.Draw(image)
            draw.rectangle([(10, 10), (width-10, height-10)], outline='black', width=2)
            
            # Add some text to show layout
            try:
                from PIL import ImageFont
                # Try to use a default font, fallback if not available
                font = ImageFont.load_default()
            except:
                font = None
            
            # Add paper size info
            info_text = "Preview Ready"
            if font:
                draw.text((50, 50), info_text, fill='black', font=font)
            else:
                draw.text((50, 50), info_text, fill='black')
            
            # Add page outline
            margin = 50
            draw.rectangle([(margin, margin), (width-margin, height-margin)], 
                         outline='gray', width=1)
            
            # Add fold lines
            draw.line([(width//2, margin), (width//2, height-margin)], fill='lightgray', width=1)
            draw.line([(margin, height//2), (width-margin, height//2)], fill='lightgray', width=1)
            
            self.load_preview_image_object(image)
            
        except Exception as e:
            self.logger.error(f"Error creating default preview: {e}")
            self.info_label.config(text="Error creating preview")
    
    def load_preview_image(self) -> bool:
        """Open file dialog to load a preview image
        
        Returns:
            bool: True if image loaded successfully
        """
        file_path = filedialog.askopenfilename(
            title="Load Preview Image",
            filetypes=[
                ("Image files", "*.png *.jpg *.jpeg *.bmp *.gif *.tiff"),
                ("PNG files", "*.png"),
                ("JPEG files", "*.jpg *.jpeg"),
                ("All files", "*.*")
            ]
        )
        
        if file_path:
            try:
                image = Image.open(file_path)
                return self.load_preview_image_object(image, file_path)
            except Exception as e:
                error_msg = f"Error loading image: {e}"
                self.logger.error(error_msg)
                messagebox.showerror("Error", error_msg)
                return False
        
        return False
    
    def load_preview_image_object(self, image: Image.Image, file_path: Optional[str] = None) -> bool:
        """Load an image object for preview
        
        Args:
            image: PIL Image object
            file_path: Optional file path for reference
            
        Returns:
            bool: True if loaded successfully
        """
        try:
            # Store original image
            self.current_image = image.copy()
            self.original_size = image.size
            self.current_size = image.size
            self.zoom_factor = 1.0
            
            # Convert to RGB if necessary
            if image.mode != 'RGB':
                image = image.convert('RGB')
            
            # Display the image
            self._display_image(image)
            
            # Update info
            filename = os.path.basename(file_path) if file_path else "Generated Preview"
            size_mb = (image.size[0] * image.size[1] * len(image.getbands())) / (1024 * 1024)
            
            info_text = f"{filename} - {image.size[0]}×{image.size[1]}px ({size_mb:.1f}MB)"
            self.info_label.config(text=info_text)
            
            # Update status
            self.logger.info(f"Preview image loaded: {image.size}")
            
            # Call callback if provided
            if self.callback:
                try:
                    self.callback('image_loaded', {
                        'image': image,
                        'size': image.size,
                        'file_path': file_path
                    })
                except Exception as e:
                    self.logger.error(f"Error in preview callback: {e}")
            
            return True
            
        except Exception as e:
            error_msg = f"Error processing image: {e}"
            self.logger.error(error_msg)
            self.info_label.config(text="Error loading image")
            messagebox.showerror("Error", error_msg)
            return False
    
    def _display_image(self, image: Image.Image):
        """Display an image on the canvas with current zoom"""
        try:
            # Resize image based on zoom factor
            new_width = int(image.width * self.zoom_factor)
            new_height = int(image.height * self.zoom_factor)
            
            if new_width <= 0 or new_height <= 0:
                return
            
            # Resize image
            resized_image = image.resize((new_width, new_height), Image.Resampling.LANCZOS)
            
            # Convert to PhotoImage
            self.displayed_image = ImageTk.PhotoImage(resized_image)
            
            # Clear canvas and display image
            self.canvas.delete("all")
            self.canvas.create_image(
                new_width // 2, new_height // 2,
                image=self.displayed_image
            )
            
            # Update scroll region
            self.canvas.configure(scrollregion=self.canvas.bbox("all"))
            
            # Update zoom label
            self.zoom_label.config(text=f"{int(self.zoom_factor * 100)}%")
            
            # Update current size
            self.current_size = (new_width, new_height)
            
        except Exception as e:
            self.logger.error(f"Error displaying image: {e}")
    
    def zoom_in(self):
        """Zoom in on the preview"""
        if self.current_image and self.zoom_factor < self.max_zoom:
            self.zoom_factor = min(self.zoom_factor * 1.2, self.max_zoom)
            self._display_image(self.current_image)
            self.logger.debug(f"Zoomed in to {self.zoom_factor:.1%}")
    
    def zoom_out(self):
        """Zoom out on the preview"""
        if self.current_image and self.zoom_factor > self.min_zoom:
            self.zoom_factor = max(self.zoom_factor / 1.2, self.min_zoom)
            self._display_image(self.current_image)
            self.logger.debug(f"Zoomed out to {self.zoom_factor:.1%}")
    
    def fit_to_window(self):
        """Fit the image to the preview window"""
        if not self.current_image:
            return
        
        try:
            # Calculate zoom to fit image in preview area with some padding
            padding = 20
            available_width = self.preview_width - padding * 2
            available_height = self.preview_height - padding * 2
            
            width_ratio = available_width / self.original_size[0]
            height_ratio = available_height / self.original_size[1]
            
            self.zoom_factor = min(width_ratio, height_ratio, 1.0)  # Don't zoom in beyond 100%
            self._display_image(self.current_image)
            
            self.logger.debug(f"Fitted to window at {self.zoom_factor:.1%}")
            
        except Exception as e:
            self.logger.error(f"Error fitting to window: {e}")
    
    def set_actual_size(self):
        """Set zoom to 100% (actual size)"""
        if self.current_image:
            self.zoom_factor = 1.0
            self._display_image(self.current_image)
            self.logger.debug("Set zoom to 100%")
    
    def update_preview_on_config_change(self, config: Dict[str, Any]):
        """Update preview based on configuration changes
        
        Args:
            config: Configuration dictionary with printer, paper, DPI settings
        """
        self.current_config.update(config)
        
        try:
            # Generate preview based on current configuration
            self._generate_preview_from_config()
            
            # Call callback if provided
            if self.callback:
                try:
                    self.callback('config_updated', config)
                except Exception as e:
                    self.logger.error(f"Error in preview config callback: {e}")
                    
        except Exception as e:
            self.logger.error(f"Error updating preview: {e}")
    
    def _generate_preview_from_config(self):
        """Generate preview image based on current configuration"""
        try:
            # Extract configuration
            paper_size = self.current_config.get('paper_size', {})
            dpi = self.current_config.get('dpi', 300)
            printer = self.current_config.get('printer', '')
            
            # Create paper layout preview
            width_mm = paper_size.get('width', 210)
            height_mm = paper_size.get('height', 297)
            
            # Convert mm to pixels at specified DPI
            width_px = int((width_mm / 25.4) * dpi)
            height_px = int((height_mm / 25.4) * dpi)
            
            # Create preview image (scaled down for performance)
            max_preview_size = 400
            scale = min(max_preview_size / max(width_px, height_px), 1.0)
            
            preview_width = int(width_px * scale)
            preview_height = int(height_px * scale)
            
            # Create image
            image = Image.new('RGB', (preview_width, preview_height), 'white')
            draw = ImageDraw.Draw(image)
            
            # Draw border
            border_width = max(1, int(2 * scale))
            draw.rectangle([(1, 1), (preview_width-1, preview_height-1)], 
                         outline='black', width=border_width)
            
            # Draw margins (0.5 inch margins)
            margin_px = int((0.5 / 25.4) * dpi * scale)
            draw.rectangle([(margin_px, margin_px), 
                          (preview_width-margin_px, preview_height-margin_px)], 
                         outline='red', width=1)
            
            # Add text information
            try:
                font_size = max(8, int(12 * scale))
                from PIL import ImageFont
                font = ImageFont.load_default()
            except:
                font = None
            
            info_lines = [
                f"Paper: {width_mm}×{height_mm}mm",
                f"DPI: {dpi}",
                f"Printer: {printer or 'Not selected'}",
                f"Size: {width_px}×{height_px}px"
            ]
            
            y_offset = 10
            for line in info_lines:
                if font:
                    draw.text((10, y_offset), line, fill='black', font=font)
                else:
                    draw.text((10, y_offset), line, fill='black')
                y_offset += 15
            
            # Add grid pattern to show printable area
            grid_spacing = max(20, int(50 * scale))
            for x in range(margin_px, preview_width - margin_px, grid_spacing):
                draw.line([(x, margin_px), (x, preview_height - margin_px)], 
                         fill='lightblue', width=1)
            for y in range(margin_px, preview_height - margin_px, grid_spacing):
                draw.line([(margin_px, y), (preview_width - margin_px, y)], 
                         fill='lightblue', width=1)
            
            self.load_preview_image_object(image)
            
        except Exception as e:
            self.logger.error(f"Error generating preview from config: {e}")
            self.info_label.config(text="Error generating preview")
    
    def save_preview_image(self) -> bool:
        """Save the current preview image
        
        Returns:
            bool: True if saved successfully
        """
        if not self.current_image:
            messagebox.showwarning("No Image", "No preview image to save")
            return False
        
        file_path = filedialog.asksaveasfilename(
            title="Save Preview Image",
            defaultextension=".png",
            filetypes=[
                ("PNG files", "*.png"),
                ("JPEG files", "*.jpg"),
                ("All files", "*.*")
            ]
        )
        
        if file_path:
            try:
                self.current_image.save(file_path)
                self.logger.info(f"Preview saved to {file_path}")
                messagebox.showinfo("Saved", f"Preview saved to {file_path}")
                return True
            except Exception as e:
                error_msg = f"Error saving image: {e}"
                self.logger.error(error_msg)
                messagebox.showerror("Error", error_msg)
                return False
        
        return False
    
    def _on_mousewheel(self, event):
        """Handle mouse wheel scrolling"""
        self.canvas.yview_scroll(int(-1*(event.delta/120)), "units")
    
    def _on_canvas_click(self, event):
        """Handle canvas click events"""
        # Focus the canvas for keyboard shortcuts
        self.canvas.focus_set()
    
    def get_current_image(self) -> Optional[Image.Image]:
        """Get the current preview image
        
        Returns:
            PIL Image object or None
        """
        return self.current_image
    
    def get_current_zoom(self) -> float:
        """Get current zoom factor
        
        Returns:
            Zoom factor (1.0 = 100%)
        """
        return self.zoom_factor
    
    def set_zoom(self, zoom_factor: float):
        """Set zoom factor
        
        Args:
            zoom_factor: Zoom factor between min_zoom and max_zoom
        """
        if self.current_image:
            self.zoom_factor = max(self.min_zoom, min(zoom_factor, self.max_zoom))
            self._display_image(self.current_image)
    
    def pack(self, **kwargs):
        """Pack the widget (forward to frame)"""
        self.frame.pack(**kwargs)
    
    def grid(self, **kwargs):
        """Grid the widget (forward to frame)"""
        self.frame.grid(**kwargs)
    
    def place(self, **kwargs):
        """Place the widget (forward to frame)"""
        self.frame.place(**kwargs)
