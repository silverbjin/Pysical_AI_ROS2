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
$script:current=$b;$script:stops=0;$script:status=@{}
function Get-State {return $script:current.state}
function Read-Snapshot($Phase){return $script:current}
function Invoke-OneStop {$script:stops++;$script:current.state.state='Stopped';return @{exit=0}}
Restore-Start $a
if($ExpectLegacy){
 if($script:status.rollback_error -ne 'EXTERNAL_CONFIG_CHANGE_NO_AUTOMATIC_STOP' -or $script:stops -ne 0){throw 'LEGACY_REPRODUCTION_FAILED'}
 Write-Host 'LEGACY_OWNER_ROLLBACK_RED_REPRODUCED'
}else{
 if($script:status.rollback -ne 'VERIFIED' -or $script:stops -ne 1){throw 'RUNTIME_RESTORE_FAILED'}
 Write-Host 'OWNER_RUNTIME_TRANSITION_PASS'
}
