[CmdletBinding()]
param([switch]$Collect)
$ErrorActionPreference='Stop'
if(-not $Collect){
    Write-Output 'CH15_P2_R01_PLAN_ONLY; fixed read-only audit; no clock/service/task/config changes'
    return
}
# No arbitrary input, no new privileges or task registration, no changes to P2 markers.
$id=[Security.Principal.WindowsIdentity]::GetCurrent()
$principal=[Security.Principal.WindowsPrincipal]::new($id)
if(-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)){throw 'ADMIN_READONLY_AUDIT_REQUIRED'}
$homeRoot=Join-Path $env:ProgramData 'Ch15OwnerP0'
$ev=Join-Path $homeRoot 'evidence'
$release=Join-Path $homeRoot 'clock_diag_windows_recovery.ps1'
$pin='f2aae0eeb4e81cbaa6d9e9c4aef19258c46c100e'
$sha='9b03a09dafb8873b1d2ab8802037120de330625d7a2ed3e768c42fec2172f82f'
function Hash([string]$Path){(Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant()}
function Assert-Plain([string]$Path){
    $item=Get-Item -LiteralPath $Path -Force
    if($item.Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'REPARSE_POINT_NO_AUDIT'}
}
foreach($p in @($homeRoot,$ev,$release,(Join-Path $ev 'p2'))){Assert-Plain $p}
if((Hash $release) -cne $sha){throw 'INSTALLED_SOURCE_HASH_MISMATCH'}
$cases=@(Get-ChildItem -LiteralPath (Join-Path $ev 'p2') -Directory -Force)
if($cases.Count -ne 1){throw 'ORIGINAL_CASE_NOT_UNIQUE_NO_AUDIT'}
$case=$cases[0].FullName
Assert-Plain $case
$required=@('before-state.json','source-receipt.json','executed-source.ps1','w32time-before.reg','manual-rollback.txt','owner-original-snapshot.json','owner-applied-snapshot.json','owner-management.json','owner-natural-baseline-sync-fields.json','owner-natural-6-sync-fields.json','progress.log')
$hashes=[ordered]@{}
foreach($n in $required){
    $p=Join-Path $case $n
    Assert-Plain $p
    $hashes[$n]=Hash $p
}
if($hashes['executed-source.ps1'] -cne $sha){throw 'EXECUTED_SOURCE_HASH_MISMATCH'}
$receipt=Get-Content -LiteralPath (Join-Path $case 'source-receipt.json') -Raw|ConvertFrom-Json
if($receipt.pin -cne $pin -or $receipt.sha256 -cne $sha -or $receipt.owner_recovery_approved -ne $true -or $receipt.adaptive_observation_approved -ne $true){throw 'ORIGINAL_RECEIPT_MISMATCH'}
$original=Get-Content -LiteralPath (Join-Path $case 'owner-original-snapshot.json') -Raw|ConvertFrom-Json
$applied=Get-Content -LiteralPath (Join-Path $case 'owner-applied-snapshot.json') -Raw|ConvertFrom-Json
$before=Get-Content -LiteralPath (Join-Path $case 'before-state.json') -Raw|ConvertFrom-Json
$taskName='Ch15OwnerP2AdaptiveOnce'
# Read-only mode of exact existing recovery source. No entrypoint execution.
. $release -LibraryOnly
$run=Join-Path $ev ('p2-r01-audit-'+[guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $run|Out-Null
$script:root=$run
$script:status=@{}
$watch=[Diagnostics.Stopwatch]::StartNew()
$start=(Get-Item -LiteralPath (Join-Path $case 'before-state.json')).LastWriteTime.AddMinutes(-5)
$end=Get-Date
function Save-AuditEvents([string]$Label,[hashtable]$Filter,[string]$Match=''){
    # No channel enablement; record unavailable/empty separately. Evidence remains on PC.
    try{
        $meta=Get-WinEvent -ListLog $Filter.LogName -ErrorAction Stop
        $rows=@(Get-WinEvent -FilterHashtable $Filter -ErrorAction Stop)
        if($Match){$rows=@($rows|Where-Object {$_.ToXml() -match $Match})}
        Save-Json ($Label+'.json') @{channel_enabled=$meta.IsEnabled;record_count=$meta.RecordCount;records=@($rows|ForEach-Object {@{id=$_.Id;record_id=$_.RecordId;time=$_.TimeCreated.ToString('o');provider=$_.ProviderName;xml=$_.ToXml()}})}
        return 'READ'
    }catch{
        $kind=if($_.FullyQualifiedErrorId -match 'NoMatchingEventsFound'){'NO_MATCH'}else{'UNAVAILABLE'}
        Save-Json ($Label+'-error.json') @{status=$kind;error_id=$_.FullyQualifiedErrorId;message=$_.Exception.Message}
        return $kind
    }
}
function Get-ConfigAuditDecision([bool]$BackupConsistent,[bool]$ManagedClear,[bool]$Idle,[bool]$CurrentMatches,[string]$Peer){
    if(-not ($BackupConsistent -and $ManagedClear -and $Idle -and $CurrentMatches)){return 'P2_CONFIGURATION_CONFLICT_HOLD'}
    if($Peer -ceq 'time.windows.com,0x9'){return 'ORIGINAL_STATIC_MATCH_REVIEW_REQUIRED'}
    if($Peer -ceq 'time.windows.com,0x8'){return 'ADAPTIVE_STATIC_MATCH_REVIEW_REQUIRED'}
    return 'P2_CONFIGURATION_CONFLICT_HOLD'
}
function Read-TaskState {
    $t=Get-ScheduledTask -TaskPath '\' -TaskName $taskName -ErrorAction Stop
    $info=Get-ScheduledTaskInfo -TaskPath '\' -TaskName $taskName -ErrorAction Stop
    $procs=@(Get-CimInstance Win32_Process -Filter "Name='powershell.exe' OR Name='pwsh.exe'" -OperationTimeoutSec 10|Where-Object {$_.CommandLine -match 'p2-once\.ps1|clock_diag_windows_recovery\.ps1'})
    $wsl=Native 'wsl.exe' @('--list','--verbose') 20 ('wsl-census-'+[guid]::NewGuid().ToString('N'))
    $robot=@(Get-Process -Name @('gz','gazebo','gzserver','gzclient','rviz2','ros2','com.docker.backend') -ErrorAction SilentlyContinue)
    return @{state=[string]$t.State;last_run=$info.LastRunTime.ToString('o');last_result=$info.LastTaskResult;execution_limit=[string]$t.Settings.ExecutionTimeLimit;stop_on_battery=$t.Settings.StopIfGoingOnBatteries;idle_stop=$t.Settings.IdleSettings.StopOnIdleEnd;run_only_idle=$t.Settings.RunOnlyIfIdle;logon_type=[string]$t.Principal.LogonType;related_processes=@($procs|Select-Object ProcessId,ParentProcessId,CreationDate,Name);wsl_exit=$wsl.exit;native_robot_count=$robot.Count}
}
try{
    Save-Json 'original-file-hashes.json' $hashes
    $t0=Read-TaskState
    Save-Json 'task-before.json' $t0
    Export-ScheduledTask -TaskPath '\' -TaskName $taskName|Out-File -LiteralPath (Join-Path $run 'p2-task.xml') -Encoding unicode
    $filters=@{}
    $filters.scheduler=Save-AuditEvents 'scheduler' @{LogName='Microsoft-Windows-TaskScheduler/Operational';StartTime=$start;EndTime=$end}
    # Security audit may not have been enabled. Do not change audit policy.
    $filters.process=Save-AuditEvents 'process' @{LogName='Security';Id=4688,4689;StartTime=$start;EndTime=$end} 'p2-once\.ps1|clock_diag_windows_recovery\.ps1|powershell\.exe|pwsh\.exe'
    $filters.system=Save-AuditEvents 'system' @{LogName='System';Id=1,12,13,41,42,107,109,506,507,1074,6005,6006,6008,7031,7034,7036,7040;StartTime=$start;EndTime=$end} 'Kernel-Power|Kernel-General|Power-Troubleshooter|EventLog|User32|W32Time|Windows Time'
    $filters.time=Save-AuditEvents 'time' @{LogName='System';ProviderName='Microsoft-Windows-Time-Service';StartTime=$start;EndTime=$end}
    $filters.time_operational=Save-AuditEvents 'time-operational' @{LogName='Microsoft-Windows-Time-Service/Operational';StartTime=$start;EndTime=$end}
    $filters.application=Save-AuditEvents 'application' @{LogName='Application';Id=1000,1001,1002,1026;StartTime=$start;EndTime=$end} 'powershell|pwsh|PowerShell'
    $filters.session=Save-AuditEvents 'session' @{LogName='Microsoft-Windows-TerminalServices-LocalSessionManager/Operational';Id=21,23,24,25;StartTime=$start;EndTime=$end}
    $filters.powershell=Save-AuditEvents 'powershell' @{LogName='Windows PowerShell';Id=400,403,600;StartTime=$start;EndTime=$end} 'p2-once\.ps1|clock_diag_windows_recovery\.ps1'
    Save-Json 'event-coverage.json' $filters
    $mg=Get-Management
    Save-Json 'current-management.json' $mg
    $current=Life-Snapshot 'current'
    $q=Query-Time 'current'
    $mgClear=$false
    try{Check-Preflight $current.state $mg;$mgClear=$true}catch{Save-Json 'management-hold.json' @{error=$_.Exception.Message}}
    $backupOk=($original.state.peers -ceq 'time.windows.com,0x9' -and $original.state.state -ceq 'Running' -and $applied.state.state -ceq 'Running' -and (Owner-Static $original $applied 'time.windows.com,0x8'))
    foreach($k in @('state','start','delayed','type','peers','ntp_enabled')){if($before.$k -cne $original.state.$k){$backupOk=$false}}
    $t1=Read-TaskState
    Save-Json 'task-after.json' $t1
    $idle=($t0.state -eq 'Ready' -and $t1.state -eq 'Ready' -and @($t0.related_processes).Count -eq 0 -and @($t1.related_processes).Count -eq 0 -and $t0.last_run -eq $t1.last_run)
    foreach($n in $required){if((Hash (Join-Path $case $n)) -cne $hashes[$n]){$backupOk=$false}}
    $same=($current.state.state -ceq $original.state.state -and (Owner-Static $original $current $current.state.peers))
    $decision=Get-ConfigAuditDecision $backupOk $mgClear $idle $same $current.state.peers
    $result=[ordered]@{status='P2_R01_READONLY_AUDIT_COLLECTED_REVIEW_REQUIRED';config_candidate=$decision;backup_consistent=$backupOk;management_clear=$mgClear;recovery_idle=$idle;static_match=$same;peer=$current.state.peers;sync=$q.sync;event_coverage=$filters;elapsed_qpc_s=$watch.Elapsed.TotalSeconds;original_status_exists=(Test-Path -LiteralPath (Join-Path $case 'status.json'));clock_mutation=$false;owner_acceptance=$false}
    Save-Json 'audit-result.tmp' $result
    [IO.File]::Move((Join-Path $run 'audit-result.tmp'),(Join-Path $run 'audit-result.json'))
    Write-Output ('CH15_P2_R01_AUDIT_COLLECTED; '+$decision+'; no clock/service/task/config changes')
}catch{
    Save-Json 'audit-error.json' @{status='P2_R01_INCOMPLETE';error=$_.Exception.Message;clock_mutation=$false}
    throw
}
