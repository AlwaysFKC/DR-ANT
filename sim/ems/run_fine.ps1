# Same two ESPAR runs as run_all.ps1 with 1.5 mm cells in the antenna region (about 1.2 M cells).
# Then:  .venv\Scripts\python.exe sim\ems\post_ems.py centre_15 ring1_15 _15
$py = '.venv-ems\Scripts\python.exe'
$log = 'sim\out\ems_run_fine.log'
"" | Out-File $log
foreach ($job in @(@('centre_15', '0'), @('ring1_15', '1'))) {
  "[$(Get-Date -Format s)] START $($job[0])" | Out-File $log -Append
  & $py -u sim\ems\espar_ems.py --excite $job[1] --tag $job[0] --near-mm 1.5 *>> $log
  "[$(Get-Date -Format s)] END $($job[0]) exit=$LASTEXITCODE" | Out-File $log -Append
}
"JOB END" | Out-File $log -Append
