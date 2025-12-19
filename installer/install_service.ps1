# Install Virtual Printer Background Service
# This script installs and starts the virtual printer background service

param(
    [string]$ServiceName = "VirtualPrinterService",
    [string]$DisplayName = "Virtual Printer Service",
    [string]$PythonPath = "python.exe",
    [string]$ScriptPath = (Join-Path $PSScriptRoot "..\main.py")
)

Write-Host "Installing Virtual Printer Service..." -ForegroundColor Green

# Check if running as administrator
if (-NOT ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole] "Administrator")) {
    Write-Host "ERROR: This script requires administrator privileges" -ForegroundColor Red
    exit 1
}

# Check if service already exists
$existingService = Get-Service -Name $ServiceName -ErrorAction SilentlyContinue
if ($existingService) {
    Write-Host "Service already exists. Stopping and removing..." -ForegroundColor Yellow
    Stop-Service -Name $ServiceName -Force -ErrorAction SilentlyContinue
    & sc.exe delete $ServiceName
    Start-Sleep -Seconds 2
}

# Install service using NSSM or create scheduled task as alternative
Write-Host "Creating service using scheduled task..."

$action = New-ScheduledTaskAction -Execute $PythonPath -Argument "`"$ScriptPath`" --service"
$trigger = New-ScheduledTaskTrigger -AtStartup
$principal = New-ScheduledTaskPrincipal -UserId "SYSTEM" -LogonType ServiceAccount -RunLevel Highest
$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable

Register-ScheduledTask -TaskName $ServiceName -Action $action -Trigger $trigger -Principal $principal -Settings $settings -Description $DisplayName

Write-Host "Virtual Printer Service installed successfully!" -ForegroundColor Green
Write-Host "Note: Service will start automatically on system boot" -ForegroundColor Yellow
