# Windows hosted CI only. Two disposable limited scheduled tasks, no WSL.
$ErrorActionPreference='Stop'
if($env:GITHUB_ACTIONS -ne 'true' -or -not $env:RUNNER_TEMP){throw 'CI_ONLY'}
$id=[guid]::NewGuid().ToString('N')
$root=Join-Path $env:RUNNER_TEMP ('rqa-independent-recovery-'+$id)
$workerName='Ch15RqaWorkerFixture-'+$id
$recoveryName='Ch15RqaRecoveryFixture-'+$id
$py=(Get-Command python.exe -ErrorAction Stop).Source
$fixture=(Resolve-Path (Join-Path $PSScriptRoot 'scheduled_recovery_fixture.py')).Path
$me=[Security.Principal.WindowsIdentity]::GetCurrent()
$principal=New-ScheduledTaskPrincipal -UserId $me.Name -LogonType Interactive -RunLevel Limited
$trigger=New-ScheduledTaskTrigger -Once -At (Get-Date).AddHours(1)
$settings=New-ScheduledTaskSettingsSet -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Minutes 3) -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
function Await-File([string]$path,[int]$seconds=30){
    $deadline=[Diagnostics.Stopwatch]::StartNew()
    while(-not (Test-Path -LiteralPath $path)){
        if($deadline.Elapsed.TotalSeconds -ge $seconds){throw "FIXTURE_TIMEOUT $path"}
        Start-Sleep -Milliseconds 100
    }
}
New-Item -ItemType Directory -Path $root | Out-Null
try{
    & $py -I -B $fixture prepare $root
    if($LASTEXITCODE -ne 0){throw 'FIXTURE_PREPARE'}
    $p=Join-Path $root ('f'*32)
    foreach($entry in @(@{name=$workerName;mode='worker'},@{name=$recoveryName;mode='recover'})){
        $action=New-ScheduledTaskAction -Execute $py -Argument ('-I -B "{0}" {1} "{2}"' -f $fixture,$entry.mode,$root)
        Register-ScheduledTask -TaskName $entry.name -Action $action -Trigger $trigger -Principal $principal -Settings $settings | Out-Null
    }
    Start-ScheduledTask -TaskName $workerName
    Await-File (Join-Path $p 'worker-claim.json')
    Start-ScheduledTask -TaskName $recoveryName
    Await-File (Join-Path $p 'fixture-mutation.json')
    if((Get-ScheduledTask -TaskName $recoveryName).State.ToString() -ne 'Running'){throw 'INDEPENDENT_TASK_NOT_LIVE'}
    if([IO.File]::ReadAllText((Join-Path $p 'fixture.bin')) -ne 'disabled'){throw 'FIXTURE_NOT_MUTATED'}
    Stop-ScheduledTask -TaskName $workerName
    Await-File (Join-Path $p 'fixture-recovery.json') 45
    & $py -I -B $fixture verify $root
    if($LASTEXITCODE -ne 0){throw 'FIXTURE_VERIFY'}
    $deadline=[Diagnostics.Stopwatch]::StartNew()
    while((Get-ScheduledTask -TaskName $recoveryName).State.ToString() -eq 'Running'){
        if($deadline.Elapsed.TotalSeconds -ge 10){throw 'RECOVERY_TASK_DID_NOT_EXIT'}
        Start-Sleep -Milliseconds 100
    }
    if((Get-ScheduledTaskInfo -TaskName $recoveryName).LastTaskResult -ne 0){throw 'RECOVERY_TASK_EXIT'}
    Write-Host 'RQA_TASK_BOUNDARY_PASS worker_task_stopped=true recovery_task_exit=0 owner_mutation=false'
}finally{
    foreach($name in @($workerName,$recoveryName)){
        if(Get-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue){
            Stop-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue
            Unregister-ScheduledTask -TaskName $name -Confirm:$false -ErrorAction Stop
        }
    }
    Remove-Item -LiteralPath $root -Recurse -Force
}
