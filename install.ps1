# Register claude-session-handler for claude-session:// links (current user only).
# Run with: powershell -ExecutionPolicy Bypass -File install.ps1
$ErrorActionPreference = "Stop"

$handler = Join-Path $PSScriptRoot "claude-session-handler"

$python = $null
foreach ($candidate in @(@("py", "-3"), @("python"), @("python3"))) {
    $name, $options = $candidate
    if (-not (Get-Command $name -ErrorAction SilentlyContinue)) { continue }
    # The Microsoft Store placeholder is also called python, but prints no path
    try { $found = & $name @options -c "import sys; print(sys.executable)" 2>$null } catch { continue }
    if ($LASTEXITCODE -eq 0 -and $found) { $python = "$found".Trim(); break }
}
if (-not $python) { throw "Python 3 is needed. Install it from https://www.python.org/downloads/" }

# pythonw.exe is Python without a console window
$pythonw = Join-Path (Split-Path $python) "pythonw.exe"
if (-not (Test-Path $pythonw)) { throw "Could not find $pythonw" }
if ("$pythonw$handler".Contains("%")) { throw "Can't use a path that contains %" }

$key = "HKCU:\Software\Classes\claude-session"
New-Item -Path "$key\shell\open\command" -Force | Out-Null
Set-ItemProperty -Path $key -Name "(default)" -Value "URL:Claude session"
Set-ItemProperty -Path $key -Name "URL Protocol" -Value ""
Set-ItemProperty -Path "$key\shell\open\command" -Name "(default)" -Value "`"$pythonw`" `"$handler`" `"%1`""

Write-Output "Installed. claude-session:// links now open with $handler"
