# Long openEMS jobs, in order of value. Run from the repository root:
#
#   powershell -NoProfile -ExecutionPolicy Bypass -File sim\ems\run_all.ps1
#
# Log: sim\out\ems_run_all.log, ends with "JOB END". Close heavy programs first: the PC has 4 cores
# and about 12 GB, and each run uses ~1 GB. Expected time (measured speed 8 MCells/s, ~0.8 M cells):
#   centre + ring1: about 30 to 60 min each; the three monopole runs: 10 to 30 min each.
# After centre and ring1 finish you can already run:  .venv\Scripts\python.exe sim\ems\post_ems.py
$ErrorActionPreference = 'Continue'
$py = '.venv-ems\Scripts\python.exe'
$log = 'sim\out\ems_run_all.log'
function Step($name, $argv) {
  "[$(Get-Date -Format s)] START $name" | Out-File $log -Append
  & $py -u sim\ems\espar_ems.py @argv *>> $log
  "[$(Get-Date -Format s)] END $name exit=$LASTEXITCODE" | Out-File $log -Append
}
"" | Out-File $log
Step 'centre'  @('--excite', '0', '--tag', 'centre', '--near-mm', '2.0')
Step 'ring1'   @('--excite', '1', '--tag', 'ring1', '--near-mm', '2.0')
Step 'mono3'   @('--only-center', '--excite', '0', '--tag', 'mono_3p0', '--near-mm', '3.0')
Step 'mono2'   @('--only-center', '--excite', '0', '--tag', 'mono_2p0', '--near-mm', '2.0')
Step 'mono1p5' @('--only-center', '--excite', '0', '--tag', 'mono_1p5', '--near-mm', '1.5')
"JOB END" | Out-File $log -Append
