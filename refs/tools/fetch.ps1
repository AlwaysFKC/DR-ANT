# Download reference documents listed below into refs/raw and extract their text.
# Downloaded files are third-party material for private study: refs/raw is git-ignored.
$ErrorActionPreference = 'Continue'
$ProgressPreference = 'SilentlyContinue'
$root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$raw = Join-Path $root 'refs\raw'
New-Item -ItemType Directory -Force $raw | Out-Null
$py = Join-Path $root '.venv\Scripts\python.exe'
$ext = Join-Path $root 'refs\tools\extract.py'
$ua = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130 Safari/537.36'

$list = @(
  @('niu2018_virtual_multipath', 'http://www-public.imtbs-tsp.eu/~zhang_da/pub/conext.pdf'),
  @('savazzi2022_smart_antennas', 'https://arxiv.org/pdf/2205.00973'),
  @('people_counting_beamsteer_2026', 'https://arxiv.org/pdf/2606.23710v1'),
  @('microdoppler_propellers_isac', 'https://arxiv.org/pdf/2401.14287v2'),
  @('microdoppler_multiprop_isac', 'https://arxiv.org/pdf/2504.05168'),
  @('beam_switched_uca_2026', 'https://arxiv.org/pdf/2611.02378v1'),
  @('ursi2005_espar', 'https://www.ursi.org/proceedings/procGA05/pdf/C02.1(01431).pdf'),
  @('nict_self_controlled', 'https://www2.nict.go.jp/promotion/ktr/kiban/patent-article/article/self-controlled3.pdf'),
  @('isap2016_espar_analog_switch', 'https://www.ieice.org/cs/isap/ISAP_Archives/2016/pdf/POS2-65.pdf'),
  @('isap2016_espar_24ghz', 'https://www.ieice.org/~isap/ISAP_Archives/2016/pdf/POS1-62.pdf'),
  @('jpier_downhill_simplex', 'https://www.jpier.org/ac_api/download.php?id=11042712'),
  @('cirsense2025', 'https://arxiv.org/pdf/2510.11374'),
  @('bistatic_csi_power_tracking', 'https://arxiv.org/pdf/2511.22144v1'),
  @('mdpi_drone_microdoppler_types', 'https://www.mdpi.com/2504-446X/7/4/280/pdf')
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
