$ErrorActionPreference = 'Stop'
# Real Windows hosted-runner integration, disposable CI paths only.
$root=Join-Path $env:ProgramData 'Ch15RemoteQA'
$local=Join-Path $env:LOCALAPPDATA 'SentinelX'
$private=Join-Path $env:LOCALAPPDATA 'Ch15RemoteQA'
if ((Test-Path $root) -or (Test-Path $local) -or (Test-Path $private) -or
    (Get-ScheduledTask -TaskName SentinelX -ErrorAction SilentlyContinue) -or
    (Get-ScheduledTask -TaskName Ch15RemoteQA -ErrorAction SilentlyContinue)) {throw 'CI_FIXTURE_NOT_CLEAN'}
$evidence=Join-Path $env:RUNNER_TEMP 'ch15-rqa-installer-evidence'
New-Item -ItemType Directory -Path $evidence | Out-Null
$script=Join-Path $PSScriptRoot '../scripts/install_ch15_remote_qa.ps1'
$me=[Security.Principal.WindowsIdentity]::GetCurrent()
$principal=New-ScheduledTaskPrincipal -UserId $me.Name -LogonType Interactive -RunLevel Limited
$utf8=[System.Text.UTF8Encoding]::new($false)
function Write-Request([string]$id,[string]$op,[string]$pin='a4d942e900fd4ad789f528f95b11f7c1cb0ccea1'){
    $d=@{schema='ch15.rqa-request.v1';request_id=$id;operation=$op;runner_pin=$pin}
    [IO.File]::WriteAllText((Join-Path $local "uploads/ch15-rqa-inbox/$id.json"),($d|ConvertTo-Json -Compress),$utf8)
}
function Await-Receipt([string]$id,[int]$seconds=65){
    $p=Join-Path $local "workspace/ch15-rqa-control/$id.json"
    $deadline=[DateTime]::UtcNow.AddSeconds($seconds)
    do {
        if(Test-Path $p){return (Get-Content $p -Raw | ConvertFrom-Json)}
        Start-Sleep -Seconds 2
    } while([DateTime]::UtcNow -lt $deadline)
    Get-ScheduledTask -TaskName Ch15RemoteQA | Select-Object TaskName,State | Format-List | Out-Host
    Get-ScheduledTaskInfo -TaskName Ch15RemoteQA | Format-List | Out-Host
    throw 'NATIVE_TASK_RECEIPT_TIMEOUT'
}
try {
    New-Item -ItemType Directory -Path (Join-Path $local 'workspace'),(Join-Path $local 'uploads') -Force | Out-Null
    python -m venv (Join-Path $local '.venv')
    if($LASTEXITCODE -ne 0){throw 'CI_VENV'}
    $py=Join-Path $local '.venv/Scripts/python.exe'
    $config=@{exec_mode='allowlist';disabled_ops=@('script_run');allowed_commands=@('whoami','wsl.exe --version');file_ops=@{paths=@(@{path=(Join-Path $local 'workspace');access='rw'},@{path=(Join-Path $local 'uploads');access='rw'})}}
    [IO.File]::WriteAllText((Join-Path $local 'config.yaml'),($config|ConvertTo-Json -Depth 8),$utf8)
    $configHash=(Get-FileHash (Join-Path $local 'config.yaml')).Hash
    $a=New-ScheduledTaskAction -Execute $py -Argument '--version'
    $t=New-ScheduledTaskTrigger -AtLogOn -User $me.Name
    Register-ScheduledTask -TaskName SentinelX -Action $a -Trigger $t -Principal $principal | Out-Null
    # Inject an expected hash failure into a disposable copy, not production.
    $bad=Join-Path $env:RUNNER_TEMP 'ch15-rqa-bad-hash-installer.ps1'
    $badText=(Get-Content -LiteralPath $script -Raw).Replace('1689ea5a42cb1e1a8d980e10f36e8f1e832cadee92c7eb2a950f30404ae75343',('0'*64))
    [IO.File]::WriteAllText($bad,$badText,$utf8)
    $rolledBack=$false
    try {& $bad} catch {
        if($_.Exception.Message -notmatch 'RQA_DOWNLOAD_HASH_MISMATCH'){throw}
        $rolledBack=$true
    }
    if(-not $rolledBack -or (Test-Path $root) -or (Test-Path $private) -or (Get-ScheduledTask -TaskName Ch15RemoteQA -ErrorAction SilentlyContinue)){throw 'INSTALL_ROLLBACK_FAILED'}
    if((Get-FileHash (Join-Path $local 'config.yaml')).Hash -ne $configHash){throw 'ROLLBACK_CHANGED_AGENT'}
    Write-Host 'RQA_INSTALL_ROLLBACK_PASS'
    & $script
    if(-not (Test-Path (Join-Path $root 'installed-files.json'))){throw 'MISSING_MANIFEST'}
    $task=Get-ScheduledTask -TaskName Ch15RemoteQA
    if($task.Principal.RunLevel.ToString() -ne 'Limited' -or $task.Principal.LogonType.ToString() -ne 'Interactive'){throw 'TASK_PRIVILEGE'}
    if((Get-FileHash (Join-Path $local 'config.yaml')).Hash -ne $configHash){throw 'AGENT_POLICY_CHANGED'}
    $manifest=Get-Content (Join-Path $root 'installed-files.json') -Raw | ConvertFrom-Json
    if(@($manifest.PSObject.Properties).Count -ne 15){throw 'INSTALL_FILE_COUNT'}
    $manifest | ConvertTo-Json -Depth 6 | Set-Content (Join-Path $evidence 'installed-files.json') -Encoding utf8
    Export-ScheduledTask -TaskName Ch15RemoteQA | Set-Content (Join-Path $evidence 'task.xml') -Encoding utf8
    & $script
    # Reproduce actual owner state, without silently re-enabling an operator-disabled task.
    Disable-ScheduledTask -TaskName Ch15RemoteQA | Out-Null
    $disabledRefused=$false
    try { & $script } catch {
        if($_.Exception.Message -notmatch 'RQA_TASK_DISABLED'){throw}
        $disabledRefused=$true
    }
    if(-not $disabledRefused -or (Get-ScheduledTask -TaskName Ch15RemoteQA).State.ToString() -ne 'Disabled'){throw 'DISABLED_TASK_NOT_REFUSED'}
    Write-Host 'RQA_DISABLED_TASK_REFUSAL_PASS'
    # Only explicit operator repair can enable the existing verified task.
    & $script -EnableExistingTask
    $enabled=Get-ScheduledTask -TaskName Ch15RemoteQA
    if($enabled.State.ToString() -notin @('Ready','Running') -or -not $enabled.Settings.Enabled){throw 'RQA_REPAIR_NOT_ENABLED'}
    Write-Host 'RQA_DISABLED_TASK_REPAIR_PASS'
    $id1='11111111111111111111111111111111'
    Write-Request $id1 'host-profile'
    Start-ScheduledTask -TaskName Ch15RemoteQA
    $one=Await-Receipt $id1
    if($one.status -ne 'COMPLETE' -or $one.decision -ne 'HOLD' -or $one.owner_environment_acceptance){throw 'FIRST_NATIVE_RECEIPT'}
    $one | ConvertTo-Json -Depth 8 | Set-Content (Join-Path $evidence 'receipt1.json') -Encoding utf8
    $id2='22222222222222222222222222222222'
    Write-Request $id2 'host-profile'
    $deadline=[DateTime]::UtcNow.AddSeconds(20)
    while((Get-ScheduledTask -TaskName Ch15RemoteQA).State -eq 'Running' -and [DateTime]::UtcNow -lt $deadline){Start-Sleep -Milliseconds 500}
    Start-ScheduledTask -TaskName Ch15RemoteQA
    $two=Await-Receipt $id2
    if($two.status -ne 'COMPLETE' -or $one.request_id -eq $two.request_id){throw 'SECOND_NATIVE_RECEIPT'}
    $two | ConvertTo-Json -Depth 8 | Set-Content (Join-Path $evidence 'receipt2.json') -Encoding utf8
    $firstHash=(Get-FileHash (Join-Path $local "workspace/ch15-rqa-control/$id1.json")).Hash
    Start-ScheduledTask -TaskName Ch15RemoteQA
    Start-Sleep -Seconds 3
    if((Get-FileHash (Join-Path $local "workspace/ch15-rqa-control/$id1.json")).Hash -ne $firstHash){throw 'REPLAY_CHANGED_RECEIPT'}
    # Third request is triggered only by the configured one-minute schedule.
    $id3='33333333333333333333333333333333'
    Write-Request $id3 'host-profile'
    $three=Await-Receipt $id3 120
    if($three.status -ne 'COMPLETE' -or $three.request_id -ne $id3){throw 'AUTOMATIC_POLL_RECEIPT'}
    $three | ConvertTo-Json -Depth 8 | Set-Content (Join-Path $evidence 'receipt3-auto.json') -Encoding utf8
    Write-Host 'RQA_AUTOMATIC_POLL_PASS manual_start=false'
    Stop-ScheduledTask -TaskName Ch15RemoteQA -ErrorAction SilentlyContinue
    $runner=Join-Path $root 'remote_qa_runner.py'
    $originalRunner=[IO.File]::ReadAllBytes($runner)
    [IO.File]::AppendAllText($runner,[Environment]::NewLine+'# CI tamper')
    $refused=$false
    try {& $script} catch {$refused=$true;Write-Host "RQA_EXPECTED_TAMPER_REFUSAL $($_.Exception.Message)"}
    if(-not $refused){throw 'TAMPER_NOT_REFUSED'}
    Write-Host 'RQA_INSTALL_NATIVE_PASS distinct_receipts=3 automatic_receipts=1 replay=0 agent_policy_unchanged=true tamper_refused=true'
    [IO.File]::WriteAllBytes($runner,$originalRunner)
    & $script
    $upgrade=Join-Path $PSScriptRoot '../scripts/upgrade_ch15_remote_qa_runner.ps1'
    $oldManifestHash=(Get-FileHash (Join-Path $root 'installed-files.json')).Hash
    $oldReceiptHash=(Get-FileHash (Join-Path $local "workspace/ch15-rqa-control/$id1.json")).Hash
    # Reject a wrong download digest before changing the existing installation.
    $badUpgrade=Join-Path $env:RUNNER_TEMP 'rqa-bad-upgrade.ps1'
    $badText=(Get-Content -LiteralPath $upgrade -Raw).Replace('638660f8f525d4bda907089d3fc52862f9da11afe87953eab09613157a112d55',('0'*64))
    [IO.File]::WriteAllText($badUpgrade,$badText,$utf8)
    $refused=$false
    try{& $badUpgrade}catch{
        if($_.Exception.Message -notmatch 'RQA_UPGRADE_DOWNLOAD_HASH'){throw}
        $refused=$true
    }
    if(-not $refused -or (Get-FileHash (Join-Path $root 'installed-files.json')).Hash -ne $oldManifestHash){throw 'RQA_BAD_UPGRADE_CHANGED_INSTALL'}
    Write-Host 'RQA_UPGRADE_BAD_HASH_REFUSAL_PASS'
    # Fail after the protected replacement to exercise actual rollback.
    $fault=Join-Path $env:RUNNER_TEMP 'rqa-injected-upgrade.ps1'
    $faultText=(Get-Content -LiteralPath $upgrade -Raw).Replace('    $specs=$newSpecs'+[Environment]::NewLine+'    Verify-Files','    $specs=$newSpecs'+[Environment]::NewLine+'    Verify-Files')
    # Exact LF/CRLF independent insertion immediately after all replacements.
    $faultText=$faultText.Replace('    $specs=$newSpecs','    if($changed){throw "RQA_CI_POST_COPY_FAILURE"}'+[Environment]::NewLine+'    $specs=$newSpecs')
    [IO.File]::WriteAllText($fault,$faultText,$utf8)
    $rolledBack=$false
    try{& $fault}catch{
        if($_.Exception.Message -notmatch 'RQA_CI_POST_COPY_FAILURE'){throw}
        $rolledBack=$true
    }
    if(-not $rolledBack -or (Get-FileHash (Join-Path $root 'installed-files.json')).Hash -ne $oldManifestHash){throw 'RQA_UPGRADE_ROLLBACK_FAILED'}
    & $script
    Write-Host 'RQA_UPGRADE_ROLLBACK_PASS'
    & $upgrade
    & $upgrade
    if((Get-FileHash (Join-Path $local "workspace/ch15-rqa-control/$id1.json")).Hash -ne $oldReceiptHash){throw 'RQA_OLD_RECEIPT_CHANGED'}
    if((Get-FileHash (Join-Path $local 'config.yaml')).Hash -ne $configHash){throw 'RQA_AGENT_POLICY_CHANGED'}
    $newPin='e9ca48d2a83aabe2bdd185f90f565aeeba4fc3f4'
    $id4='44444444444444444444444444444444'
    Write-Request $id4 'host-profile' $newPin
    $four=Await-Receipt $id4 120
    if($four.status -ne 'COMPLETE' -or $four.runner_pin -ne $newPin){throw 'RQA_UPGRADED_AUTOMATIC_REQUEST_FAILED'}
    $four | ConvertTo-Json -Depth 8 | Set-Content (Join-Path $evidence 'receipt4-upgraded.json') -Encoding utf8
    $detail=($four.result.stdout | ConvertFrom-Json)
    $profile=Get-Content -LiteralPath (Join-Path $detail.evidence_path 'receipt.json') -Raw | ConvertFrom-Json
    if($profile.runner_sha256 -ne '638660f8f525d4bda907089d3fc52862f9da11afe87953eab09613157a112d55'){throw 'RQA_UPGRADED_HASH_WITNESS'}
    $profile | ConvertTo-Json -Depth 10 | Set-Content (Join-Path $evidence 'profile4-upgraded.json') -Encoding utf8
    Write-Host 'RQA_UPGRADE_NATIVE_PASS old_receipt_preserved=true agent_policy_unchanged=true automatic_request=true'

} finally {
    foreach($name in @('Ch15RemoteQA','SentinelX')){
        Stop-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue
        Unregister-ScheduledTask -TaskName $name -Confirm:$false -ErrorAction SilentlyContinue
    }
    foreach($p in @($root,$local,$private)){
        if(Test-Path $p){Remove-Item -LiteralPath $p -Recurse -Force -ErrorAction SilentlyContinue}
    }
}
