# Uninstall Virtual Printer Driver
# This script removes the virtual printer driver from Windows

param(
    [string]$PrinterName = "Virtual Printer",
    [string]$PortName = "VPRINTER:"
)

Write-Host "Uninstalling Virtual Printer..." -ForegroundColor Green

# Check if running as administrator
if (-NOT ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole] "Administrator")) {
    Write-Host "ERROR: This script requires administrator privileges" -ForegroundColor Red
    exit 1
}

# Remove printer
Write-Host "Removing printer: $PrinterName"
Remove-Printer -Name $PrinterName -ErrorAction SilentlyContinue

# Remove printer port
Write-Host "Removing printer port: $PortName"
Remove-PrinterPort -Name $PortName -ErrorAction SilentlyContinue

Write-Host "Virtual Printer uninstalled successfully!" -ForegroundColor Green
