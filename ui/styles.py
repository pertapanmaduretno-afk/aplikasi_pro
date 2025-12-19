import tkinter as tk
from tkinter import ttk

class ThemeManager:
    """Professional Windows-style theme for the printer management application"""
    
    # Color scheme - Windows 11 inspired
    COLORS = {
        'primary': '#0078d4',           # Windows blue
        'primary_hover': '#106ebe',
        'primary_active': '#005a9e',
        'secondary': '#f3f2f1',         # Light gray
        'secondary_hover': '#edebe9',
        'background': '#ffffff',        # White
        'surface': '#faf9f8',          # Very light gray
        'border': '#d1d1d1',           # Medium gray
        'text_primary': '#323130',      # Dark gray
        'text_secondary': '#605e5c',    # Medium gray
        'success': '#107c10',           # Green
        'warning': '#ff8c00',          # Orange
        'error': '#d13438',            # Red
        'info': '#0078d4'              # Blue
    }
    
    # Typography
    FONTS = {
        'default': ('Segoe UI', 9),
        'small': ('Segoe UI', 8),
        'medium': ('Segoe UI', 10),
        'large': ('Segoe UI', 12),
        'title': ('Segoe UI', 14, 'bold'),
        'menu': ('Segoe UI', 9),
        'button': ('Segoe UI', 9),
        'status': ('Segoe UI', 8)
    }
    
    # Spacing
    PADDING = {
        'small': 5,
        'medium': 10,
        'large': 15,
        'extra_large': 20
    }
    
    def __init__(self):
        self.setup_styles()
    
    def setup_styles(self):
        """Configure ttk styles for professional appearance"""
        style = ttk.Style()
        
        # Configure root style
        style.theme_use('clam')
        
        # Configure main window background
        style.configure('.', 
                       background=self.COLORS['background'],
                       foreground=self.COLORS['text_primary'],
                       font=self.FONTS['default'])
        
        # Button styles
        style.configure('Primary.TButton',
                       background=self.COLORS['primary'],
                       foreground='white',
                       borderwidth=0,
                       focuscolor='none',
                       font=self.FONTS['button'])
        
        style.map('Primary.TButton',
                 background=[('active', self.COLORS['primary_active']),
                           ('pressed', self.COLORS['primary_hover'])])
        
        style.configure('Secondary.TButton',
                       background=self.COLORS['secondary'],
                       foreground=self.COLORS['text_primary'],
                       borderwidth=1,
                       focuscolor='none',
                       font=self.FONTS['button'])
        
        style.map('Secondary.TButton',
                 background=[('active', self.COLORS['secondary_hover'])])
        
        # Label styles
        style.configure('Title.TLabel',
                       background=self.COLORS['background'],
                       foreground=self.COLORS['text_primary'],
                       font=self.FONTS['title'])
        
        style.configure('Heading.TLabel',
                       background=self.COLORS['background'],
                       foreground=self.COLORS['text_primary'],
                       font=self.FONTS['medium'])
        
        # Frame styles
        style.configure('Card.TFrame',
                       background=self.COLORS['surface'],
                       relief='flat',
                       borderwidth=1)
        
        style.configure('Group.TFrame',
                       background=self.COLORS['background'],
                       relief='solid',
                       borderwidth=1)
        
        # Entry styles
        style.configure('Modern.TEntry',
                       background='white',
                       foreground=self.COLORS['text_primary'],
                       bordercolor=self.COLORS['border'],
                       lightcolor=self.COLORS['border'],
                       darkcolor=self.COLORS['border'],
                       focuscolor='none',
                       font=self.FONTS['default'])
        
        style.map('Modern.TEntry',
                 bordercolor=[('focus', self.COLORS['primary'])])
        
        # Combobox styles
        style.configure('Modern.TCombobox',
                       background='white',
                       foreground=self.COLORS['text_primary'],
                       bordercolor=self.COLORS['border'],
                       focuscolor='none',
                       font=self.FONTS['default'])
        
        # Notebook styles
        style.configure('Modern.TNotebook',
                       background=self.COLORS['background'],
                       borderwidth=0)
        
        style.configure('Modern.TNotebook.Tab',
                       background=self.COLORS['secondary'],
                       foreground=self.COLORS['text_secondary'],
                       padding=[12, 8],
                       font=self.FONTS['default'])
        
        style.map('Modern.TNotebook.Tab',
                 background=[('selected', self.COLORS['background'])],
                 foreground=[('selected', self.COLORS['text_primary'])])
        
        # Progressbar styles
        style.configure('Modern.Horizontal.TProgressbar',
                       background=self.COLORS['primary'],
                       troughcolor=self.COLORS['secondary'],
                       borderwidth=0,
                       lightcolor=self.COLORS['primary'],
                       darkcolor=self.COLORS['primary'])
        
        # Scrollbar styles
        style.configure('Modern.TScrollbar',
                       background=self.COLORS['secondary'],
                       troughcolor=self.COLORS['surface'],
                       borderwidth=1,
                       arrowcolor=self.COLORS['text_secondary'])
        
        style.map('Modern.TScrollbar',
                 background=[('active', self.COLORS['secondary_hover'])])
        
        # Status bar style
        style.configure('Status.TLabel',
                       background=self.COLORS['surface'],
                       foreground=self.COLORS['text_secondary'],
                       font=self.FONTS['status'],
                       relief='sunken',
                       borderwidth=1)

class GridManager:
    """Helper class for responsive grid layouts"""
    
    @staticmethod
    def configure_grid(widget, rows=None, columns=None, weight_row=None, weight_col=None):
        """Configure grid weights for responsive design"""
        if rows:
            for i, weight in enumerate(rows):
                widget.grid_rowconfigure(i, weight=weight)
        
        if columns:
            for i, weight in enumerate(columns):
                widget.grid_columnconfigure(i, weight=weight)
    
    @staticmethod
    def create_section(parent, title, rows=1, columns=1):
        """Create a themed section frame"""
        frame = ttk.Frame(parent)
        frame.configure(style='Group.TFrame')
        
        if title:
            title_label = ttk.Label(frame, text=title, style='Heading.TLabel')
            title_label.grid(row=0, column=0, columnspan=columns, sticky='w', 
                           pady=(0, 5))
            GridManager.configure_grid(frame, rows=[1] + [0] * rows, columns=[1] * columns)
            return frame, title_label
        
        GridManager.configure_grid(frame, rows=[1] * rows, columns=[1] * columns)
        return frame, None

# Global theme instance
theme = ThemeManager()
