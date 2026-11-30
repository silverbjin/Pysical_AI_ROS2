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
# R05 acceptance is independent of external offset/coverage; prior metric remains diagnostic.
foreach($refs in @((Rows @(0.25,0.35,0.45,0.55)),(Rows @(0.12,0.13)),@())){
    $decision=New-R05WindowDecision 'fixture' $refs $true $true
    Must ($decision.pass -eq $true -and $decision.external_accuracy_role -ceq 'DIAGNOSTIC_ONLY' -and $decision.external_accuracy_historical_pass -eq $false) 'REFERENCE_DIAGNOSTIC_BLOCKED_ACCEPTANCE'
}
$d=New-R05WindowDecision 'fixture' (Rows @(0.01,0.02,0.03,0.04)) $false $true
Must (-not $d.pass -and -not $d.sync_pass) 'SYNC_HEALTH_GATE_LOST'
$d=New-R05WindowDecision 'fixture' (Rows @(0.01,0.02,0.03,0.04)) $true $false
Must (-not $d.pass -and -not $d.fresh_poll_pass) 'FRESH_POLL_GATE_LOST'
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
$expected=@('Guard-current','Worker-current','Guard-prior','Worker-prior')
$census=@(foreach($n in $expected){@{name=$n;state='Ready';last_result=0}})
Must (Test-R05TaskCensus $census $expected 'current') 'CENSUS_VALID'
$census[3].name='Worker-foreign'
Must (-not (Test-R05TaskCensus $census $expected 'current')) 'CENSUS_REPLACED_TASK'
$census[3].name='Worker-prior';$census[3].last_result=1
Must (Test-R05TaskCensus $census $expected 'current') 'HISTORICAL_FAILURE_PRESERVE'
$census[1].last_result=1
Must (-not (Test-R05TaskCensus $census $expected 'current')) 'CURRENT_WORKER_FAILURE'
$census[1].last_result=0;$census[0].state='Running'
Must (-not (Test-R05TaskCensus $census $expected 'current')) 'TASK_RUNNING'
$dir=Join-Path ([IO.Path]::GetTempPath()) ('ch15-r05-archive-'+[guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $dir|Out-Null
try{
    [IO.File]::WriteAllText((Join-Path $dir 'terminal.json'),'{"owner_acceptance":false}')
    [IO.File]::WriteAllText((Join-Path $dir 'raw.json'),'{"fixture":true}')
    $a=Write-R05Archive $dir
    Must ($a.members -eq 3 -and $a.owner_acceptance -eq $false) 'ARCHIVE_MEMBER_COUNT'
    Must ((Get-FileHash -LiteralPath ($dir+'.zip') -Algorithm SHA256).Hash.ToLowerInvariant() -ceq $a.sha256) 'ARCHIVE_HASH'
    $receipt=Get-Content -LiteralPath ($dir+'.archive.json') -Raw|ConvertFrom-Json
    Must ($receipt.sha256 -ceq $a.sha256 -and $receipt.status -ceq 'R05_ARCHIVE_COMPLETE_REVIEW_REQUIRED') 'ARCHIVE_RECEIPT'
    $rejected=$false
    try{Write-R05Archive $dir}catch{if($_.Exception.Message -eq 'ARCHIVE_ALREADY_EXISTS'){$rejected=$true}else{throw}}
    Must $rejected 'ARCHIVE_OVERWRITE'
}finally{
    foreach($p in @($dir,($dir+'.zip'),($dir+'.zip.tmp'),($dir+'.archive.json'),($dir+'.archive.json.tmp'))){
        if(Test-Path -LiteralPath $p){Remove-Item -LiteralPath $p -Recurse -Force}
    }
}
Write-Output 'P2_R05_READONLY_GATES_PASS; 28 checks; external accuracy diagnostic only; fixture only'
