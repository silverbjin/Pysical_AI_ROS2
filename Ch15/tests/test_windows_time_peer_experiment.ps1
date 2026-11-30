param([string]$RunnerPath,[string]$Case,[string]$FixtureRoot)
$ErrorActionPreference='Stop'
. $RunnerPath -LibraryOnly
$script:root=$FixtureRoot;New-Item -ItemType Directory -Path $script:root|Out-Null
$script:case=$Case;$script:clock=100.;$script:peer=$script:oldPeer;$script:updates=0;$script:resyncs=0;$script:restores=0;$script:active=$false;$script:drift=$false
$fixture=Get-Content -Raw (Join-Path $PSScriptRoot 'fixtures/r10_owner_state_transition.json')|ConvertFrom-Json
function Peer-Profile{return ($Case -ne 'profile')}
function Get-State{return @{state=$(if($Case -eq 'stopped'){'Stopped'}else{'Running'});start=3;delayed=$null;type='NTP';peers=$script:peer;ntp_enabled=1}}
function Write-Backup($Original){Save-Json 'before-state.json' $Original}
function Read-Snapshot($Phase){
    $rows=@($fixture.before|ForEach-Object{$_|ConvertTo-Json -Compress|ConvertFrom-Json})
    ($rows|Where-Object name -eq 'NtpServer').value_json=ConvertTo-Json -InputObject $script:peer -Compress
    if($script:resyncs){
        ($rows|Where-Object name -eq 'LastKnownGoodTime').value_json='2000000'
        ($rows|Where-Object name -eq 'LastGoodSampleInfo').value_json='"2000001;time.cloudflare.com,0x9"'
    }
    if($script:updates){
        ($rows|Where-Object name -eq 'SpecialPollTimeRemaining').value_json='["time.cloudflare.com,802d666","","","","","","","","","","",""]'
    }
    if($Case -eq 'bad-poll' -and $script:updates){($rows|Where-Object name -eq 'SpecialPollTimeRemaining').value_json='["foreign.example,123"]'}
    if($script:drift){($rows|Where-Object name -eq 'SpecialPollInterval').value_json='1'}
    $s=@{state=(Get-State);triggers=@('2:1:4f27f2de-14e2-430b-a549-7cd48cbc8245:0','2:2:cc4ba62a-162e-4648-847a-b6bdf993e335:0');registry_json=(ConvertTo-Json -InputObject $rows -Depth 16 -Compress);qc='fixed';tasks_json='fixed'}
    Save-Json ($Phase+'-snapshot.json') $s;return $s
}
function Get-Management{return @{domain=($Case -eq 'managed');policy=$false;mdm_policy=$false;mdm_url=$false;enrollment=$false;identity=@{AzureAdJoined='NO';EnterpriseJoined='NO';DomainJoined='NO';WorkplaceJoined='NO'}}}
function Observe-Service{return @{state=(Get-State).state;pid=100;pid_socket_count=2}}
function Peer-Effective($Phase,$Expected){return ($script:peer -ceq $Expected -and -not ($Case -eq 'effective-fail' -and $Expected -eq $script:newPeer))}
function Pkt-Idle($Phase){return ($Case -ne 'busy')}
function Measure-Refs($Phase){
    $v=if($Case -eq 'offset-fail' -and $Phase -like 'candidate*'){.37}else{.01}
    $count=if($Case -eq 'reference-fail'){3}else{5}
    $rows=@(foreach($h in @('time.windows.com','time.cloudflare.com')){@{host=$h;count=$count;values_s=@(1..$count|ForEach-Object{$v});median_s=$v;max_abs_s=$v;exit=0;reachable=($count -ge 4)}})
    Save-Json ($Phase+'-offsets.json') $rows;return $rows
}
function Resolve-DnsName{return @{Name='time.cloudflare.com';Type='A';IPAddress='192.0.2.1'}}
function Get-NetIPAddress{return @{IPAddress='192.0.2.2';InterfaceIndex=1;AddressFamily='IPv4'}}
function Event-Head($Phase){return @{record_id=100;oldest_record=1}}
function System-Head($Phase){return @{record_id=100}}
function Read-NewEvents($Phase,$Base){if($Case -eq 'post-restore-restart' -and $Phase -eq 'post-restore'){return @{events=@(@{id=257})}};return @{events=@()}}
function System-New($Phase,$Base){}
function Now-Qpc{return $script:clock}
function Wait-Qpc($Seconds){$script:clock+=$Seconds}
function Read-Sync($Phase){
    $ok=($script:resyncs -eq 1 -and $Case -ne 'unsynced')
    return @{source=$script:peer;source_exit=0;status_exit=0;sync=@{healthy=$ok;age_s=1;last_sync_text=$(if($ok){'new'}else{'old'})}}
}
function Begin-Capture{$script:active=$true;$script:filterAttempted=$true;$script:captureAttempted=$true;$script:status.capture_started=$true;$script:etl=Join-Path $script:root 'ntp.etl';[IO.File]::WriteAllBytes($script:etl,[byte[]](1,2,3))}
function Confirm-Capture($Phase){if(-not $script:active){throw 'CAPTURE_INACTIVE'}}
function End-Capture{
    if($Case -eq 'capture-fail'){$script:status.capture_cleanup='FAILED_OR_UNVERIFIED';return}
    $script:active=$false;$script:status.capture_cleanup='VERIFIED';$script:status.capture_no_events_lost_explicit=$true
}
function Convert-Capture{$script:status.packet_analysis=if($Case -eq 'empty-pcap'){'COUNTERS_NONZERO_PCAP_EMPTY_FAIL'}else{'PACKET_BLOCKS_PRESENT_OFFLINE_REVIEW_REQUIRED'}}
function Pkt($Name,$ArgList,$Timeout){Set-Content (Join-Path $script:root 'ntp.txt') 'synthetic';return @{exit=0;stdout='fixture'}}
function Native($Exe,$ArgList,$Seconds,$Name){
    $a=$ArgList -join ' ';$exit=0
    if($Exe -ne 'w32tm.exe'){throw 'UNEXPECTED_MUTATION'}
    if($a -ceq '/config /manualpeerlist:time.cloudflare.com,0x9 /update'){
        if(-not $script:active){throw 'NO_CAPTURE_BEFORE_UPDATE'}
        $script:updates++;$script:peer=$script:newPeer
        if($Case -eq 'partial-update'){$exit=1}
    }elseif($a -ceq '/config /manualpeerlist:time.windows.com,0x9 /update'){
        $script:restores++;if($Case -eq 'restore-fail'){$exit=1}else{$script:peer=$script:oldPeer}
    }elseif($a -ceq '/resync /rediscover'){
        $script:resyncs++;if($Case -eq 'foreign-peer'){$script:peer='other.example,0x9'}
        if($Case -eq 'static-drift'){$script:drift=$true}
        if($Case -eq 'resync-nonzero'){$exit=1}
    }else{throw "UNEXPECTED_NATIVE $a"}
    $r=@{exit=$exit;stdout='fixture';stderr=''};Save-Json ($Name+'.json') $r;return $r
}
$ko=[regex]::Unescape('\ub85c\uceec')
if(-not (Peer-EffectiveText "NtpServer: time.windows.com,0x9 ($ko)" $script:oldPeer) -or -not (Peer-EffectiveText 'NtpServer: time.cloudflare.com,0x9 (Local)' $script:newPeer) -or (Peer-EffectiveText 'NtpServer: time.windows.com,0x9 (Policy)' $script:oldPeer) -or (Peer-EffectiveText (@('NtpServer: time.windows.com,0x9 (Local)','NtpServer: time.cloudflare.com,0x9 (Local)') -join [Environment]::NewLine) $script:oldPeer)){throw 'EFFECTIVE_CONFIG_LOCALE_FIXTURE'}
$thrown=$false
try{Run-PeerExperiment}catch{$thrown=$true;Write-Host $_.Exception.Message}
$expected=@{
 'healthy'=@('PEER_CANDIDATE_OFFLINE_REVIEW_REQUIRED','VERIFIED',1,1,1,$false)
 'unsynced'=@('PEER_OBSERVATION_HOLD','VERIFIED',1,1,1,$false)
 'offset-fail'=@('PEER_OBSERVATION_HOLD','VERIFIED',1,1,1,$false)
 'empty-pcap'=@('PEER_OBSERVATION_HOLD','VERIFIED',1,1,1,$false)
 'resync-nonzero'=@('PEER_OBSERVATION_HOLD','VERIFIED',1,1,1,$false)
 'profile'=@('PEER_PREFLIGHT_HOLD','NOT_NEEDED',0,0,0,$false)
 'stopped'=@('PEER_PREFLIGHT_HOLD','NOT_NEEDED',0,0,0,$false)
 'managed'=@('PEER_PREFLIGHT_HOLD','NOT_NEEDED',0,0,0,$false)
 'busy'=@('PEER_PREFLIGHT_HOLD','NOT_NEEDED',0,0,0,$false)
 'reference-fail'=@('PEER_PREFLIGHT_HOLD','NOT_NEEDED',0,0,0,$false)
 'partial-update'=@('PEER_INCOMPLETE','VERIFIED',1,0,1,$true)
 'effective-fail'=@('PEER_INCOMPLETE','VERIFIED',1,0,1,$true)
 'capture-fail'=@('PEER_INCOMPLETE','VERIFIED',1,1,1,$true)
 'restore-fail'=@('PEER_INCOMPLETE','FAILED_OR_UNVERIFIED',1,1,1,$true)
 'foreign-peer'=@('PEER_INCOMPLETE','FAILED_OR_UNVERIFIED',1,1,0,$true)
 'bad-poll'=@('PEER_INCOMPLETE','FAILED_OR_UNVERIFIED',1,0,1,$true)
 'post-restore-restart'=@('PEER_INCOMPLETE','FAILED_OR_UNVERIFIED',1,1,1,$true)
 'static-drift'=@('PEER_INCOMPLETE','FAILED_OR_UNVERIFIED',1,1,1,$true)
}[$Case]
$actual=@($script:status.result,$script:status.rollback,$script:updates,$script:resyncs,$script:restores,$thrown)
if(($actual -join '|') -cne ($expected -join '|')){throw ('FIXTURE_FAIL '+$Case+' '+($actual -join '|')+' expected '+($expected -join '|')+' '+($script:status|ConvertTo-Json -Compress))}
if($script:status.owner_environment_acceptance -or $script:status.start_attempts -ne 0 -or $script:status.stop_attempts -ne 0){throw 'FALSE_ACCEPTANCE_OR_LIFECYCLE_MUTATION'}
if($script:status.rollback -eq 'VERIFIED' -and $script:peer -cne $script:oldPeer){throw 'FALSE_ROLLBACK'}
$zip=$script:root+'.zip';$dest=$script:root+'-verify'
if((Get-FileHash $zip -Algorithm SHA256).Hash.ToLowerInvariant() -cne ((Get-Content ($zip+'.sha256') -Raw)-split '\s+')[0]){throw 'ZIP_HASH'}
Expand-Archive $zip -DestinationPath $dest
$manifest=@(Get-Content (Join-Path $dest 'manifest.sha256'))
if($manifest.Count -ne @(Get-ChildItem $dest -File -Recurse|Where-Object Name -ne 'manifest.sha256').Count){throw 'MANIFEST_COUNT'}
foreach($line in $manifest){$parts=$line -split '  ',2;if((Get-FileHash (Join-Path $dest $parts[1]) -Algorithm SHA256).Hash.ToLowerInvariant() -cne $parts[0]){throw 'MANIFEST_HASH'}}
Remove-Item $dest -Recurse -Force
Write-Host "PEER_FIXTURE_PASS=$Case"
