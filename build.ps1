# Baut Modbus Reader:
#   1. dist\ModbusReader\ModbusReader.exe            (Programm mit Versions-Info)
#   2. dist\installer\ModbusReader-Setup-X.Y.Z.exe   (Installer, braucht Inno Setup 6)
# Aufruf:  powershell -ExecutionPolicy Bypass -File build.ps1
# Die Versionsnummer steht nur in modbus_reader\__init__.py (__version__).
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

$py = ".\.venv\Scripts\python.exe"
if (-not (Test-Path $py)) {
    python -m venv .venv
    & $py -m pip install -r requirements.txt
}
& $py -m pip install --quiet --disable-pip-version-check pyinstaller

New-Item -ItemType Directory -Force build | Out-Null
$version = (& $py tools\version_info.py build\version_info.txt | Select-Object -Last 1).Trim()
if ($LASTEXITCODE -ne 0) { throw "Versionsnummer ungültig (siehe oben)." }
Write-Host "Baue Modbus Reader $version ..."

& $py -m PyInstaller --noconfirm --clean ModbusReader.spec
if ($LASTEXITCODE -ne 0) { throw "Build fehlgeschlagen (siehe Meldungen oben)." }
Write-Host "Fertig: dist\ModbusReader\ModbusReader.exe"

# --- Installer -------------------------------------------------------------
$iscc = @(
    "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe",
    "$env:ProgramFiles\Inno Setup 6\ISCC.exe",
    "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe"
) | Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $iscc) {
    Write-Warning "Inno Setup 6 nicht gefunden - Installer wurde nicht gebaut. Installieren mit:  winget install JRSoftware.InnoSetup"
    return
}
& $iscc /Qp "/DAppVersion=$version" installer\ModbusReader.iss
if ($LASTEXITCODE -ne 0) { throw "Installer-Build fehlgeschlagen (siehe Meldungen oben)." }
Write-Host "Fertig: dist\installer\ModbusReader-Setup-$version.exe"
