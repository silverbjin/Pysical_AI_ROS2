param([string]$RunnerPath,[string]$Case,[string]$FixtureRoot)
$ErrorActionPreference='Stop'
. $RunnerPath -LibraryOnly -OutputRoot $FixtureRoot
$script:root=$FixtureRoot
New-Item -ItemType Directory -Path $script:root |Out-Null
$fixture=Get-Content -Raw (Join-Path $PSScriptRoot 'fixtures/r10_owner_state_transition.json')|ConvertFrom-Json
$script:case=$Case;$script:clock=100.;$script:state='Stopped';$script:filter='';$script:active=$false;$script:starts=0;$script:stops=0;$script:resyncs=0;$script:removes=0;$script:capstops=0;$script:foreign=$false
if($Case -eq 'busy'){$script:active=$true;$script:foreign=$true}
if($Case -eq 'foreign-filter'){$script:filter='ForeignFilter'}
if($Case -eq 'already-running'){$script:state='Running'}
function Get-State{return @{state=$script:state;start=3;delayed=$null;type='NTP';peers='time.windows.com,0x9';ntp_enabled=1}}
function Write-Backup($Original){Save-Json 'before-state.json' $Original;Set-Content (Join-Path $script:root 'manual-rollback.txt') 'fixture'}
function Read-Snapshot($Phase){
    $s=@{state=(Get-State);triggers=@('2:1:4f27f2de-14e2-430b-a549-7cd48cbc8245:0','2:2:cc4ba62a-162e-4648-847a-b6bdf993e335:0');registry_json=(ConvertTo-Json -InputObject @($fixture.before) -Compress -Depth 16);qc='fixed';tasks_json='fixed'}
    if($script:case -in @('healthy','owner-runtime','empty-pcap') -and $script:resyncs){$s.registry_json=ConvertTo-Json -InputObject @($fixture.after) -Compress -Depth 16}
    if($script:case -eq 'config-drift' -and $script:starts){$s.tasks_json='different'}
    Save-Json ($Phase+'-snapshot.json') $s;return $s
}
function Get-Management{return @{domain=($script:case -eq 'managed');policy=$false;mdm_policy=$false;mdm_url=$false;enrollment=$false;identity=@{AzureAdJoined='NO';EnterpriseJoined='NO';DomainJoined='NO';WorkplaceJoined='NO'}}}
function Measure-Refs($Phase){return @(@{reachable=$true;count=5;median_s=.52;max_abs_s=.53},@{reachable=$true;count=5;median_s=.52;max_abs_s=.53})}
function Resolve-DnsName{return @{Name='time.windows.com';Type='A';IPAddress='192.0.2.1'}}
function Get-NetIPAddress{return @{IPAddress='192.0.2.2';InterfaceIndex=1;AddressFamily='IPv4'}}
function Event-Head($Phase){return @{record_id=100;oldest_record=1;qpc_s=$script:clock}}
function Read-NewEvents($Phase,$Base){
    $rows=@(@{id=257;record=101})
    if($script:case -eq 'external-restart'){$rows+=@{id=257;record=102}}
    $r=@{count=$rows.Count;events=$rows};Save-Json ($Phase+'-events.json') $r;return $r
}
function System-Head($Phase){return @{record_id=100}}
function System-New($Phase,$Base){Save-Json ($Phase+'-system-events.json') @{count=0;events=@()}}
function Now-Qpc{return $script:clock}
function Wait-Qpc($Seconds){$script:clock+=$Seconds;if($script:case -eq 'natural-stop' -and $script:resyncs -and $script:clock -ge 110){$script:state='Stopped'}}
function Observe-Service{return @{state=$script:state;pid=100;pid_socket_count=2;udp123=@()}}
function Read-Sync($Phase){
    $healthy=($script:case -in @('healthy','owner-runtime','empty-pcap') -and $script:resyncs -eq 1)
    return @{source='time.windows.com,0x9';source_exit=0;status_exit=0;sync=@{healthy=$healthy;age_s=1;last_sync_text=$(if($healthy){'new'}else{'old'})}}
}
function Native($Exe,$ArgList,$Seconds,$Name){
    $a=$ArgList -join ' '
    $exit=0;$out=''
    if($Exe -eq 'pktmon.exe'){
        switch -Regex ($a) {
            '^status$' {if($script:active){$out=if($script:foreign){'Logger: foreign.etl'}else{"Log file: $script:etl"}}else{$out="Packet Monitor is not running."};break}
            '^filter list$' {if($script:filter){$out="Packet Filters:"+[Environment]::NewLine+"# Name Protocol Port"+[Environment]::NewLine+"- ---- -------- ----"+[Environment]::NewLine+"1 $script:filter UDP 123";if($script:case -eq 'filter-drift' -and $script:resyncs){$out+=[Environment]::NewLine+'2 External UDP 456'}}else{$out="Packet Filters:"+[Environment]::NewLine+"    None"};break}
            '^filter add ' {if($script:filter -or $script:active -or $a -notmatch ' -t UDP -p 123$'){throw 'UNSAFE_FILTER_ADD'};$script:filter=$ArgList[2];if($script:case -eq 'filter-partial'){$exit=1};break}
            '^start ' {if($script:active -or -not $script:filter -or $a -notmatch '--pkt-size 128' -or $a -notmatch '--file-size 16'){throw 'UNSAFE_CAPTURE_START'};$script:active=$true;[IO.File]::WriteAllBytes($script:etl,[byte[]](1,2,3));if($script:case -eq 'capture-partial'){$exit=1};break}
            '^counters
            '^stop$' {if($script:foreign){throw 'FOREIGN_STOP_FORBIDDEN'};$script:capstops++;if($script:case -eq 'capture-stop-fail'){$exit=1}else{$script:active=$false;$out='Log file: (No events lost)'};break}
            '^filter remove$' {if($script:active -or $script:filter -notlike 'Ch15Ntp*'){throw 'FOREIGN_REMOVE_FORBIDDEN'};$script:removes++;$script:filter='';break}
            '^etl2pcap ' {if($script:case -eq 'convert-fail'){$exit=1}else{# Structural synthetic fixture, not native traffic.
                [byte[]]$sh=@(10,13,13,10,28,0,0,0,77,60,43,26,1,0,0,0,255,255,255,255,255,255,255,255,28,0,0,0)
                [byte[]]$idb=@(1,0,0,0,20,0,0,0,1,0,0,0,128,0,0,0,20,0,0,0)
                [byte[]]$epb=@(6,0,0,0,36,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,4,0,0,0,4,0,0,0,0,0,0,0,36,0,0,0)
                [byte[]]$packet=$sh+$idb
                if($script:case -ne 'empty-pcap'){$packet+=$epb}
                [IO.File]::WriteAllBytes($script:pcap,$packet)};break}
            default {throw "UNEXPECTED_PKT $a"}
        }
    }elseif($Exe -eq 'sc.exe' -and $a -ceq 'start W32Time'){
        if(-not $script:active){throw 'CAPTURE_MUST_PRECEDE_START'}
        $script:starts++;$script:state='Running';if($script:case -eq 'start-race'){$exit=1056}
    }elseif($Exe -eq 'sc.exe' -and $a -ceq 'stop W32Time'){
        $script:stops++;if($script:case -eq 'restore-fail'){$exit=1}else{$script:state='Stopped'}
    }elseif($Exe -eq 'w32tm.exe' -and $a -ceq '/resync /rediscover'){
        if(-not $script:active -or $script:state -ne 'Running'){throw 'RESYNC_WITHOUT_CAPTURE_OR_SERVICE'}
        $script:resyncs++;if($script:case -eq 'resync-nonzero'){$exit=1}
    }elseif($Exe -eq 'w32tm.exe' -and $a -eq '/query /peers'){}
    else{throw "UNEXPECTED_NATIVE $Exe $a"}
    if($Exe -eq 'pktmon.exe' -and $a -eq 'status' -and $script:case -eq 'foreign-session-after-start' -and $script:resyncs){
        $script:foreign=$true;$out='Log file: foreign.etl'
    }
    $r=@{exit=$exit;stdout=$out;stderr=''};Save-Json ($Name+'.json') $r;return $r
}
if($Case -eq 'pack-fail'){function Pack{throw 'FIXTURE_PACK_FAILURE'}}
$thrown=$false
try{Run-TraceExperiment}catch{$thrown=$true;Write-Host ('FIXTURE_CAUGHT='+$_.Exception.Message)}
# result, restoration, capture cleanup, start, resync, stop, remove, thrown
$exp=@{
 'owner-runtime'=@('NTP_TRACE_OBSERVED_REVIEW_REQUIRED','VERIFIED','VERIFIED',1,1,1,1,$false)
 'empty-pcap'=@('NTP_TRACE_OBSERVATION_HOLD','VERIFIED','VERIFIED',1,1,1,1,$false)
 'healthy'=@('NTP_TRACE_OBSERVED_REVIEW_REQUIRED','VERIFIED','VERIFIED',1,1,1,1,$false)
 'unsynced'=@('NTP_TRACE_OBSERVED_REVIEW_REQUIRED','VERIFIED','VERIFIED',1,1,1,1,$false)
 'resync-nonzero'=@('NTP_TRACE_OBSERVED_REVIEW_REQUIRED','VERIFIED','VERIFIED',1,1,1,1,$false)
 'natural-stop'=@('NTP_TRACE_OBSERVED_REVIEW_REQUIRED','VERIFIED','VERIFIED',1,1,0,1,$false)
 'busy'=@('NTP_TRACE_PREFLIGHT_HOLD','NOT_NEEDED','NOT_NEEDED',0,0,0,0,$false)
 'foreign-filter'=@('NTP_TRACE_PREFLIGHT_HOLD','NOT_NEEDED','NOT_NEEDED',0,0,0,0,$false)
 'already-running'=@('NTP_TRACE_PREFLIGHT_HOLD','NOT_NEEDED','NOT_NEEDED',0,0,0,0,$false)
 'managed'=@('NTP_TRACE_PREFLIGHT_HOLD','NOT_NEEDED','NOT_NEEDED',0,0,0,0,$false)
 'filter-partial'=@('NTP_TRACE_INCOMPLETE','NOT_NEEDED','VERIFIED',0,0,0,1,$true)
 'capture-partial'=@('NTP_TRACE_INCOMPLETE','NOT_NEEDED','VERIFIED',0,0,0,1,$true)
 'start-race'=@('NTP_TRACE_PREFLIGHT_HOLD','NOT_NEEDED','VERIFIED',1,0,0,1,$false)
 'capture-stop-fail'=@('NTP_TRACE_INCOMPLETE','VERIFIED','FAILED_OR_UNVERIFIED',1,1,1,0,$true)
 'filter-drift'=@('NTP_TRACE_INCOMPLETE','VERIFIED','FAILED_OR_UNVERIFIED',1,1,1,0,$true)
 'foreign-session-after-start'=@('NTP_TRACE_INCOMPLETE','VERIFIED','FAILED_OR_UNVERIFIED',1,1,1,0,$true)
 'restore-fail'=@('NTP_TRACE_INCOMPLETE','FAILED_OR_UNVERIFIED','VERIFIED',1,1,1,1,$true)
 'config-drift'=@('NTP_TRACE_INCOMPLETE','FAILED_OR_UNVERIFIED','VERIFIED',1,1,0,1,$true)
 'external-restart'=@('NTP_TRACE_INCOMPLETE','FAILED_OR_UNVERIFIED','VERIFIED',1,1,0,1,$true)
 'convert-fail'=@('NTP_TRACE_INCOMPLETE','VERIFIED','VERIFIED',1,1,1,1,$true)
 'pack-fail'=@('NTP_TRACE_INCOMPLETE','VERIFIED','VERIFIED',1,1,1,1,$true)
}[$Case]
$actual=@($script:status.result,$script:status.rollback,$script:status.capture_cleanup,$script:starts,$script:resyncs,$script:stops,$script:removes,$thrown)
if(($actual -join '|') -cne ($exp -join '|')){throw ("FIXTURE_FAIL $Case actual="+($actual -join '|')+" expected="+($exp -join '|')+" status="+($script:status|ConvertTo-Json -Compress))}
if($script:status.owner_environment_acceptance){throw 'FALSE_ACCEPTANCE'}
if($Case -eq 'filter-drift' -and ($script:active -or $script:capstops -ne 1 -or -not $script:status.capture_stopped_by_runner)){throw 'OWN_CAPTURE_LEFT_ACTIVE'}
if($Case -eq 'foreign-session-after-start' -and (-not $script:active -or $script:capstops -ne 0)){throw 'FOREIGN_CAPTURE_STOPPED'}
if($Case -in @('healthy','unsynced','resync-nonzero','natural-stop','start-race','capture-partial','restore-fail','config-drift','external-restart','convert-fail','pack-fail') -and ($script:active -or $script:filter)){throw 'CAPTURE_RESIDUAL'}
if($Case -eq 'empty-pcap' -and $script:status.packet_analysis -ne 'COUNTERS_NONZERO_PCAP_EMPTY_FAIL'){throw 'EMPTY_PCAP_FALSE_PASS'}
if($Case -eq 'healthy' -and -not $script:status.fresh_sync_candidate){throw 'FRESH_CANDIDATE_MISSING'}
if($Case -eq 'unsynced' -and $script:status.internal_sync_healthy){throw 'FALSE_SYNC'}
if($Case -ne 'pack-fail'){
    $zip=$script:root+'.zip';$dest=$script:root+'-verify'
    if((Get-FileHash $zip -Algorithm SHA256).Hash.ToLowerInvariant() -ne ((Get-Content ($zip+'.sha256') -Raw)-split '\s+')[0]){throw 'ZIP_HASH_FAIL'}
    Expand-Archive $zip -DestinationPath $dest
    $saved=Get-Content (Join-Path $dest 'status.json') -Raw|ConvertFrom-Json
    if($saved.result -ne $exp[0] -or $saved.rollback -ne $exp[1] -or $saved.capture_cleanup -ne $exp[2]){throw 'ARCHIVED_RESULT_FAIL'}
    $manifest=@(Get-Content (Join-Path $dest 'manifest.sha256'))
    if($manifest.Count -ne @(Get-ChildItem $dest -File -Recurse|Where-Object Name -ne 'manifest.sha256').Count){throw 'MANIFEST_COUNT_FAIL'}
    foreach($line in $manifest){$p=$line -split '  ',2;if((Get-FileHash (Join-Path $dest $p[1]) -Algorithm SHA256).Hash.ToLowerInvariant() -ne $p[0]){throw 'MANIFEST_HASH_FAIL'}}
    Remove-Item $dest -Recurse -Force
}
Write-Host "NTP_TRACE_FIXTURE_PASS=$Case"
 {$out='14 NIC Upper Rx 1 110 | Tx 1 108';break}
            '^stop$' {if($script:foreign){throw 'FOREIGN_STOP_FORBIDDEN'};$script:capstops++;if($script:case -eq 'capture-stop-fail'){$exit=1}else{$script:active=$false;$out='Log file: (No events lost)'};break}
            '^filter remove$' {if($script:active -or $script:filter -notlike 'Ch15Ntp*'){throw 'FOREIGN_REMOVE_FORBIDDEN'};$script:removes++;$script:filter='';break}
            '^etl2pcap ' {if($script:case -eq 'convert-fail'){$exit=1}else{[IO.File]::WriteAllBytes($script:pcap,[byte[]](1,2,3))};break}
            default {throw "UNEXPECTED_PKT $a"}
        }
    }elseif($Exe -eq 'sc.exe' -and $a -ceq 'start W32Time'){
        if(-not $script:active){throw 'CAPTURE_MUST_PRECEDE_START'}
        $script:starts++;$script:state='Running';if($script:case -eq 'start-race'){$exit=1056}
    }elseif($Exe -eq 'sc.exe' -and $a -ceq 'stop W32Time'){
        $script:stops++;if($script:case -eq 'restore-fail'){$exit=1}else{$script:state='Stopped'}
    }elseif($Exe -eq 'w32tm.exe' -and $a -ceq '/resync /rediscover'){
        if(-not $script:active -or $script:state -ne 'Running'){throw 'RESYNC_WITHOUT_CAPTURE_OR_SERVICE'}
        $script:resyncs++;if($script:case -eq 'resync-nonzero'){$exit=1}
    }elseif($Exe -eq 'w32tm.exe' -and $a -eq '/query /peers'){}
    else{throw "UNEXPECTED_NATIVE $Exe $a"}
    if($Exe -eq 'pktmon.exe' -and $a -eq 'status' -and $script:case -eq 'foreign-session-after-start' -and $script:resyncs){
        $script:foreign=$true;$out='Log file: foreign.etl'
    }
    $r=@{exit=$exit;stdout=$out;stderr=''};Save-Json ($Name+'.json') $r;return $r
}
if($Case -eq 'pack-fail'){function Pack{throw 'FIXTURE_PACK_FAILURE'}}
$thrown=$false
try{Run-TraceExperiment}catch{$thrown=$true;Write-Host ('FIXTURE_CAUGHT='+$_.Exception.Message)}
# result, restoration, capture cleanup, start, resync, stop, remove, thrown
$exp=@{
 'healthy'=@('NTP_TRACE_OBSERVED_REVIEW_REQUIRED','VERIFIED','VERIFIED',1,1,1,1,$false)
 'unsynced'=@('NTP_TRACE_OBSERVED_REVIEW_REQUIRED','VERIFIED','VERIFIED',1,1,1,1,$false)
 'resync-nonzero'=@('NTP_TRACE_OBSERVED_REVIEW_REQUIRED','VERIFIED','VERIFIED',1,1,1,1,$false)
 'natural-stop'=@('NTP_TRACE_OBSERVED_REVIEW_REQUIRED','VERIFIED','VERIFIED',1,1,0,1,$false)
 'busy'=@('NTP_TRACE_PREFLIGHT_HOLD','NOT_NEEDED','NOT_NEEDED',0,0,0,0,$false)
 'foreign-filter'=@('NTP_TRACE_PREFLIGHT_HOLD','NOT_NEEDED','NOT_NEEDED',0,0,0,0,$false)
 'already-running'=@('NTP_TRACE_PREFLIGHT_HOLD','NOT_NEEDED','NOT_NEEDED',0,0,0,0,$false)
 'managed'=@('NTP_TRACE_PREFLIGHT_HOLD','NOT_NEEDED','NOT_NEEDED',0,0,0,0,$false)
 'filter-partial'=@('NTP_TRACE_INCOMPLETE','NOT_NEEDED','VERIFIED',0,0,0,1,$true)
 'capture-partial'=@('NTP_TRACE_INCOMPLETE','NOT_NEEDED','VERIFIED',0,0,0,1,$true)
 'start-race'=@('NTP_TRACE_PREFLIGHT_HOLD','NOT_NEEDED','VERIFIED',1,0,0,1,$false)
 'capture-stop-fail'=@('NTP_TRACE_INCOMPLETE','VERIFIED','FAILED_OR_UNVERIFIED',1,1,1,0,$true)
 'filter-drift'=@('NTP_TRACE_INCOMPLETE','VERIFIED','FAILED_OR_UNVERIFIED',1,1,1,0,$true)
 'foreign-session-after-start'=@('NTP_TRACE_INCOMPLETE','VERIFIED','FAILED_OR_UNVERIFIED',1,1,1,0,$true)
 'restore-fail'=@('NTP_TRACE_INCOMPLETE','FAILED_OR_UNVERIFIED','VERIFIED',1,1,1,1,$true)
 'config-drift'=@('NTP_TRACE_INCOMPLETE','FAILED_OR_UNVERIFIED','VERIFIED',1,1,0,1,$true)
 'external-restart'=@('NTP_TRACE_INCOMPLETE','FAILED_OR_UNVERIFIED','VERIFIED',1,1,0,1,$true)
 'convert-fail'=@('NTP_TRACE_INCOMPLETE','VERIFIED','VERIFIED',1,1,1,1,$true)
 'pack-fail'=@('NTP_TRACE_INCOMPLETE','VERIFIED','VERIFIED',1,1,1,1,$true)
}[$Case]
$actual=@($script:status.result,$script:status.rollback,$script:status.capture_cleanup,$script:starts,$script:resyncs,$script:stops,$script:removes,$thrown)
if(($actual -join '|') -cne ($exp -join '|')){throw ("FIXTURE_FAIL $Case actual="+($actual -join '|')+" expected="+($exp -join '|')+" status="+($script:status|ConvertTo-Json -Compress))}
if($script:status.owner_environment_acceptance){throw 'FALSE_ACCEPTANCE'}
if($Case -eq 'filter-drift' -and ($script:active -or $script:capstops -ne 1 -or -not $script:status.capture_stopped_by_runner)){throw 'OWN_CAPTURE_LEFT_ACTIVE'}
if($Case -eq 'foreign-session-after-start' -and (-not $script:active -or $script:capstops -ne 0)){throw 'FOREIGN_CAPTURE_STOPPED'}
if($Case -in @('healthy','unsynced','resync-nonzero','natural-stop','start-race','capture-partial','restore-fail','config-drift','external-restart','convert-fail','pack-fail') -and ($script:active -or $script:filter)){throw 'CAPTURE_RESIDUAL'}
if($Case -eq 'healthy' -and -not $script:status.fresh_sync_candidate){throw 'FRESH_CANDIDATE_MISSING'}
if($Case -eq 'unsynced' -and $script:status.internal_sync_healthy){throw 'FALSE_SYNC'}
if($Case -ne 'pack-fail'){
    $zip=$script:root+'.zip';$dest=$script:root+'-verify'
    if((Get-FileHash $zip -Algorithm SHA256).Hash.ToLowerInvariant() -ne ((Get-Content ($zip+'.sha256') -Raw)-split '\s+')[0]){throw 'ZIP_HASH_FAIL'}
    Expand-Archive $zip -DestinationPath $dest
    $saved=Get-Content (Join-Path $dest 'status.json') -Raw|ConvertFrom-Json
    if($saved.result -ne $exp[0] -or $saved.rollback -ne $exp[1] -or $saved.capture_cleanup -ne $exp[2]){throw 'ARCHIVED_RESULT_FAIL'}
    $manifest=@(Get-Content (Join-Path $dest 'manifest.sha256'))
    if($manifest.Count -ne @(Get-ChildItem $dest -File -Recurse|Where-Object Name -ne 'manifest.sha256').Count){throw 'MANIFEST_COUNT_FAIL'}
    foreach($line in $manifest){$p=$line -split '  ',2;if((Get-FileHash (Join-Path $dest $p[1]) -Algorithm SHA256).Hash.ToLowerInvariant() -ne $p[0]){throw 'MANIFEST_HASH_FAIL'}}
    Remove-Item $dest -Recurse -Force
}
Write-Host "NTP_TRACE_FIXTURE_PASS=$Case"
