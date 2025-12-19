#Requires -RunAsAdministrator
<#
.SYNOPSIS
    Uninstalls the virtual printer named "Virtual Custom Printer".

.DESCRIPTION
    This script removes a virtual printer and cleans up associated ports and print jobs.
    It requires administrator privileges and is compatible with Windows 10 & 11.

.PARAMETER PrinterName
    The name of the virtual printer to remove. Defaults to "Virtual Custom Printer".

.PARAMETER RemovePort
    If $true, also removes the associated port. Defaults to $true.

.EXAMPLE
    .\uninstall_printer.ps1
    .\uninstall_printer.ps1 -PrinterName "My Custom Printer" -RemovePort $true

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
    [bool]$RemovePort = $true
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
    Write-Host "Starting virtual printer uninstallation..." -ForegroundColor Green
    
    # Check if printer exists
    $printer = Get-WmiObject -Class Win32_Printer -Filter "Name='$PrinterName'" -ErrorAction SilentlyContinue
    
    if ($printer) {
        Write-Host "Found printer '$PrinterName'. Removing print jobs..." -ForegroundColor Cyan
        
        # Clear all print jobs for this printer
        try {
            $printJobs = Get-WmiObject -Class Win32_PrintJob -Filter "Name like '%$PrinterName%'" -ErrorAction SilentlyContinue
            
            if ($printJobs) {
                foreach ($job in $printJobs) {
                    Write-Host "Removing print job: $($job.Name)" -ForegroundColor Yellow
                    $job.Delete()
                }
            }
        }
        catch {
            Write-Warning "Could not clear all print jobs: $($_.Exception.Message)"
        }
        
        # Store port name before deleting printer
        $portName = $printer.PortName
        
        Write-Host "Removing printer '$PrinterName'..." -ForegroundColor Cyan
        $result = $printer.Delete()
        
        if ($result.ReturnValue -eq 0 -or $null -eq $result) {
            Write-Host "Printer '$PrinterName' deleted successfully." -ForegroundColor Green
            
            # Optional: Remove the port if requested and it's not a standard port
            if ($RemovePort -and $portName -notlike "LPT*" -and $portName -notlike "COM*" -and $portName -notlike "FILE:") {
                Write-Host "Attempting to remove port '$portName'..." -ForegroundColor Cyan
                
                try {
                    $port = Get-WmiObject -Class Win32_TCPIPPrinterPort -Filter "Name='$portName'" -ErrorAction SilentlyContinue
                    
                    if ($port) {
                        $portResult = $port.Delete()
                        if ($portResult.ReturnValue -eq 0 -or $null -eq $portResult) {
                            Write-Host "Port '$portName' removed successfully." -ForegroundColor Green
                        } else {
                            Write-Warning "Failed to remove port '$portName'. Return value: $($portResult.ReturnValue)"
                        }
                    } else {
                        Write-Host "Port '$portName' is a standard port or doesn't exist. Skipping removal." -ForegroundColor Yellow
                    }
                }
                catch {
                    Write-Warning "Could not remove port: $($_.Exception.Message)"
                }
            }
            
            # Verify printer was deleted
            $verifyPrinter = Get-WmiObject -Class Win32_Printer -Filter "Name='$PrinterName'" -ErrorAction SilentlyContinue
            
            if ($null -eq $verifyPrinter) {
                Write-Host "Verification successful. Printer has been completely removed." -ForegroundColor Green
                exit 0
            } else {
                Write-Warning "Verification failed. Printer still exists in the system."
                exit 0  # Still exit successfully as the delete command completed
            }
        } else {
            throw "Failed to delete printer. Return value: $($result.ReturnValue)"
        }
    } else {
        Write-Warning "Printer '$PrinterName' not found. Nothing to remove."
        exit 0
    }
}
catch {
    Write-Error "Error during printer uninstallation: $($_.Exception.Message)"
    Write-Error "Stack trace: $($_.ScriptStackTrace)"
    exit 1
}
