#Requires -RunAsAdministrator
<#
.SYNOPSIS
    Installs a virtual printer named "Virtual Custom Printer" on Windows systems.

.DESCRIPTION
    This script creates a virtual printer using WMI (Windows Management Instrumentation).
    It requires administrator privileges and is compatible with Windows 10 & 11.

.PARAMETER PrinterName
    The name of the virtual printer to create. Defaults to "Virtual Custom Printer".

.PARAMETER PortName
    The name of the port to use. Defaults to "VirtualPort:".

.EXAMPLE
    .\install_printer.ps1
    .\install_printer.ps1 -PrinterName "My Custom Printer" -PortName "VirtualPort:"

.NOTES
    Author: Virtual Printer Installer
    Version: 1.0
    Requires: Windows 10 or later
    Requirements: Administrator privileges
#>

param(
    [Parameter(Mandatory=$false)]
    [string]$PrinterName = "Virtual Custom Printer",
    
    [Parameter(Mandatory=$false)]
    [string]$PortName = "VirtualPort:"
)

# Enable error reporting
$ErrorActionPreference = "Stop"

# Check if running as administrator
$currentPrincipal = [Security.Principal.WindowsPrincipal]::new([Security.Principal.WindowsIdentity]::GetCurrent())
if (-not $currentPrincipal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    Write-Error "This script requires administrator privileges. Please run as Administrator."
    exit 1
}

try {
    Write-Host "Starting virtual printer installation..." -ForegroundColor Green
    
    # Check if printer already exists
    $existingPrinter = Get-WmiObject -Class Win32_Printer -Filter "Name='$PrinterName'" -ErrorAction SilentlyContinue
    
    if ($existingPrinter) {
        Write-Warning "Printer '$PrinterName' already exists. Removing existing printer..."
        $existingPrinter.Delete()
        Start-Sleep -Milliseconds 500
    }
    
    # Check if port already exists
    $existingPort = Get-WmiObject -Class Win32_TCPIPPrinterPort -Filter "Name='$PortName'" -ErrorAction SilentlyContinue
    
    if (-not $existingPort) {
        Write-Host "Creating virtual port '$PortName'..." -ForegroundColor Cyan
        
        # For a virtual/text-only printer, we'll use a local port that doesn't require network config
        # Use FILE: port for capturing output to a file
        $portName = "FILE:"
    } else {
        $portName = $PortName
    }
    
    # Load the necessary WMI classes
    $printerClass = [WmiClass]"Win32_Printer"
    
    # Create a new printer instance
    $newPrinter = $printerClass.CreateInstance()
    $newPrinter.Name = $PrinterName
    $newPrinter.PortName = $portName
    
    # Use Generic/Text Only driver - this is the most universal driver
    # Get available print drivers
    $drivers = Get-WmiObject -Class Win32_PrinterDriver
    
    # Look for a generic text-only driver
    $selectedDriver = $null
    
    # Try to find built-in drivers in order of preference
    $driverNames = @(
        "Generic / Text Only",
        "Microsoft Print to PDF",
        "Generic Print Driver"
    )
    
    foreach ($driverName in $driverNames) {
        $selectedDriver = $drivers | Where-Object { $_.Name -like "*$driverName*" } | Select-Object -First 1
        if ($selectedDriver) {
            Write-Host "Selected driver: $($selectedDriver.Name)" -ForegroundColor Cyan
            break
        }
    }
    
    if (-not $selectedDriver) {
        # Fallback to first available driver
        $selectedDriver = $drivers | Select-Object -First 1
        Write-Host "Using fallback driver: $($selectedDriver.Name)" -ForegroundColor Yellow
    }
    
    if ($selectedDriver) {
        $newPrinter.DriverName = $selectedDriver.Name
    }
    
    # Set default settings for the printer
    $newPrinter.Shared = $false
    $newPrinter.Published = $false
    
    # Create the printer
    Write-Host "Creating printer '$PrinterName'..." -ForegroundColor Cyan
    $result = $newPrinter.Put()
    
    if ($result.ReturnValue -eq 0 -or $null -eq $result) {
        Write-Host "Virtual printer '$PrinterName' created successfully!" -ForegroundColor Green
        
        # Verify printer was created
        $verifyPrinter = Get-WmiObject -Class Win32_Printer -Filter "Name='$PrinterName'" -ErrorAction SilentlyContinue
        
        if ($verifyPrinter) {
            Write-Host "Printer verification successful." -ForegroundColor Green
            Write-Host "Printer Name: $($verifyPrinter.Name)" -ForegroundColor Green
            Write-Host "Port: $($verifyPrinter.PortName)" -ForegroundColor Green
            Write-Host "Driver: $($verifyPrinter.DriverName)" -ForegroundColor Green
            Write-Host "Status: $($verifyPrinter.Status)" -ForegroundColor Green
            
            exit 0
        } else {
            throw "Printer creation succeeded but verification failed."
        }
    } else {
        throw "Failed to create printer. Return value: $($result.ReturnValue)"
    }
}
catch {
    Write-Error "Error during printer installation: $($_.Exception.Message)"
    Write-Error "Stack trace: $($_.ScriptStackTrace)"
    exit 1
}
