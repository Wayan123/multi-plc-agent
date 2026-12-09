<#
Install the Windows runtime for cx_transfer.py in its own venv.

  powershell -ExecutionPolicy Bypass -File tools\omron-cx-transfer\install.ps1

Creates %LOCALAPPDATA%\multi-plc-agent\omron-cx-transfer\venv with hash-pinned
pywinauto/pywin32 and checks CX-Programmer and Windows OCR. It installs nothing
system-wide and changes no Windows settings.
#>
param(
    [string]$Python = '',
    [string]$CxProgrammer = 'C:\Program Files (x86)\OMRON\CX-One\CX-Programmer\CX-P.exe'
)
$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$root = Join-Path $env:LOCALAPPDATA 'multi-plc-agent\omron-cx-transfer'
$venv = Join-Path $root 'venv'

if (-not (Test-Path $CxProgrammer)) { throw "CX-Programmer not found: $CxProgrammer" }
$version = (Get-Item $CxProgrammer).VersionInfo.FileVersion
Write-Output "CX-Programmer $version"

if (-not $Python) {
    $uv = Get-Command uv -ErrorAction SilentlyContinue
    if ($uv) {
        & $uv.Source venv --python 3.13 $venv
    } else {
        $py = Get-Command py -ErrorAction SilentlyContinue
        if (-not $py) { throw 'Need uv or the Python launcher (py). Install Python 3.10+ from python.org.' }
        & $py.Source -3 -m venv $venv
    }
} else {
    & $Python -m venv $venv
}
$pythonExe = Join-Path $venv 'Scripts\python.exe'
$uv = Get-Command uv -ErrorAction SilentlyContinue
if ($uv) {
    & $uv.Source pip install --python $pythonExe --require-hashes --only-binary :all: -r (Join-Path $here 'requirements-windows.txt')
} else {
    & $pythonExe -m pip install --require-hashes --only-binary :all: -r (Join-Path $here 'requirements-windows.txt')
}
if ($LASTEXITCODE) { throw 'dependency install failed' }
& $pythonExe -c "import pywinauto, win32gui, win32ui; print('pywinauto', pywinauto.__version__)"

$probe = Join-Path $root 'ocr-probe.txt'
& powershell.exe -NoProfile -Command "Add-Type -AssemblyName System.Runtime.WindowsRuntime; `$null=[Windows.Media.Ocr.OcrEngine,Windows.Foundation,ContentType=WindowsRuntime]; `$null=[Windows.Globalization.Language,Windows.Globalization,ContentType=WindowsRuntime]; if ([Windows.Media.Ocr.OcrEngine]::TryCreateFromLanguage([Windows.Globalization.Language]::new('en-US'))) { 'Windows OCR en-US: available' } else { 'Windows OCR en-US: MISSING (Settings > Time & language > Language > add English (United States) with OCR)' }" | Tee-Object -FilePath $probe
Write-Output "Runner python: $pythonExe"
Write-Output "Next: copy transfer.example.json, fill it in, then run:"
Write-Output "  $pythonExe $here\cx_transfer.py check --config <your.json>"
