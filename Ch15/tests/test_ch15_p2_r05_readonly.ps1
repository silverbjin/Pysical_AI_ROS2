$ErrorActionPreference='Stop'
. (Join-Path $PSScriptRoot '..\scripts\verify_ch15_p2_r05_readonly.ps1') -LibraryOnly
function Must($x,$message){if(-not $x){throw $message}}
function Rows($v){@(@{host='time.windows.com';count=$v.Count;values_s=$v;native_exit=0},@{host='time.cloudflare.com';count=$v.Count;values_s=$v;native_exit=0})}
Must (Test-R05Offsets (Rows @(0.02,-0.03,0.04,-0.05,0.06))) 'VALID_OFFSETS_REJECTED'
Must (-not (Test-R05Offsets (Rows @(-0.15,-0.15,0.15,0.15)))) 'SIGNED_MEDIAN_CANCELLATION'
Must (-not (Test-R05Offsets (Rows @(0.02,0.03,0.04)))) 'SHORTAGE'
Must (-not (Test-R05Offsets (Rows @(0.02,0.03,0.04,0.201)))) 'MAX'
Must (-not (Test-R05Offsets (Rows @(0.02,0.03,0.04,[double]::NaN)))) 'NAN'
$bad=Rows @(0.02,0.03,0.04,0.05);$bad[1].host=$bad[0].host
Must (-not (Test-R05Offsets $bad)) 'DUPLICATE_REF'
function Snap($peer,$tick){
    $root='HKEY_LOCAL_MACHINE\SYSTEM\CurrentControlSet\Services\W32Time'
    $rows=@(
        @{key=$root+'\Parameters';name='NtpServer';kind='String';value_json=('"'+$peer+'"')},
        @{key=$root+'\Config';name='LastKnownGoodTime';kind='QWord';value_json=[string]$tick},
        @{key=$root+'\Config\Status';name='LastGoodSampleInfo';kind='String';value_json=('"'+$tick+';'+$peer+'"')},
        @{key=$root+'\TimeProviders\NtpClient';name='SpecialPollTimeRemaining';kind='MultiString';value_json='["time.windows.com,ab"]'},
        @{key=$root+'\Config';name='MaxPollInterval';kind='DWord';value_json='15'}
    )
    @{state=@{state='Running';start=3;delayed=$null;type='NTP';ntp_enabled=1;peers=$peer};registry_json=(ConvertTo-Json -InputObject $rows -Compress -Depth 10);qc='manual';triggers=@('a','b');tasks_json='[]'}
}
$a=Snap 'time.windows.com,0x9' 100
$b=Snap 'time.windows.com,0x8' 200
# Cross-object-type comparison as on owner: parsed original PSCustomObject vs live hashtable.
$a=ConvertFrom-Json (ConvertTo-Json $a -Depth 10)
Must (@(Read-R05Rows $a).Count -eq 5) 'PARSED_ORIGINAL_ROW_COUNT'
Must (@(Read-R05Rows $b).Count -eq 5) 'LIVE_ROW_COUNT'
Must (Test-R05Static $a $b) 'SEMANTIC_MATCH_FAIL'
$b.registry_json=$b.registry_json.Replace('"15"','"14"')
Must (-not (Test-R05Static $a $b)) 'STATIC_DRIFT_ACCEPTED'
$b=Snap 'time.windows.com,0x8' 200;$b.triggers=@('a','c')
Must (-not (Test-R05Static $a $b)) 'TRIGGER_DRIFT'
$b=Snap 'time.windows.com,0x8' 200;$b.registry_json=$b.registry_json.Replace('"QWord"','"String"')
Must (-not (Test-R05Static $a $b)) 'RUNTIME_KIND_DRIFT'
$b=Snap 'time.windows.com,0x8' 200;$decoded=ConvertFrom-Json $b.registry_json;$r=@($decoded);$b.registry_json=ConvertTo-Json -InputObject ($r+@($r[0])) -Compress -Depth 10
Must (-not (Test-R05Static $a $b)) 'DUPLICATE_ROW'
$b=Snap 'time.windows.com,0x8' 200;$b.state.state='Stopped'
Must (-not (Test-R05Static $a $b)) 'SERVICE_STATE'
Write-Output 'P2_R05_READONLY_GATES_PASS; 14 checks; fixture only'
