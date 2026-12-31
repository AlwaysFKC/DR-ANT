# Build firmware/csi-probe with ESP-IDF 5.5 installed in D:\Espressif.
# The build directory lives outside OneDrive (sync locks make CMake hang).
# Set $env:DRANT_ESPRESSIF if ESP-IDF is installed in another folder.
# Usage: powershell -NoProfile -File tools\idf_build.ps1 [-Action build|flash|monitor] [-Port COM5]
param(
  [string]$Action = "build",
  [string]$Port = "",
  [string]$BuildDir = "C:\esp-build\csi-probe"
)
$ErrorActionPreference = "Continue"
$root = Split-Path -Parent $PSScriptRoot
$proj = Join-Path $root "firmware\csi-probe"
$esp = if ($env:DRANT_ESPRESSIF) { $env:DRANT_ESPRESSIF } else { "D:\Espressif" }
$env:IDF_TOOLS_PATH = $esp
$env:IDF_PATH = "$esp\frameworks\esp-idf-v5.5.7"
$env:PATH = "$esp\python_env\idf5.5_py3.11_env\Scripts;$esp\tools\idf-git\2.44.0\cmd;" + $env:PATH
& "$env:IDF_PATH\export.ps1" *> $null
Set-Location $proj
$common = @("-B", $BuildDir, "-D", "SDKCONFIG=$BuildDir\sdkconfig")
if (-not (Test-Path "$BuildDir\sdkconfig")) {
  idf.py @common set-target esp32s3
}
$extra = @()
if ($Port) { $extra += @("-p", $Port) }
idf.py @common @extra $Action
"IDF END exit=$LASTEXITCODE"
