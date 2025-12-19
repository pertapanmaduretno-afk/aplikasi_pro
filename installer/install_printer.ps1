# Install Virtual Printer Driver
# This script installs the virtual printer driver on Windows

param(
    [string]$PrinterName = "Virtual Printer",
    [string]$PortName = "VPRINTER:"
)

Write-Host "Installing Virtual Printer..." -ForegroundColor Green

# Check if running as administrator
if (-NOT ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole] "Administrator")) {
    Write-Host "ERROR: This script requires administrator privileges" -ForegroundColor Red
    exit 1
}

# Create printer port
Write-Host "Creating printer port: $PortName"
Add-PrinterPort -Name $PortName -ErrorAction SilentlyContinue

# Install printer driver (using Microsoft PDF driver as base)
Write-Host "Installing printer driver..."
Add-PrinterDriver -Name "Microsoft Print To PDF" -ErrorAction SilentlyContinue

# Add printer
Write-Host "Adding printer: $PrinterName"
Add-Printer -Name $PrinterName -DriverName "Microsoft Print To PDF" -PortName $PortName

Write-Host "Virtual Printer installed successfully!" -ForegroundColor Green
