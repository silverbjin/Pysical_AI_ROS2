[CmdletBinding()]
param([switch]$Collect,[switch]$LibraryOnly,[string]$ExpectedSha)
$ErrorActionPreference='Stop'
function Test-R05Offsets($Rows){
    if(@($Rows).Count -ne 2){return $false}
    foreach($hostName in @('time.windows.com','time.cloudflare.com')){
        $hits=@($Rows|Where-Object {$_.host -ceq $hostName})
        if($hits.Count -ne 1){return $false}
        $x=$hits[0];$v=@($x.values_s)
        if($x.native_exit -ne 0 -or $v.Count -lt 4 -or $v.Count -gt 5 -or $x.count -ne $v.Count){return $false}
        $abs=@()
        foreach($n in $v){
            if($null -eq $n -or $n -is [string] -or $n -is [bool]){return $false}
            $d=[double]$n
            if([double]::IsNaN($d) -or [double]::IsInfinity($d)){return $false}
            $abs+=[Math]::Abs($d)
        }
        $abs=@($abs|Sort-Object)
        $m=[int][Math]::Floor($abs.Count/2)
        $med=if($abs.Count%2){$abs[$m]}else{($abs[$m-1]+$abs[$m])/2}
        if($med -gt .1 -or $abs[-1] -gt .2){return $false}
    }
    return $true
}
# External UTC offset and reference coverage are diagnostic only (owner policy).
# Preserve the previous metric for comparison; never use it as an acceptance predicate.
function New-R05WindowDecision($Label,$Refs,[bool]$SyncHealthy,[bool]$FreshPoll){
    return @{label=$Label;pass=($SyncHealthy -and $FreshPoll);sync_pass=$SyncHealthy;fresh_poll_pass=$FreshPoll;external_accuracy_role='DIAGNOSTIC_ONLY';external_accuracy_historical_pass=(Test-R05Offsets $Refs);refs=$Refs}
}
function Read-R05Rows($Snap){
    $regRoot='HKEY_LOCAL_MACHINE\SYSTEM\CurrentControlSet\Services\W32Time'
    $decoded=ConvertFrom-Json -InputObject $Snap.registry_json -ErrorAction Stop
    $rows=@($decoded)
    $seen=@{};$peerCount=0;$out=@()
    if(-not $rows.Count){throw 'EMPTY_REGISTRY'}
    foreach($r in $rows){
        $key=$r.key+'|'+$r.name
        if($seen.ContainsKey($key)){throw 'DUPLICATE_ROW'}
        $seen[$key]=$true
        $v=[string]$r.value_json
        switch -CaseSensitive ($key){
            ($regRoot+'\Parameters|NtpServer'){
                if($r.kind -cne 'String' -or $v -cne ('"'+$Snap.state.peers+'"')){throw 'BAD_PEER'}
                $peerCount++;$v='"time.windows.com,0x9"'
            }
            ($regRoot+'\Config|LastKnownGoodTime'){
                $n=0L
                if($r.kind -cne 'QWord' -or $v -cnotmatch '^[0-9]{1,19}$' -or -not [long]::TryParse($v,[ref]$n) -or $n -lt 0){throw 'BAD_RUNTIME_QWORD'}
                $v='0'
            }
            ($regRoot+'\Config\Status|LastGoodSampleInfo'){
                if($r.kind -cne 'String' -or $v -cnotmatch '^"[0-9]{1,19};time\.windows\.com,0x[89]"$'){throw 'BAD_RUNTIME_SAMPLE'}
                $v='"0;time.windows.com,0x9"'
            }
            ($regRoot+'\TimeProviders\NtpClient|SpecialPollTimeRemaining'){
                if($r.kind -cne 'MultiString' -or -not $v.TrimStart().StartsWith('[')){throw 'BAD_RUNTIME_POLL_KIND'}
                $decodedPoll=ConvertFrom-Json -InputObject $v -ErrorAction Stop
                $p=@($decodedPoll)
                if($p.Count -lt 1 -or $p.Count -gt 16 -or @($p|Where-Object {$_ -isnot [string] -or ($_ -cne '' -and $_ -cnotmatch '^time\.windows\.com,[0-9a-fA-F]{1,16}$')}).Count){throw 'BAD_RUNTIME_POLL'}
                $v='["time.windows.com,0"]'
            }
        }
        $out+=@([pscustomobject]@{key=[string]$r.key;name=[string]$r.name;kind=[string]$r.kind;value_json=$v})
    }
    if($peerCount -ne 1){throw 'PEER_ROW_MISSING'}
    return $out
}
function Test-R05Static($A,$B){
    try{
        if($A.state.peers -cnotin @('time.windows.com,0x9','time.windows.com,0x8') -or $B.state.peers -cne 'time.windows.com,0x8'){return $false}
        foreach($k in @('state','start','delayed','type','ntp_enabled')){
            if($A.state.$k -cne $B.state.$k){return $false}
        }
        if($B.state.state -cne 'Running' -or $A.qc -cne $B.qc -or $A.tasks_json -cne $B.tasks_json){return $false}
        $at=@($A.triggers);$bt=@($B.triggers)
        if($at.Count -ne $bt.Count){return $false}
        for($i=0;$i -lt $at.Count;$i++){if($at[$i] -cne $bt[$i]){return $false}}
        $ar=@(Read-R05Rows $A);$br=@(Read-R05Rows $B)
        if($ar.Count -ne $br.Count){return $false}
        for($i=0;$i -lt $ar.Count;$i++){
            foreach($k in @('key','name','kind','value_json')){
                if($ar[$i].$k -cne $br[$i].$k){return $false}
            }
        }
        return $true
    }catch{return $false}
}
function Test-R05TaskCensus($Rows,$Expected,$CompletedToken){
    if(@($Rows).Count -ne @($Expected).Count){return $false}
    foreach($n in $Expected){
        $hit=@($Rows|Where-Object {$_.name -ceq $n})
        if($hit.Count -ne 1 -or $hit[0].state -cne 'Ready'){return $false}
        if($n.EndsWith($CompletedToken,[StringComparison]::Ordinal) -and $hit[0].last_result -ne 0){return $false}
    }
    return $true
}
function Write-R05Archive([string]$Directory){
    # Flat evidence only, with exact names and hashes; archive receipt is the last output.
    $manifest=Join-Path $Directory 'manifest.sha256'
    $zip=$Directory+'.zip';$temp=$zip+'.tmp'
    $receipt=$Directory+'.archive.json'
    foreach($p in @($manifest,$zip,$temp,$receipt,($receipt+'.tmp'))){
        if(Test-Path -LiteralPath $p){throw 'ARCHIVE_ALREADY_EXISTS'}
    }
    $items=@(Get-ChildItem -LiteralPath $Directory -Force|Sort-Object Name)
    if(-not $items.Count){throw 'EMPTY_EVIDENCE'}
    $rows=@()
    foreach($f in $items){
        if($f.PSIsContainer -or ($f.Attributes -band [IO.FileAttributes]::ReparsePoint) -or $f.Name -cnotmatch '^[A-Za-z0-9._-]+$'){throw 'UNSUPPORTED_EVIDENCE_MEMBER'}
        $rows+=((Get-FileHash -LiteralPath $f.FullName -Algorithm SHA256).Hash.ToLowerInvariant()+'  '+$f.Name)
    }
    [IO.File]::WriteAllLines($manifest,[string[]]$rows,(New-Object Text.UTF8Encoding($false)))
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    [IO.Compression.ZipFile]::CreateFromDirectory($Directory,$temp,[IO.Compression.CompressionLevel]::Optimal,$false)
    $z=[IO.Compression.ZipFile]::OpenRead($temp)
    try{
        $expected=@($items.Name)+@('manifest.sha256')
        $names=@($z.Entries|ForEach-Object {$_.FullName})
        if($names.Count -ne $expected.Count -or @(Compare-Object $expected $names -CaseSensitive).Count){throw 'ARCHIVE_MEMBER_SET_MISMATCH'}
        $sha=[Security.Cryptography.SHA256]::Create()
        try{
            foreach($n in $expected){
                $entry=$z.GetEntry($n);$stream=$entry.Open()
                try{$actual=([BitConverter]::ToString($sha.ComputeHash($stream))).Replace('-','').ToLowerInvariant()}
                finally{$stream.Dispose()}
                if($actual -cne (Get-FileHash -LiteralPath (Join-Path $Directory $n) -Algorithm SHA256).Hash.ToLowerInvariant()){throw 'ARCHIVE_MEMBER_HASH_MISMATCH'}
            }
        }finally{$sha.Dispose()}
    }finally{$z.Dispose()}
    [IO.File]::Move($temp,$zip)
    $data=@{status='R05_ARCHIVE_COMPLETE_REVIEW_REQUIRED';archive=[IO.Path]::GetFileName($zip);sha256=(Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash.ToLowerInvariant();manifest_sha256=(Get-FileHash -LiteralPath $manifest -Algorithm SHA256).Hash.ToLowerInvariant();bytes=(Get-Item -LiteralPath $zip).Length;members=$expected.Count;clock_mutation=$false;owner_acceptance=$false}
    [IO.File]::WriteAllText(($receipt+'.tmp'),($data|ConvertTo-Json -Depth 5),(New-Object Text.UTF8Encoding($false)))
    [IO.File]::Move(($receipt+'.tmp'),$receipt)
    return $data
}
if($LibraryOnly){return}
if(-not $Collect){Write-Output 'P2_R05_PLAN_ONLY; external accuracy DIAGNOSTIC_ONLY; read-only final evidence; no time/service/task/WSL changes';return}
$id=[Security.Principal.WindowsIdentity]::GetCurrent()
if(-not ([Security.Principal.WindowsPrincipal]::new($id)).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)){throw 'ADMIN_READONLY_REQUIRED'}
$base=Join-Path $env:ProgramData 'Ch15OwnerP0'
$ev=Join-Path $base 'evidence'
$release=Join-Path $base 'clock_diag_windows_recovery.ps1'
function Hash-R05($p){(Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.ToLowerInvariant()}
function Assert-R05Plain($p){
    $full=[IO.Path]::GetFullPath($p)
    while($full){
        if((Get-Item -LiteralPath $full -Force).Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'REPARSE_POINT'}
        $parent=[IO.Directory]::GetParent($full);if(-not $parent){break};$full=$parent.FullName
    }
}
function Read-R05Json($p){Assert-R05Plain $p;Get-Content -LiteralPath $p -Raw|ConvertFrom-Json}
foreach($p in @($base,$ev,$release)){Assert-R05Plain $p}
if($ExpectedSha -cnotmatch '^[a-f0-9]{64}$' -or (Hash-R05 $PSCommandPath) -cne $ExpectedSha){throw 'COLLECTOR_SOURCE_HASH_MISMATCH'}
$libSha='9b03a09dafb8873b1d2ab8802037120de330625d7a2ed3e768c42fec2172f82f'
if((Hash-R05 $release) -cne $libSha){throw 'INSTALLED_SOURCE_HASH_MISMATCH'}
$origRoot=Join-Path $ev 'p2\c338aa16109c4b02adfa9b0c607a729a'
$verified=[ordered]@{
    'owner-original-snapshot.json'='0a51ab04b1be30af43911c505ce6c9377969a8bca040b43f9567182f287723aa'
    'owner-applied-snapshot.json'='ca32c8346600244f3b023ea4d32642c5ce3eab61696b43855bf5cacc7dd2fe19'
    'source-receipt.json'='63c2cb683a49d850052797555e951ac913436a5ec7b78a5a61cdad92491c5038'
    'executed-source.ps1'=$libSha
    'w32time-before.reg'='9c043e1116dbb8e6775e80809207706cdb96098242fbf1102b4b02d77a614b6c'
}
function Assert-R05Original{
    foreach($n in $verified.Keys){
        $p=Join-Path $origRoot $n;Assert-R05Plain $p
        if((Hash-R05 $p) -cne $verified[$n]){throw 'ORIGINAL_EVIDENCE_DRIFT'}
    }
}
Assert-R05Original
$original=Read-R05Json (Join-Path $origRoot 'owner-original-snapshot.json')
$applied=Read-R05Json (Join-Path $origRoot 'owner-applied-snapshot.json')
if(-not (Test-R05Static $original $applied)){throw 'ORIGINAL_APPLIED_COMPARE_FAIL'}
$fixtureRoot=Join-Path $ev 'p2-r03-owner-21e5a2f60245408289e8f3d8d3048cd3'
$r03=Read-R05Json (Join-Path $fixtureRoot 'guard-result.json')
$r03term=Read-R05Json (Join-Path $fixtureRoot 'dispatch-terminal.json')
$r03install=Read-R05Json (Join-Path $fixtureRoot 'install.json')
if($r03.status -cne 'P2_R03_FAKE_FIXTURE_PASS' -or $r03.kind -cne 'owner' -or $r03.clock_mutation -ne $false -or @($r03.cases).Count -ne 8 -or @($r03.cases|Where-Object {$_.pass -ne $true}).Count -ne 0 -or $r03term.guard_last_result -ne 0 -or $r03term.guard_state -ne 3 -or $r03term.independent -ne $true -or $r03install.sha256 -cne '8a22f12f37a7c11c80998d6ad11e17384b87c9920b537ee0998f314a940082ef' -or $r03install.duration_s -ne 2100){throw 'R03_EVIDENCE_REQUIRED'}
$long=@($r03.cases|Where-Object {$_.case -ceq 'long'})
if($long.Count -ne 1 -or $long[0].elapsed_qpc_s -lt 2100 -or $long[0].heartbeat_count -lt 420 -or $long[0].restore -cne 'RESTORED_VERIFIED'){throw 'R03_LONG_REQUIRED'}
. $release -LibraryOnly
$run=Join-Path $ev ('p2-r05-readonly-'+[guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $run|Out-Null
$script:root=$run
$script:status=@{}
$mutex=New-Object Threading.Mutex($false,'Global\Ch15WindowsTimeRecovery')
$owned=$false
$phase='preflight'
$watch=[Diagnostics.Stopwatch]::StartNew()
function Assert-R05Idle {
    $p2=Get-ScheduledTask -TaskPath '\' -TaskName 'Ch15OwnerP2AdaptiveOnce'
    if($p2.State.ToString() -ne 'Ready'){throw 'P2_NOT_IDLE'}
    $completedToken='p2-r03-owner-21e5a2f60245408289e8f3d8d3048cd3'
    $tokens=@($completedToken,'p2-r03-owner-ba876d103bc64e979d635c487a76190b')
    $expected=@(foreach($token in $tokens){foreach($role in @('Guard','Worker')){'Ch15P2R03'+$role+'-'+$token}})
    $tasks=@(Get-ScheduledTask -TaskPath '\'|Where-Object {$_.TaskName -match '^Ch15P2R03(Guard|Worker)-p2-r03-owner-[a-f0-9]{32}$'})
    $census=@($tasks|ForEach-Object {
        $info=Get-ScheduledTaskInfo -InputObject $_
        @{name=$_.TaskName;state=$_.State.ToString();last_result=$info.LastTaskResult;last_run=$info.LastRunTime.ToString('o')}
    })
    Save-Json ('task-census-'+[guid]::NewGuid().ToString('N')+'.json') $census
    if(-not (Test-R05TaskCensus $census $expected $completedToken)){throw 'R03_TASK_CENSUS_HOLD'}
    $ws=Native 'wsl.exe' @('--list','--verbose') 20 ('wsl-census-'+[guid]::NewGuid().ToString('N'))
    Require-Ok $ws 'WSL_CENSUS_FAIL'
    $s=$ws.stdout.Replace([string][char]0,'')
    if($s -match '(?i)\bRunning\b' -or $s -notmatch 'Ubuntu-24\.04\s+Stopped\s+2'){throw 'WSL_NOT_PROVEN_STOPPED'}
    $robot=@(Get-Process -Name @('gz','gazebo','gzserver','gzclient','rviz2','ros2','com.docker.backend') -ErrorAction SilentlyContinue)
    if($robot.Count){throw 'NATIVE_WORKLOAD_ACTIVE'}
}
function Get-R05Snapshot($label){
    Assert-R05Idle
    $mg=Get-Management;Save-Json ($label+'-management.json') $mg
    $s=Life-Snapshot $label
    Check-Preflight $s.state $mg
    if(-not (Test-R05Static $original $s) -or -not (Test-R05Static $applied $s)){throw 'STATIC_CONFIGURATION_HOLD'}
    return $s
}
function Get-R05ReferenceDiagnostic([string]$Label){
    # Optional external NTP probes must not block read-only configuration acceptance.
    # Evidence write failures remain fatal.
    $refs=@();$errorText=$null
    try{$refs=@(Measure-Refs $Label)}catch{$errorText=$_.Exception.Message}
    Save-Json ($Label+'-reference-diagnostic.json') @{role='DIAGNOSTIC_ONLY';refs=$refs;probe_error=$errorText;historical_accuracy_pass=(Test-R05Offsets $refs)}
    return $refs
}
try{
    $owned=$mutex.WaitOne(0)
    if(-not $owned){throw 'RECOVERY_ALREADY_RUNNING'}
    Save-Json 'source-receipt.json' @{collector_sha256=(Hash-R05 $PSCommandPath);library_sha256=$libSha;clock_mutation=$false;owner_acceptance=$false}
    Copy-Item -LiteralPath $PSCommandPath -Destination (Join-Path $run 'executed-collector.ps1')
    foreach($n in @('owner-original-snapshot.json','owner-applied-snapshot.json','source-receipt.json')){
        Copy-Item -LiteralPath (Join-Path $origRoot $n) -Destination (Join-Path $run ('baseline-'+$n))
    }
    foreach($n in @('guard-result.json','dispatch-terminal.json','install.json')){
        Copy-Item -LiteralPath (Join-Path $fixtureRoot $n) -Destination (Join-Path $run ('r03-'+$n))
    }
    $s=Get-R05Snapshot 'before'
    $service=Owner-Service
    if($service.pid -le 0 -or $service.state -cne 'Running'){throw 'SERVICE_IDENTITY'}
    $phase='entry-reference-diagnostic'
    [void]@(Get-R05ReferenceDiagnostic 'entry')
    $bq=Poll-Now;$b=Query-Time 'natural-baseline'
    if(-not (Check-Sync $b $s.state) -or -not (Has-PollFields $b)){throw 'BASELINE_SYNC_HOLD'}
    $phase='natural-observation';$fresh=$false
    for($i=1;$i -le 30;$i++){
        $remain=1800-((Poll-Now)-$bq)
        if($remain -lt 1){break}
        Poll-Wait ([int][Math]::Floor([Math]::Min(60,$remain)))
        Owner-Live $service.pid
        $st=Get-State
        if(-not (Same-Config $st $s.state) -or $st.state -cne 'Running'){throw 'CONFIG_DRIFT'}
        $q=Query-Time ('natural-'+$i);$now=Poll-Now
        Save-Json ('natural-'+$i+'-qpc.json') @{elapsed_s=$now-$bq;service_pid=$service.pid}
        if(-not (Check-Sync $q $st)){throw 'NATURAL_SYNC_HEALTH_LOST'}
        if($now-$bq -ge 1200 -and $now-$bq -le 1800 -and (Test-FreshPoll $b $q $bq $bq $now)){$fresh=$true;break}
    }
    if(-not $fresh){throw 'NATURAL_SYNC_NOT_VERIFIED'}
    $phase='final-windows'
    $windows=@()
    foreach($n in @('final-1','final-2')){
        if($n -eq 'final-2'){Poll-Wait 30}
        Owner-Live $service.pid
        $refs=@(Get-R05ReferenceDiagnostic $n)
        $q=Query-Time $n
        $snapshot=Get-R05Snapshot $n
        $decision=New-R05WindowDecision $n $refs (Check-Sync $q $snapshot.state) (Test-FreshPoll $b $q $bq $bq (Poll-Now))
        $decision.sync=$q.sync
        $ok=$decision.pass
        $windows+=@($decision)
        Save-Json ($n+'-decision.json') $windows[-1]
        if(-not $ok){throw 'FINAL_WINDOW_HOLD'}
    }
    Owner-Live $service.pid
    Assert-R05Original
    Save-Json 'terminal.tmp' @{status='P2_R05_READONLY_CANDIDATE_REVIEW_REQUIRED';windows=$windows;natural_sync_observed=$true;external_accuracy_role='DIAGNOSTIC_ONLY';service_pid=$service.pid;elapsed_qpc_s=$watch.Elapsed.TotalSeconds;clock_mutation=$false;owner_acceptance=$false}
    [IO.File]::Move((Join-Path $run 'terminal.tmp'),(Join-Path $run 'terminal.json'))
    $phase='archive'
    $archive=Write-R05Archive $run
    Write-Output ('P2_R05_READONLY_CANDIDATE_REVIEW_REQUIRED; ARCHIVE_SHA256='+$archive.sha256)
}catch{
    # A terminal candidate without final archive receipt is not acceptable.
    Save-Json 'hold.json' @{status='P2_R05_HOLD';phase=$phase;reason=$_.Exception.Message;elapsed_qpc_s=$watch.Elapsed.TotalSeconds;clock_mutation=$false;owner_acceptance=$false}
    throw
}finally{
    if($owned){$mutex.ReleaseMutex()}
    $mutex.Dispose()
}
