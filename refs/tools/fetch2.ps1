# Second batch of references (see fetch.ps1).
$ErrorActionPreference = 'Continue'
$ProgressPreference = 'SilentlyContinue'
$root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$raw = Join-Path $root 'refs\raw'
$py = Join-Path $root '.venv\Scripts\python.exe'
$ext = Join-Path $root 'refs\tools\extract.py'
$ua = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130 Safari/537.36'
$list = @(
  @('rzymowski2022_two_row_espar', 'https://www.mdpi.com/1424-8220/22/5/2034/pdf'),
  @('dlr_passive_radar_array', 'https://elib.dlr.de/84092/1/920639.pdf'),
  @('infineon_bgsa143gl10', 'https://www.infineon.com/dgdl/Infineon-BGSA143GL10-DataSheet-v02_01-EN.pdf?fileId=5546d4626da6c043016dde5887c33cb9')
)
foreach ($item in $list) {
  $name, $url = $item
  $out = Join-Path $raw "$name.bin"
  try {
    Invoke-WebRequest -UseBasicParsing -UserAgent $ua -Uri $url -OutFile $out -TimeoutSec 60
    & $py $ext $out (Join-Path $raw "$name.txt")
  } catch {
    Write-Output "FAILED $name : $($_.Exception.Message)"
  }
}
Write-Output 'FETCH END'
