import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import json
import logging
import os
import sys
from datetime import datetime
from typing import Dict, List, Any, Optional

from .styles import ThemeManager, GridManager, theme
from .config_manager import ConfigManager, config_manager
from .printer_selector import PrinterSelector
from .preview_window import PreviewWindow

class PrinterApp:
    """Main application window for printer management"""
    
    def __init__(self):
        """Initialize the main application"""
        self.logger = logging.getLogger(__name__)
        self.logger.info("Starting Printer Management Application")
        
        # Initialize main window
        self.root = tk.Tk()
        self.root.title("Virtual Printer Manager")
        self.root.geometry("1000x700")
        self.root.minsize(800, 600)
        
        # Configure logging
        self.setup_logging()
        
        # Current configuration state
        self.current_config = {
            'printer': '',
            'paper_size': {},
            'custom_width': 210.0,
            'custom_height': 297.0,
            'dpi': 300,
            'color_mode': 'color'
        }
        
        # Paper sizes loaded from media.json
        self.paper_sizes = []
        self.load_paper_sizes()
        
        # Preset management
        self.config_manager = config_manager
        
        # Initialize UI
        self.create_menu_bar()
        self.create_main_interface()
        self.create_status_bar()
        self.create_logging_console()
        
        # Load saved configuration
        self.load_application_settings()
        
        # Set up window closing handler
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
        
        self.logger.info("Application initialized successfully")
    
    def setup_logging(self):
        """Set up logging configuration"""
        # Create logs directory
        log_dir = "logs"
        os.makedirs(log_dir, exist_ok=True)
        
        # Configure logging
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(os.path.join(log_dir, "app.log")),
                logging.StreamHandler()
            ]
        )
        
        # Set logging level for this module
        logging.getLogger(__name__).setLevel(logging.INFO)
    
    def load_paper_sizes(self):
        """Load paper sizes from media.json"""
        try:
            with open('media.json', 'r', encoding='utf-8') as f:
                data = json.load(f)
                self.paper_sizes = data.get('paper_sizes', [])
                self.logger.info(f"Loaded {len(self.paper_sizes)} paper sizes")
        except FileNotFoundError:
            self.logger.warning("media.json not found, using default paper sizes")
            self.paper_sizes = [
                {"name": "A4", "width": 210, "height": 297, "unit": "mm"},
                {"name": "Letter", "width": 215.9, "height": 279.4, "unit": "mm"},
                {"name": "Custom", "width": 0, "height": 0, "unit": "mm"}
            ]
        except Exception as e:
            self.logger.error(f"Error loading paper sizes: {e}")
            self.paper_sizes = [
                {"name": "A4", "width": 210, "height": 297, "unit": "mm"},
                {"name": "Custom", "width": 0, "height": 0, "unit": "mm"}
            ]
    
    def create_menu_bar(self):
        """Create the application menu bar"""
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)
        
        # File menu
        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="File", menu=file_menu)
        file_menu.add_command(label="New Configuration", command=self.new_config, accelerator="Ctrl+N")
        file_menu.add_command(label="Save Preset...", command=self.save_preset_dialog, accelerator="Ctrl+S")
        file_menu.add_command(label="Load Preset...", command=self.load_preset_dialog, accelerator="Ctrl+O")
        file_menu.add_separator()
        file_menu.add_command(label="Export Presets...", command=self.export_presets)
        file_menu.add_command(label="Import Presets...", command=self.import_presets)
        file_menu.add_separator()
        file_menu.add_command(label="Print Preview...", command=self.print_preview, accelerator="Ctrl+P")
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.on_closing, accelerator="Ctrl+Q")
        
        # Settings menu
        settings_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Settings", menu=settings_menu)
        settings_menu.add_command(label="Printer Settings...", command=self.show_printer_settings)
        settings_menu.add_command(label="Preview Settings...", command=self.show_preview_settings)
        settings_menu.add_command(label="Application Settings...", command=self.show_app_settings)
        
        # Help menu
        help_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Help", menu=help_menu)
        help_menu.add_command(label="User Manual", command=self.show_help)
        help_menu.add_command(label="About", command=self.show_about)
        
        # Bind keyboard shortcuts
        self.root.bind('<Control-n>', lambda e: self.new_config())
        self.root.bind('<Control-s>', lambda e: self.save_preset_dialog())
        self.root.bind('<Control-o>', lambda e: self.load_preset_dialog())
        self.root.bind('<Control-p>', lambda e: self.print_preview())
        self.root.bind('<Control-q>', lambda e: self.on_closing())
    
    def create_main_interface(self):
        """Create the main application interface"""
        # Create main container with padding
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky='nsew')
        
        # Configure root grid weights
        self.root.grid_rowconfigure(0, weight=1)
        self.root.grid_columnconfigure(0, weight=1)
        
        # Create notebook for organized tabs
        self.notebook = ttk.Notebook(main_frame, style='Modern.TNotebook')
        self.notebook.grid(row=0, column=0, sticky='nsew', pady=(0, 10))
        
        # Configure main frame grid
        GridManager.configure_grid(main_frame, rows=[1], columns=[1])
        
        # Create tabs
        self.create_configuration_tab()
        self.create_preview_tab()
        self.create_presets_tab()
    
    def create_configuration_tab(self):
        """Create the configuration tab"""
        config_frame = ttk.Frame(self.notebook, padding="10")
        self.notebook.add(config_frame, text="Configuration")
        
        # Create scrollable frame
        canvas = tk.Canvas(config_frame)
        scrollbar = ttk.Scrollbar(config_frame, orient="vertical", command=canvas.yview)
        scrollable_frame = ttk.Frame(canvas)
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        canvas.grid(row=0, column=0, sticky='nsew')
        scrollbar.grid(row=0, column=1, sticky='ns')
        
        GridManager.configure_grid(config_frame, rows=[1], columns=[1])
        
        # Section 1: Printer Selection
        self.printer_frame, _ = GridManager.create_section(scrollable_frame, "Printer Selection")
        self.printer_frame.grid(row=0, column=0, sticky='ew', pady=(0, 10))
        
        self.printer_selector = PrinterSelector(self.printer_frame, self.on_printer_change)
        self.printer_selector.grid(row=1, column=0, sticky='ew', padx=(0, 0))
        
        GridManager.configure_grid(self.printer_frame, rows=[1, 0], columns=[1])
        
        # Section 2: Paper Settings
        paper_frame, paper_label = GridManager.create_section(scrollable_frame, "Paper Settings")
        paper_frame.grid(row=1, column=0, sticky='ew', pady=(0, 10))
        
        # Paper model dropdown
        paper_model_frame = ttk.Frame(paper_frame)
        paper_model_frame.grid(row=1, column=0, sticky='ew', pady=(0, 5))
        
        ttk.Label(paper_model_frame, text="Paper Size:").grid(row=0, column=0, sticky='w', padx=(0, 5))
        
        self.paper_var = tk.StringVar()
        self.paper_combo = ttk.Combobox(
            paper_model_frame,
            textvariable=self.paper_var,
            state="readonly",
            values=[p['name'] for p in self.paper_sizes],
            width=20
        )
        self.paper_combo.grid(row=0, column=1, sticky='w', padx=(0, 10))
        self.paper_combo.bind('<<ComboboxSelected>>', self.on_paper_change)
        
        # Custom size inputs
        size_frame = ttk.Frame(paper_frame)
        size_frame.grid(row=2, column=0, sticky='ew', pady=(0, 5))
        
        ttk.Label(size_frame, text="Custom Size (mm):").grid(row=0, column=0, sticky='w', padx=(0, 5))
        
        # Width input
        width_frame = ttk.Frame(size_frame)
        width_frame.grid(row=0, column=1, sticky='w', padx=(0, 10))
        
        ttk.Label(width_frame, text="Width:").grid(row=0, column=0, padx=(0, 2))
        self.width_var = tk.StringVar(value="210.0")
        self.width_entry = ttk.Entry(width_frame, textvariable=self.width_var, width=8)
        self.width_entry.grid(row=0, column=1, padx=(0, 5))
        
        # Height input
        height_frame = ttk.Frame(size_frame)
        height_frame.grid(row=0, column=2, sticky='w', padx=(0, 10))
        
        ttk.Label(height_frame, text="Height:").grid(row=0, column=0, padx=(0, 2))
        self.height_var = tk.StringVar(value="297.0")
        self.height_entry = ttk.Entry(height_frame, textvariable=self.height_var, width=8)
        self.height_entry.grid(row=0, column=1)
        
        GridManager.configure_grid(paper_model_frame, rows=[1], columns=[1, 0])
        GridManager.configure_grid(size_frame, rows=[1], columns=[1, 0, 0])
        
        # Section 3: Print Settings
        print_frame, _ = GridManager.create_section(scrollable_frame, "Print Settings")
        print_frame.grid(row=2, column=0, sticky='ew', pady=(0, 10))
        
        # DPI selection
        dpi_frame = ttk.Frame(print_frame)
        dpi_frame.grid(row=1, column=0, sticky='w', pady=(0, 5))
        
        ttk.Label(dpi_frame, text="DPI:").grid(row=0, column=0, sticky='w', padx=(0, 10))
        
        self.dpi_var = tk.StringVar(value="300")
        dpi_values = ["150", "300", "600", "1200"]
        
        for i, dpi in enumerate(dpi_values):
            ttk.Radiobutton(
                dpi_frame,
                text=dpi,
                variable=self.dpi_var,
                value=dpi,
                command=self.on_dpi_change
            ).grid(row=0, column=1+i, padx=(0, 10))
        
        # Color mode selection
        color_frame = ttk.Frame(print_frame)
        color_frame.grid(row=2, column=0, sticky='w')
        
        ttk.Label(color_frame, text="Color Mode:").grid(row=0, column=0, sticky='w', padx=(0, 10))
        
        self.color_var = tk.StringVar(value="color")
        ttk.Radiobutton(
            color_frame,
            text="Color",
            variable=self.color_var,
            value="color",
            command=self.on_color_change
        ).grid(row=0, column=1, padx=(0, 10))
        
        ttk.Radiobutton(
            color_frame,
            text="Grayscale",
            variable=self.color_var,
            value="grayscale",
            command=self.on_color_change
        ).grid(row=0, column=2, padx=(0, 10))
        
        ttk.Radiobutton(
            color_frame,
            text="Black & White",
            variable=self.color_var,
            value="bw",
            command=self.on_color_change
        ).grid(row=0, column=3)
        
        GridManager.configure_grid(scrollable_frame, rows=[1, 1, 1], columns=[1])
        
        # Bind size validation
        self.width_var.trace('w', self.validate_size_input)
        self.height_var.trace('w', self.validate_size_input)
        
        # Set default paper selection
        self.paper_combo.set("A4")
    
    def create_preview_tab(self):
        """Create the preview tab"""
        preview_frame = ttk.Frame(self.notebook, padding="10")
        self.notebook.add(preview_frame, text="Preview")
        
        # Create preview window
        self.preview_window = PreviewWindow(preview_frame, self.on_preview_change)
        self.preview_window.grid(row=0, column=0, sticky='nsew')
        
        GridManager.configure_grid(preview_frame, rows=[1], columns=[1])
    
    def create_presets_tab(self):
        """Create the presets management tab"""
        presets_frame = ttk.Frame(self.notebook, padding="10")
        self.notebook.add(presets_frame, text="Presets")
        
        # Section: Save Preset
        save_frame, _ = GridManager.create_section(presets_frame, "Save Current Configuration")
        save_frame.grid(row=0, column=0, sticky='ew', pady=(0, 15))
        
        save_input_frame = ttk.Frame(save_frame)
        save_input_frame.grid(row=1, column=0, sticky='ew', pady=(0, 10))
        
        ttk.Label(save_input_frame, text="Preset Name:").grid(row=0, column=0, sticky='w', padx=(0, 5))
        
        self.preset_name_var = tk.StringVar()
        self.preset_name_entry = ttk.Entry(save_input_frame, textvariable=self.preset_name_var, width=30)
        self.preset_name_entry.grid(row=0, column=1, sticky='w', padx=(0, 10))
        
        save_btn = ttk.Button(
            save_input_frame,
            text="💾 Save Preset",
            command=self.save_current_preset,
            style='Primary.TButton'
        )
        save_btn.grid(row=0, column=2)
        
        GridManager.configure_grid(save_input_frame, rows=[1], columns=[1, 0, 0])
        
        # Section: Load Preset
        load_frame, _ = GridManager.create_section(presets_frame, "Load Preset")
        load_frame.grid(row=1, column=0, sticky='ew', pady=(0, 15))
        
        load_select_frame = ttk.Frame(load_frame)
        load_select_frame.grid(row=1, column=0, sticky='ew', pady=(0, 10))
        
        ttk.Label(load_select_frame, text="Available Presets:").grid(row=0, column=0, sticky='w', padx=(0, 5))
        
        self.load_preset_var = tk.StringVar()
        self.load_preset_combo = ttk.Combobox(
            load_select_frame,
            textvariable=self.load_preset_var,
            state="readonly",
            width=25
        )
        self.load_preset_combo.grid(row=0, column=1, sticky='w', padx=(0, 10))
        
        load_btn = ttk.Button(
            load_select_frame,
            text="📂 Load",
            command=self.load_selected_preset,
            style='Secondary.TButton'
        )
        load_btn.grid(row=0, column=2, padx=(5, 0))
        
        # Load presets list
        self.refresh_presets_list()
        
        # Section: Manage Presets
        manage_frame, _ = GridManager.create_section(presets_frame, "Manage Presets")
        manage_frame.grid(row=2, column=0, sticky='ew')
        
        manage_buttons_frame = ttk.Frame(manage_frame)
        manage_buttons_frame.grid(row=1, column=0, sticky='w', pady=(0, 10))
        
        ttk.Button(
            manage_buttons_frame,
            text="🔄 Refresh",
            command=self.refresh_presets_list,
            style='Secondary.TButton'
        ).grid(row=0, column=0, padx=(0, 5))
        
        ttk.Button(
            manage_buttons_frame,
            text="🗑️ Delete",
            command=self.delete_selected_preset,
            style='Secondary.TButton'
        ).grid(row=0, column=1, padx=5)
        
        ttk.Button(
            manage_buttons_frame,
            text="📤 Export All",
            command=self.export_all_presets,
            style='Secondary.TButton'
        ).grid(row=0, column=2, padx=5)
        
        GridManager.configure_grid(presets_frame, rows=[1, 1, 1], columns=[1])
        GridManager.configure_grid(save_frame, rows=[1], columns=[1])
        GridManager.configure_grid(load_frame, rows=[1], columns=[1])
        GridManager.configure_grid(manage_frame, rows=[1], columns=[1])
    
    def create_status_bar(self):
        """Create the status bar"""
        self.status_frame = ttk.Frame(self.root, relief='sunken', borderwidth=1)
        self.status_frame.grid(row=1, column=0, sticky='ew')
        
        self.status_label = ttk.Label(self.status_frame, text="Ready", style='Status.TLabel')
        self.status_label.grid(row=0, column=0, sticky='w', padx=5)
        
        self.progress_bar = ttk.Progressbar(
            self.status_frame,
            mode='indeterminate',
            style='Modern.Horizontal.TProgressbar'
        )
        self.progress_bar.grid(row=0, column=1, sticky='e', padx=5)
        
        self.root.grid_columnconfigure(0, weight=1)
    
    def create_logging_console(self):
        """Create the logging console"""
        # Add logging tab to notebook
        log_frame = ttk.Frame(self.notebook, padding="5")
        self.notebook.add(log_frame, text="Logs")
        
        # Text widget with scrollbar
        text_frame = ttk.Frame(log_frame)
        text_frame.grid(row=0, column=0, sticky='nsew')
        
        self.log_text = tk.Text(
            text_frame,
            height=15,
            wrap='word',
            font=('Consolas', 9),
            bg='#1e1e1e',
            fg='#ffffff',
            insertbackground='white'
        )
        
        scrollbar = ttk.Scrollbar(text_frame, orient="vertical", command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=scrollbar.set)
        
        self.log_text.grid(row=0, column=0, sticky='nsew')
        scrollbar.grid(row=0, column=1, sticky='ns')
        
        GridManager.configure_grid(text_frame, rows=[1], columns=[1])
        GridManager.configure_grid(log_frame, rows=[1], columns=[1])
        
        # Configure text tags for different log levels
        self.log_text.tag_configure('INFO', foreground='white')
        self.log_text.tag_configure('WARNING', foreground='orange')
        self.log_text.tag_configure('ERROR', foreground='red')
        self.log_text.tag_configure('DEBUG', foreground='gray')
        
        # Clear logs button
        clear_frame = ttk.Frame(log_frame)
        clear_frame.grid(row=1, column=0, sticky='e', pady=(5, 0))
        
        ttk.Button(
            clear_frame,
            text="Clear Logs",
            command=self.clear_logs,
            style='Secondary.TButton'
        ).grid(row=0, column=0)
        
        # Redirect logging to text widget
        self.setup_log_redirector()
    
    def setup_log_redirector(self):
        """Setup custom logging handler to redirect to text widget"""
        class TextHandler(logging.Handler):
            def __init__(self, text_widget):
                super().__init__()
                self.text_widget = text_widget
                
            def emit(self, record):
                msg = self.format(record)
                self.text_widget.insert(tk.END, msg + '\n', record.levelname)
                self.text_widget.see(tk.END)
        
        # Add handler to root logger
        text_handler = TextHandler(self.log_text)
        text_handler.setLevel(logging.INFO)
        formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
        text_handler.setFormatter(formatter)
        
        logging.getLogger().addHandler(text_handler)
    
    # Event handlers
    def on_printer_change(self, printer_name: str):
        """Handle printer selection change"""
        self.current_config['printer'] = printer_name
        self.update_status(f"Selected printer: {printer_name}")
        self.update_preview()
    
    def on_paper_change(self, event=None):
        """Handle paper size selection change"""
        paper_name = self.paper_var.get()
        
        # Find paper size
        selected_paper = None
        for paper in self.paper_sizes:
            if paper['name'] == paper_name:
                selected_paper = paper
                break
        
        if selected_paper:
            if selected_paper['name'] == 'Custom':
                # Enable custom size inputs
                self.width_entry.configure(state='normal')
                self.height_entry.configure(state='normal')
            else:
                # Update custom size inputs with paper dimensions
                self.width_var.set(str(selected_paper['width']))
                self.height_var.set(str(selected_paper['height']))
                # Disable custom inputs for non-custom papers
                self.width_entry.configure(state='disabled')
                self.height_entry.configure(state='disabled')
            
            self.current_config['paper_size'] = selected_paper
            self.update_preview()
    
    def on_dpi_change(self):
        """Handle DPI selection change"""
        self.current_config['dpi'] = int(self.dpi_var.get())
        self.update_preview()
    
    def on_color_change(self):
        """Handle color mode change"""
        self.current_config['color_mode'] = self.color_var.get()
        self.update_preview()
    
    def on_preview_change(self, event_type: str, data: Any):
        """Handle preview window events"""
        if event_type == 'config_updated':
            self.logger.debug("Preview configuration updated")
        elif event_type == 'image_loaded':
            self.logger.info("Preview image loaded")
    
    def validate_size_input(self, *args):
        """Validate size input fields"""
        try:
            width = float(self.width_var.get())
            height = float(self.height_var.get())
            
            if width > 0 and height > 0:
                self.current_config['custom_width'] = width
                self.current_config['custom_height'] = height
                self.update_preview()
                
                # Remove any error styling
                self.width_entry.configure(style='Modern.TEntry')
                self.height_entry.configure(style='Modern.TEntry')
            else:
                raise ValueError("Size must be positive")
                
        except ValueError:
            # Add error styling
            self.width_entry.configure(style='Error.TEntry')
            self.height_entry.configure(style='Error.TEntry')
    
    def update_status(self, message: str):
        """Update status bar message"""
        self.status_label.config(text=message)
        self.logger.info(f"Status: {message}")
    
    def update_preview(self):
        """Update preview with current configuration"""
        try:
            # Update preview window
            if hasattr(self, 'preview_window'):
                config = {
                    'printer': self.current_config.get('printer', ''),
                    'paper_size': self.current_config.get('paper_size', {}),
                    'dpi': self.current_config.get('dpi', 300),
                    'color_mode': self.current_config.get('color_mode', 'color'),
                    'custom_width': self.current_config.get('custom_width', 210),
                    'custom_height': self.current_config.get('custom_height', 297)
                }
                self.preview_window.update_preview_on_config_change(config)
                
        except Exception as e:
            self.logger.error(f"Error updating preview: {e}")
    
    # Preset management methods
    def refresh_presets_list(self):
        """Refresh the list of available presets"""
        try:
            presets = self.config_manager.list_all_presets()
            self.load_preset_combo['values'] = presets
            self.logger.debug(f"Refreshed presets list: {len(presets)} presets")
        except Exception as e:
            self.logger.error(f"Error refreshing presets list: {e}")
    
    def save_current_preset(self):
        """Save current configuration as a preset"""
        preset_name = self.preset_name_var.get().strip()
        
        if not preset_name:
            messagebox.showwarning("Invalid Name", "Please enter a preset name")
            return
        
        # Check if preset already exists
        if self.config_manager.preset_exists(preset_name):
            if not messagebox.askyesno("Overwrite", f"Preset '{preset_name}' already exists. Overwrite?"):
                return
        
        # Save the preset
        success = self.config_manager.save_preset(preset_name, self.current_config)
        
        if success:
            self.update_status(f"Preset '{preset_name}' saved successfully")
            self.refresh_presets_list()
            self.preset_name_var.set("")  # Clear input
        else:
            messagebox.showerror("Error", "Failed to save preset")
    
    def load_selected_preset(self):
        """Load the selected preset"""
        preset_name = self.load_preset_var.get()
        
        if not preset_name:
            messagebox.showwarning("No Selection", "Please select a preset to load")
            return
        
        # Load the preset
        config = self.config_manager.load_preset(preset_name)
        
        if config:
            self.apply_configuration(config)
            self.update_status(f"Preset '{preset_name}' loaded successfully")
            self.logger.info(f"Loaded preset: {preset_name}")
        else:
            messagebox.showerror("Error", "Failed to load preset")
    
    def delete_selected_preset(self):
        """Delete the selected preset"""
        preset_name = self.load_preset_var.get()
        
        if not preset_name:
            messagebox.showwarning("No Selection", "Please select a preset to delete")
            return
        
        if messagebox.askyesno("Confirm Delete", f"Are you sure you want to delete preset '{preset_name}'?"):
            success = self.config_manager.delete_preset(preset_name)
            
            if success:
                self.update_status(f"Preset '{preset_name}' deleted successfully")
                self.refresh_presets_list()
            else:
                messagebox.showerror("Error", "Failed to delete preset")
    
    def apply_configuration(self, config: Dict[str, Any]):
        """Apply a configuration to the UI"""
        try:
            # Apply printer
            if 'printer' in config:
                self.printer_selector.set_selected_printer(config['printer'])
            
            # Apply paper size
            if 'paper_size' in config:
                paper = config['paper_size']
                paper_name = paper.get('name', 'Custom')
                self.paper_combo.set(paper_name)
                
                if paper_name == 'Custom':
                    self.width_var.set(str(config.get('custom_width', 210)))
                    self.height_var.set(str(config.get('custom_height', 297)))
                    self.width_entry.configure(state='normal')
                    self.height_entry.configure(state='normal')
            
            # Apply DPI
            if 'dpi' in config:
                self.dpi_var.set(str(config['dpi']))
            
            # Apply color mode
            if 'color_mode' in config:
                self.color_var.set(config['color_mode'])
            
            # Update current config
            self.current_config.update(config)
            
            # Update preview
            self.update_preview()
            
        except Exception as e:
            self.logger.error(f"Error applying configuration: {e}")
            messagebox.showerror("Error", f"Failed to apply configuration: {e}")
    
    # Menu action methods
    def new_config(self):
        """Reset configuration to defaults"""
        if messagebox.askyesno("New Configuration", "Reset all settings to defaults?"):
            # Reset configuration
            self.current_config = {
                'printer': '',
                'paper_size': {},
                'custom_width': 210.0,
                'custom_height': 297.0,
                'dpi': 300,
                'color_mode': 'color'
            }
            
            # Reset UI
            self.paper_combo.set("A4")
            self.dpi_var.set("300")
            self.color_var.set("color")
            self.width_var.set("210.0")
            self.height_var.set("297.0")
            self.width_entry.configure(state='disabled')
            self.height_entry.configure(state='disabled')
            
            self.update_status("Configuration reset to defaults")
            self.update_preview()
    
    def save_preset_dialog(self):
        """Show save preset dialog"""
        self.notebook.select(2)  # Switch to presets tab
        self.preset_name_entry.focus_set()
    
    def load_preset_dialog(self):
        """Show load preset dialog"""
        self.notebook.select(2)  # Switch to presets tab
        self.refresh_presets_list()
    
    def export_presets(self):
        """Export all presets to file"""
        file_path = filedialog.asksaveasfilename(
            title="Export Presets",
            defaultextension=".json",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        
        if file_path:
            success = self.config_manager.export_presets(file_path)
            if success:
                messagebox.showinfo("Export Complete", f"Presets exported to {file_path}")
            else:
                messagebox.showerror("Export Failed", "Failed to export presets")
    
    def import_presets(self):
        """Import presets from file"""
        file_path = filedialog.askopenfilename(
            title="Import Presets",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        
        if file_path:
            overwrite = messagebox.askyesno("Import Options", "Overwrite existing presets with same names?")
            success = self.config_manager.import_presets(file_path, overwrite)
            
            if success:
                self.refresh_presets_list()
                messagebox.showinfo("Import Complete", "Presets imported successfully")
            else:
                messagebox.showerror("Import Failed", "Failed to import presets")
    
    def export_all_presets(self):
        """Export all presets"""
        self.export_presets()
    
    def print_preview(self):
        """Print the current preview"""
        if hasattr(self, 'preview_window') and self.preview_window.get_current_image():
            # This would implement actual printing logic
            self.update_status("Print command sent to printer")
            self.logger.info("Print command executed")
        else:
            messagebox.showwarning("No Preview", "No preview available to print")
    
    def show_printer_settings(self):
        """Show printer settings dialog"""
        messagebox.showinfo("Settings", "Printer settings dialog would open here")
    
    def show_preview_settings(self):
        """Show preview settings dialog"""
        messagebox.showinfo("Settings", "Preview settings dialog would open here")
    
    def show_app_settings(self):
        """Show application settings dialog"""
        messagebox.showinfo("Settings", "Application settings dialog would open here")
    
    def show_help(self):
        """Show help documentation"""
        help_text = """
Virtual Printer Manager - User Manual

This application helps you manage printer configurations and preview prints.

Main Features:
• Printer selection and management
• Paper size configuration (A4, Letter, Custom)
• DPI and color mode settings
• Print preview with zoom controls
• Save/load configuration presets
• Detailed logging and status reporting

Getting Started:
1. Select a printer from the dropdown
2. Choose a paper size or enter custom dimensions
3. Set DPI and color preferences
4. Preview your configuration
5. Save as preset for future use

For more information, visit our documentation.
        """
        messagebox.showinfo("Help", help_text)
    
    def show_about(self):
        """Show about dialog"""
        about_text = """
Virtual Printer Manager
Version 1.0

A comprehensive GUI application for managing
virtual printer configurations with preview,
presets, and detailed control.

© 2024 Printer Management Suite
        """
        messagebox.showinfo("About", about_text)
    
    def clear_logs(self):
        """Clear the logs display"""
        self.log_text.delete(1.0, tk.END)
    
    def load_application_settings(self):
        """Load saved application settings"""
        try:
            # Load last used printer
            last_printer = self.config_manager.load_preset("__last_session__")
            if last_printer and 'printer' in last_printer:
                # Don't auto-load, just keep for reference
                pass
        except Exception as e:
            self.logger.debug(f"No saved settings found: {e}")
    
    def save_application_settings(self):
        """Save current application settings"""
        try:
            # Save current session as special preset
            self.config_manager.save_preset("__last_session__", self.current_config)
        except Exception as e:
            self.logger.error(f"Failed to save application settings: {e}")
    
    def on_closing(self):
        """Handle application closing"""
        self.logger.info("Application closing...")
        self.save_application_settings()
        self.root.destroy()
    
    def run(self):
        """Start the application"""
        try:
            self.logger.info("Starting GUI application")
            self.root.mainloop()
        except Exception as e:
            self.logger.error(f"Error running application: {e}")
            messagebox.showerror("Application Error", f"Failed to start application: {e}")

def main():
    """Main entry point"""
    try:
        app = PrinterApp()
        app.run()
    except Exception as e:
        logging.error(f"Failed to start application: {e}")
        messagebox.showerror("Startup Error", f"Failed to start application: {e}")

if __name__ == "__main__":
    main()
