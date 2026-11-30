param([string]$RunnerPath,[string]$FixturePath,[string]$OutDir,[switch]$ExpectLegacy)
$ErrorActionPreference='Stop'
. $RunnerPath -LibraryOnly -OutputRoot $OutDir
$script:root=$OutDir
New-Item -ItemType Directory -Force -Path $OutDir|Out-Null
$f=Get-Content -Raw $FixturePath|ConvertFrom-Json
$s=@{state='Stopped';start=3;delayed=$null;type='NTP';peers='time.windows.com,0x9';ntp_enabled=1}
$a=@{state=$s;triggers=@('a','b');qc='same';tasks_json='same';registry_json=(ConvertTo-Json -InputObject @($f.before) -Compress -Depth 16)}
$b=@{state=($s.Clone());triggers=@('a','b');qc='same';tasks_json='same';registry_json=(ConvertTo-Json -InputObject @($f.after) -Compress -Depth 16)}
$b.state.state='Running'
$script:current=$b;$script:stops=0;$script:status=@{start_exit=0;owned_service_pid=100;pre_restore_start_events=1;pre_restore_stop_events=0}
function Get-Management {return @{domain=$false;policy=$false;mdm_policy=$false;mdm_url=$false;enrollment=$false;identity=@{AzureAdJoined='NO';EnterpriseJoined='NO';DomainJoined='NO';WorkplaceJoined='NO'}}}
function Observe-Service {return @{state=$script:current.state.state;pid=100}}
function Get-State {return $script:current.state}
function Read-Snapshot($Phase){return $script:current}
function Invoke-OneStop {$script:stops++;$script:current.state.state='Stopped';return @{exit=0}}
if(-not $ExpectLegacy){
  $d=Compare-RegistryState $a.registry_json $b.registry_json $a.state.peers
  if($d.before_count -ne 53 -or $d.after_count -ne 53 -or $d.runtime_changes.Count -ne 2 -or -not $d.static_equal){throw ('REGISTRY_ROW_COUNT_OR_ALLOWLIST_FAIL '+($d|ConvertTo-Json -Depth 8 -Compress))}
}
Restore-Start $a
if($ExpectLegacy){
 if($script:status.rollback_error -ne 'EXTERNAL_CONFIG_CHANGE_NO_AUTOMATIC_STOP' -or $script:stops -ne 0){throw 'LEGACY_REPRODUCTION_FAILED'}
 Write-Host 'LEGACY_OWNER_ROLLBACK_RED_REPRODUCED'
}else{
 if($script:status.rollback -ne 'VERIFIED' -or $script:stops -ne 1){throw 'RUNTIME_RESTORE_FAILED'}
 Write-Host 'OWNER_RUNTIME_TRANSITION_PASS'
}

if(-not $ExpectLegacy){
 $cases=@('peer','task','unknown','kind','missing','duplicate','invalid-runtime')
 foreach($case in $cases){
   $r=@($f.after|ForEach-Object{$_|ConvertTo-Json -Depth 16 -Compress|ConvertFrom-Json})
   $bad=@{state=$s.Clone();triggers=@('a','b');qc='same';tasks_json='same';registry_json=''}
   $bad.state.state='Running'
   switch($case){
     'peer' {($r|Where-Object name -eq 'NtpServer').value_json='"time.windows.com,0x8"'}
     'task' {$bad.tasks_json='other'}
     'unknown' {($r|Where-Object name -eq 'SpecialPollInterval').value_json='1'}
     'kind' {($r|Where-Object name -eq 'LastKnownGoodTime').kind='String'}
     'missing' {$r=@($r|Where-Object name -ne 'LastGoodSampleInfo')}
     'duplicate' {$r+=@($r[0])}
     'invalid-runtime' {($r|Where-Object name -eq 'LastGoodSampleInfo').value_json='"2000001;other.example,0x9"'}
   }
   $bad.registry_json=ConvertTo-Json -InputObject $r -Depth 16 -Compress
   if($case -eq 'peer' -and ($r|Where-Object name -eq 'NtpServer').value_json -cne '"time.windows.com,0x8"'){throw 'PEER_FIXTURE_NOT_MUTATED'}
   $d=Compare-RegistryState $a.registry_json $bad.registry_json $a.state.peers
   if($case -ne 'task' -and $d.valid -and $d.static_equal){throw ('FALSE_STATIC_EQUAL_'+$case+' '+($d|ConvertTo-Json -Depth 8 -Compress))}
   $script:current=$bad;$script:stops=0;$script:status=@{start_exit=0;owned_service_pid=100;pre_restore_start_events=1;pre_restore_stop_events=0}
   Restore-Start $a
   if($script:stops -ne 0 -or $script:status.rollback -eq 'VERIFIED'){throw "FALSE_RESTORE_$case"}
   Write-Host "STATIC_CHANGE_BLOCKED=$case"
 }
}
