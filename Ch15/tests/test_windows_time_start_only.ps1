param([Parameter(Mandatory=$true)][string]$RunnerPath,[Parameter(Mandatory=$true)][string]$Case,[Parameter(Mandatory=$true)][string]$OutputRoot)
$ErrorActionPreference='Stop'
$fixtureRoot=$OutputRoot
. $RunnerPath -LibraryOnly -OutputRoot $fixtureRoot
$script:root=$fixtureRoot
if(Test-Path $script:root){throw 'FIXTURE_DIR_COLLISION'}
New-Item -ItemType Directory -Path $script:root -Force|Out-Null
if($script:root -ne $fixtureRoot){throw 'FIXTURE_ROOT_DRIFT'}
$script:case=$Case;$script:clock=100.;$script:state='Stopped';$script:starts=0;$script:stops=0;$script:startAt=$null
$script:originalTrigger=@('2:1:4f27f2de-14e2-430b-a549-7cd48cbc8245:0','2:2:cc4ba62a-162e-4648-847a-b6bdf993e335:0')
if($Case -eq 'running'){$script:state='Running'}
if($Case -eq 'unknown-trigger'){$script:originalTrigger=@('3:1:unknown:0')}
function Get-State {return @{state=$script:state;start=3;delayed=$null;type='NTP';peers='time.windows.com,0x9';ntp_enabled=1}}
function Read-Snapshot($Phase){
    $s=@{state=(Get-State);triggers=$script:originalTrigger;qc='fixed';registry_json='fixed';tasks_json='fixed'}
    if($script:case -eq 'drift' -and $script:starts -gt 0){$s.tasks_json='changed'}
    Save-Json ($Phase+'-snapshot.json') $s;return $s
}
function Get-Management{return @{domain=($script:case -eq 'managed');policy=$false;mdm_policy=$false;mdm_url=$false;enrollment=$false;identity=@{AzureAdJoined='NO';EnterpriseJoined='NO';DomainJoined='NO';WorkplaceJoined='NO'}}}
function Write-Backup($Original){
    Save-Json 'before-state.json' $Original
    Set-Content (Join-Path $script:root 'w32time-before.reg') 'fixture'
    Set-Content (Join-Path $script:root 'manual-rollback.txt') 'fixture rollback'
}
function Measure-Refs($Phase){
    $v=if($Phase -eq 'before'){.495}else{.015}
    $good=$script:case -ne 'reference-fail'
    return @(@{reachable=$good;count=5;median_s=$v;max_abs_s=$v},@{reachable=$good;count=5;median_s=$v;max_abs_s=$v})
}
function Event-Head($Phase){if($script:case -eq 'event-disabled'){throw 'TIME_OPERATIONAL_DISABLED_NO_CHANGE'};return @{record_id=100;oldest_record=1;qpc_s=$script:clock}}
function Read-NewEvents($Phase,$Base){
    if($script:case -eq 'event-gap' -and $Phase -eq 'observed'){throw 'EVENT_RECORD_COVERAGE_GAP'}
    $e=@(@{id=257;record=101},@{id=265;record=102})
    if($script:case -eq 'short' -or $Phase -eq 'post-restore'){$e+=@{id=258;record=103}}
    $r=@{count=$e.Count;events=$e};Save-Json ($Phase+'-events.json') $r;return $r
}
function Now-Qpc{return $script:clock}
function Wait-Qpc($Seconds){
    $script:clock+=$Seconds
    if($script:case -in @('short','restart') -and $script:clock-$script:startAt -ge 16){$script:state='Stopped'}
    if($script:case -eq 'restart' -and $script:clock-$script:startAt -ge 30){$script:state='Running'}
}
function Observe-Service{
    if($script:case -eq 'query-fail'){throw 'FIXTURE_QUERY_ERROR'}
    $pidCount=if($script:state -eq 'Running'){2}else{0}
    return @{state=$script:state;pid_socket_count=$pidCount;udp123=@()}
}
function Read-Sync($Phase){return @{source='time.windows.com,0x9';source_exit=0;status_exit=0;sync=@{healthy=$true;age_s=1}}}
function Native($Exe,$ArgsList,$Seconds,$Name){
    if($Exe -ne 'sc.exe'){throw 'UNEXPECTED_NATIVE'}
    if(($ArgsList -join ' ') -ceq 'start W32Time'){
        if(-not (Test-Path (Join-Path $script:root 'manual-rollback.txt'))){throw 'BACKUP_NOT_READY'}
        $script:starts++;$script:startAt=$script:clock;$script:state='Running'
        if($script:case -eq 'partial-start'){return @{exit=1}}
        if($script:case -eq 'concurrent-start'){return @{exit=1056}}
        return @{exit=0}
    }
    if(($ArgsList -join ' ') -ceq 'stop W32Time'){
        $script:stops++
        if($script:case -eq 'stop-fail'){return @{exit=1}}
        $script:state='Stopped';return @{exit=0}
    }
    throw 'UNEXPECTED_NATIVE_ARGS'
}
if($Case -eq 'pack-fail'){function Pack {throw 'FIXTURE_PACK_FAILED'}}
$thrown=$false
try{Run-StartExperiment}catch{$thrown=$true;Write-Host ('FIXTURE_CAUGHT='+$_.Exception.Message)}
$expected=@{
    'healthy'=@('START_ONLY_OBSERVED_REVIEW_REQUIRED','VERIFIED',1,1,$false)
    'short'=@('START_ONLY_OBSERVED_REVIEW_REQUIRED','VERIFIED',1,0,$false)
    'running'=@('START_ONLY_PREFLIGHT_HOLD','NOT_NEEDED',0,0,$false)
    'unknown-trigger'=@('START_ONLY_PREFLIGHT_HOLD','NOT_NEEDED',0,0,$false)
    'managed'=@('START_ONLY_PREFLIGHT_HOLD','NOT_NEEDED',0,0,$false)
    'reference-fail'=@('START_ONLY_PREFLIGHT_HOLD','NOT_NEEDED',0,0,$false)
    'event-disabled'=@('START_ONLY_INCOMPLETE','NOT_NEEDED',0,0,$true)
    'partial-start'=@('START_ONLY_OBSERVATION_HOLD','VERIFIED',1,1,$false)
    'query-fail'=@('START_ONLY_INCOMPLETE','VERIFIED',1,1,$true)
    'event-gap'=@('START_ONLY_INCOMPLETE','VERIFIED',1,1,$true)
    'stop-fail'=@('START_ONLY_INCOMPLETE','FAILED_OR_UNVERIFIED',1,1,$true)
    'drift'=@('START_ONLY_INCOMPLETE','FAILED_OR_UNVERIFIED',1,0,$true)
    'concurrent-start'=@('START_ONLY_PREFLIGHT_HOLD','NOT_NEEDED',1,0,$false)
    'restart'=@('START_ONLY_INCOMPLETE','FAILED_OR_UNVERIFIED',1,0,$true)
    'pack-fail'=@('START_ONLY_INCOMPLETE','VERIFIED',1,1,$true)
}[$Case]
if($null -eq $expected){throw 'UNKNOWN_FIXTURE'}
if($script:status.result -ne $expected[0] -or $script:status.rollback -ne $expected[1] -or $script:starts -ne $expected[2] -or $script:stops -ne $expected[3] -or $thrown -ne $expected[4]){throw ("FIXTURE_FAIL "+($script:status|ConvertTo-Json -Compress))}
if($Case -eq 'short' -and ($script:status.running_samples -lt 1 -or $script:status.stopped_samples -lt 1 -or $script:status.observed_s -lt 180)){throw 'SHORT_COVERAGE_FAIL'}
if($Case -eq 'healthy' -and ($script:status.observed_s -lt 180 -or -not $script:status.coverage_complete)){throw 'HEALTHY_COVERAGE_FAIL'}
if($script:status.owner_environment_acceptance){throw 'FALSE_ACCEPTANCE'}
if($Case -ne 'pack-fail'){
    $zip=$script:root+'.zip';$dest=$script:root+'-verify'
    $hash=((Get-Content ($zip+'.sha256') -Raw)-split '\s+')[0]
    if((Get-FileHash $zip -Algorithm SHA256).Hash.ToLowerInvariant() -ne $hash){throw 'ZIP_HASH_FAIL'}
    Expand-Archive $zip -DestinationPath $dest
    $saved=Get-Content (Join-Path $dest 'status.json') -Raw|ConvertFrom-Json
    if($saved.result -ne $expected[0] -or $saved.rollback -ne $expected[1]){throw 'ARCHIVED_RESULT_FAIL'}
    $manifest=@(Get-Content (Join-Path $dest 'manifest.sha256'))
    $members=@(Get-ChildItem $dest -File -Recurse|Where-Object Name -ne 'manifest.sha256')
    if($manifest.Count -ne $members.Count){throw 'MANIFEST_COUNT_FAIL'}
    foreach($line in $manifest){$p=$line -split '  ',2;if((Get-FileHash (Join-Path $dest $p[1]) -Algorithm SHA256).Hash.ToLowerInvariant() -ne $p[0]){throw 'MANIFEST_HASH_FAIL'}}
    Remove-Item $dest -Recurse -Force
}
Write-Host ("START_ONLY_FIXTURE_PASS="+$Case)
