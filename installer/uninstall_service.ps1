# Uninstall Virtual Printer Background Service
# This script stops and removes the virtual printer background service

param(
    [string]$ServiceName = "VirtualPrinterService"
)

Write-Host "Uninstalling Virtual Printer Service..." -ForegroundColor Green

# Check if running as administrator
if (-NOT ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole] "Administrator")) {
    Write-Host "ERROR: This script requires administrator privileges" -ForegroundColor Red
    exit 1
}

# Stop service if running
Write-Host "Stopping service..."
Stop-Service -Name $ServiceName -Force -ErrorAction SilentlyContinue

# Remove scheduled task
Write-Host "Removing scheduled task..."
Unregister-ScheduledTask -TaskName $ServiceName -Confirm:$false -ErrorAction SilentlyContinue

# Try to remove service using sc.exe
& sc.exe delete $ServiceName 2>$null

Write-Host "Virtual Printer Service uninstalled successfully!" -ForegroundColor Green
