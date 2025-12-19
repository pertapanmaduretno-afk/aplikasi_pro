# Virtual Printer

A comprehensive virtual printer system for Windows that captures print jobs and allows them to be previewed, modified, and redirected to physical printers.

## Overview

Virtual Printer is a Windows application that creates a virtual printer device on your system. When applications print to this virtual printer, the print jobs are captured and can be:

- Previewed before sending to physical printers
- Modified or transformed (color adjustments, media type changes, etc.)
- Redirected to different physical printers
- Saved as PDF or image files
- Processed with custom handlers

## Features

- **Virtual Printer Driver**: Installs as a standard Windows printer
- **Background Service**: Monitors print spooler for new jobs
- **Print Job Capture**: Captures jobs in various formats (PDF, PostScript, PCL, XPS)
- **Print Preview**: GUI for previewing print jobs before output
- **Printer Detection**: Auto-detects connected physical printers
- **Multi-Format Support**: Handles multiple print data formats
- **Manufacturer-Specific Formatting**: Support for Epson, Canon, and other printers
- **Color Management**: ICC profile support and color space conversions
- **Media Configuration**: Flexible media type and paper size management

## Architecture

The project is organized into several key packages:

- **core/**: Core functionality including virtual printer API, transformation engines, and configuration
- **service/**: Background service for monitoring and capturing print jobs
- **sender/**: Modules for sending jobs to physical printers with manufacturer-specific formatting
- **ui/**: User interface components for configuration and preview
- **installer/**: PowerShell scripts for installing/uninstalling the printer and service
- **config/**: Configuration files for media types and system settings
- **utils/**: Utility functions and logging

## Requirements

- Windows 10 or later
- Python 3.8 or higher
- Administrator privileges (for installation)

### Python Dependencies

- pywin32 (Windows API access)
- Pillow (Image processing)
- pdf2image (PDF rendering)
- PyPDF2 (PDF manipulation)
- watchdog (File system monitoring)

## Installation

### 1. Install Python Dependencies

```bash
pip install -r requirements.txt
```

### 2. Install the Virtual Printer

Run the installation script with administrator privileges:

```powershell
.\installer\install_printer.ps1
```

### 3. Install the Background Service (Optional)

To run the virtual printer as a background service:

```powershell
.\installer\install_service.ps1
```

## Usage

### Running the Application

#### UI Mode (Default)

```bash
python main.py
```

or

```bash
python main.py --ui
```

#### Service Mode

```bash
python main.py --service
```

### Configuration

Edit `config/media.json` to configure supported media types and paper sizes.

### Uninstallation

To remove the virtual printer:

```powershell
.\installer\uninstall_printer.ps1
```

To remove the background service:

```powershell
.\installer\uninstall_service.ps1
```

## Development

### Project Structure

```
virtual-printer/
├── installer/          # Installation scripts
├── service/           # Background service components
├── sender/            # Printer output handlers
├── ui/                # User interface
├── core/              # Core functionality
├── config/            # Configuration files
├── utils/             # Utilities
├── tests/             # Unit tests
├── main.py            # Application entry point
├── setup.py           # Package setup
├── requirements.txt   # Python dependencies
└── README.md          # This file
```

### Running Tests

```bash
python -m unittest discover tests
```

### Building Distribution Package

```bash
python setup.py sdist bdist_wheel
```

## How It Works

1. **Print Job Submission**: User prints from any application to "Virtual Printer"
2. **Spooler Capture**: Background service monitors Windows spooler for new jobs
3. **Job Processing**: Print data is captured and parsed
4. **Preview/Transform**: User can preview and modify job settings
5. **Output**: Job is sent to selected physical printer with appropriate formatting

## License

MIT License - see LICENSE file for details

## Support

For issues, questions, or contributions, please visit the project repository.

## Roadmap

- [ ] Support for additional printer manufacturers
- [ ] Advanced color correction features
- [ ] Network printer support
- [ ] Batch job processing
- [ ] Custom watermarking
- [ ] Cloud printing integration

## Contributing

Contributions are welcome! Please feel free to submit pull requests or open issues for bugs and feature requests.
