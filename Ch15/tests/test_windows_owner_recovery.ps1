param([Parameter(Mandatory=$true)][string]$RunnerPath)
$ErrorActionPreference='Stop'
. $RunnerPath -LibraryOnly
function Assert($Ok,$Label){if(-not $Ok){throw "ASSERT_FAIL $Label"};Write-Host "PASS $Label"}
$script:regRoot='HKEY_LOCAL_MACHINE\SYSTEM\CurrentControlSet\Services\W32Time'
function Fixture-Snapshot {
    $rows=@(
      [ordered]@{key=$script:regRoot+'\Config';name='LastKnownGoodTime';kind='QWord';value_json=[string]([long]$script:clock+1000)},
      [ordered]@{key=$script:regRoot+'\Config';name='MaxPollInterval';kind='DWord';value_json=$(if($script:case -eq 'foreign' -and $script:peer -eq 'time.windows.com,0x8'){'16'}else{'15'})},
      [ordered]@{key=$script:regRoot+'\Config\Status';name='LastGoodSampleInfo';kind='String';value_json=('"12345;'+$script:peer+'"')},
      [ordered]@{key=$script:regRoot+'\Parameters';name='NtpServer';kind='String';value_json=('"'+$script:peer+'"')},
      [ordered]@{key=$script:regRoot+'\TimeProviders\NtpClient';name='SpecialPollTimeRemaining';kind='MultiString';value_json='["time.windows.com,ABCD",""]'}
    )
    return @{state=@{state=$script:svc;start=3;delayed=$null;type='NTP';peers=$script:peer;ntp_enabled=1};
      registry_json=(ConvertTo-Json -InputObject $rows -Compress -Depth 10);qc='fixed';tasks_json='fixed';triggers=@('fixture')}
}
function Get-State{return (Fixture-Snapshot).state}
function Life-Snapshot($Phase){$s=Fixture-Snapshot;Save-Json ($Phase+'-snapshot.json') $s;return $s}
function Write-Backup($Original){Save-Json 'before-state.json' $Original;Set-Content (Join-Path $script:root 'w32time-before.reg') 'fixture'}
function Get-Management{return @{domain=($script:case -eq 'managed');policy=$false;mdm_policy=$false;mdm_url=$false;enrollment=$false;identity=@{AzureAdJoined='NO';EnterpriseJoined='NO';DomainJoined='NO';WorkplaceJoined='NO'}}}
function Measure-Refs($Phase){
    $v=if($script:case -eq 'unsafe'){31.0}elseif($script:case -eq 'post-fail' -and $Phase -eq 'owner-after-2'){.4}elseif($Phase -eq 'owner-before' -and $script:case -notin @('healthy','adaptive-healthy')){.3}else{.01}
    $short=($script:case -in @('coverage-recovered','coverage-fail','coverage-bad-offset','coverage-native-fail') -and $Phase -eq 'owner-after-1') -or ($script:case -eq 'coverage-fail' -and $Phase -eq 'owner-after-1-coverage-recheck')
    if($script:case -eq 'coverage-bad-offset' -and $short){$v=.3}
    $n=if($short){3}else{5}
    return @(@{host='time.windows.com';native_exit=$(if($script:case -eq 'coverage-native-fail' -and $short){1}else{0});reachable=(-not $short);count=$n;median_s=$v;max_abs_s=$v;values_s=@(1..$n|ForEach-Object {$v})},@{host='time.cloudflare.com';native_exit=0;reachable=$true;count=5;median_s=$v;max_abs_s=$v;values_s=@(1..5|ForEach-Object {$v})})
}
function Query-Time($Phase){
    $script:clock+=1
    $healthy=$script:case -in @('healthy','adaptive-healthy') -or ($script:peer -eq 'time.windows.com,0x8' -and $script:case -notin @('no-sync','stale','rollback-fail'))
    $naturalPhase=($Phase -like 'owner-natural-*' -and $Phase -ne 'owner-natural-baseline')
    if($script:case -eq 'natural-error' -and $naturalPhase){$healthy=$false}
    $last=if($healthy){if(($naturalPhase -or $Phase -like 'owner-after-*') -and $script:case -ne 'natural-stale' -and -not ($script:case -eq 'post-stale' -and $Phase -like 'owner-after-*')){'automatic'}elseif($script:case -eq 'adaptive-healthy' -and $script:peer -eq 'time.windows.com,0x9'){'previous'}else{'new'}}else{'old'}
    $age=if($script:case -eq 'adaptive-healthy' -and $script:peer -eq 'time.windows.com,0x9'){60}elseif($healthy){1}else{720}
    return @{source=$script:peer;source_exit=0;status_exit=0;sync=@{healthy=$healthy;leap=$(if($healthy){0}else{3});stratum=$(if($healthy){4}else{0});last_error=$(if($healthy){0}else{1});reference_id=$(if($healthy){'0x12345678'}else{'0x00000000'});last_sync_text=$last;age_s=$age}}
}
function Poll-Now{return $script:clock}
function Poll-Wait($Seconds){$script:clock+=$Seconds}
function Owner-Service{return @{state=$script:svc;pid=$(if($script:svc -eq 'Running'){1234}else{0})}}
function Native($Exe,$ArgList,$Seconds,$Name){
    $script:calls.Add($Name)
    switch($Name){
        'owner-start'{
            Assert (Test-Path (Join-Path $script:root 'w32time-before.reg')) 'backup before start'
            $script:svc='Running'
            if($script:case -eq 'concurrent'){return @{exit=1056}}
            return @{exit=0}
        }
        'owner-apply-peer'{
            Assert (Test-Path (Join-Path $script:root 'manual-rollback.txt')) 'rollback before peer change'
            Assert ($ArgList[1] -ceq '/manualpeerlist:time.windows.com,0x8') 'exact adaptive peer'
            $script:peer='time.windows.com,0x8'
            if($script:case -eq 'partial'){return @{exit=1}}
            return @{exit=0}
        }
        'owner-resync'{return @{exit=0}}
        'owner-rollback-peer'{
            if($script:case -eq 'rollback-fail'){return @{exit=1}}
            $script:peer='time.windows.com,0x9';return @{exit=0}
        }
        default{throw "UNEXPECTED_NATIVE $Name"}
    }
}
function Stop-Time{$script:svc='Stopped';$script:calls.Add('stop')}
function Test-Owner($Case,$Initial,$Result,$Rollback,$Peer,$State,[bool]$Throws=$false){
    $script:case=$Case;$script:peer='time.windows.com,0x9';$script:svc=$Initial;$script:clock=100.
    $script:ObserveAdaptivePoll=($Case -eq 'adaptive-healthy')
    $script:calls=New-Object 'System.Collections.Generic.List[string]'
    $script:root=Join-Path ([IO.Path]::GetTempPath()) ('ch15-owner-qa-'+[Guid]::NewGuid().ToString('N'))
    $base=$script:root
    New-Item -ItemType Directory -Path $base|Out-Null
    $script:status=@{result='WINDOWS_TIME_INCOMPLETE';rollback='NOT_NEEDED';clock_correction_attempted=$false}
    try{
        $caught=$false
        try{Invoke-OwnerRecovery}catch{if($_.Exception.Message -ne 'OWNER_RESTORE_UNVERIFIED'){throw};$caught=$true}
        Assert ($caught -eq $Throws) "$Case terminal"
        Assert ($script:status.result -eq $Result -and $script:status.rollback -eq $Rollback) "$Case decision and rollback"
        Assert ($script:peer -eq $Peer -and $script:svc -eq $State) "$Case final service and peer"
        Assert (@($script:calls|Where-Object {$_ -eq 'owner-start'}).Count -le 1) "$Case bounded start"
        Assert (@($script:calls|Where-Object {$_ -eq 'owner-resync'}).Count -le 1) "$Case bounded resync"
        $expectedRechecks=if($Case -in @('coverage-recovered','coverage-fail')){1}else{0}
        Assert ($script:status.coverage_rechecks -eq $expectedRechecks) "$Case coverage-only rechecks"
        if($Result -eq 'WINDOWS_OWNER_SYNC_CANDIDATE_REVIEW_REQUIRED' -or $Case -in @('post-fail','coverage-fail','coverage-bad-offset','coverage-native-fail','post-stale')){
            Assert ($script:status.natural_sync -eq 'OBSERVED_VERIFIED') "$Case autonomous sync gate"
            $natural=Get-Content (Join-Path $base 'owner-natural-decision.json') -Raw|ConvertFrom-Json
            Assert ($natural.elapsed_qpc_s -ge 1200 -and $natural.elapsed_qpc_s -le 1800) "$Case predeclared slew observation"
        }else{
            Assert ($script:status.natural_sync -ne 'OBSERVED_VERIFIED') "$Case no autonomous acceptance"
        }
        $zip=$base+'.zip';$sha=((Get-Content ($zip+'.sha256') -Raw)-split '\s+')[0]
        Assert ((Get-FileHash $zip -Algorithm SHA256).Hash.ToLowerInvariant() -eq $sha) "$Case archive SHA"
        $dest=$base+'-unpack';Expand-Archive $zip -DestinationPath $dest
        $saved=Get-Content (Join-Path $dest 'status.json') -Raw|ConvertFrom-Json
        Assert ($saved.result -eq $Result -and $saved.rollback -eq $Rollback -and -not $saved.owner_environment_acceptance) "$Case persisted decision"
        foreach($line in (Get-Content (Join-Path $dest 'manifest.sha256'))){
            $p=$line -split '  ',2
            Assert ((Get-FileHash (Join-Path $dest $p[1]) -Algorithm SHA256).Hash.ToLowerInvariant() -eq $p[0]) "$Case member $($p[1])"
        }
    }finally{Remove-Item -LiteralPath $base,($base+'.zip'),($base+'.zip.sha256'),($base+'-unpack') -Recurse -Force -ErrorAction SilentlyContinue}
}
Test-Owner 'success' 'Stopped' 'WINDOWS_OWNER_SYNC_CANDIDATE_REVIEW_REQUIRED' 'NOT_NEEDED' 'time.windows.com,0x8' 'Running'
Test-Owner 'success' 'Running' 'WINDOWS_OWNER_SYNC_CANDIDATE_REVIEW_REQUIRED' 'NOT_NEEDED' 'time.windows.com,0x8' 'Running'
Test-Owner 'healthy' 'Stopped' 'WINDOWS_OWNER_SYNC_CANDIDATE_REVIEW_REQUIRED' 'NOT_NEEDED' 'time.windows.com,0x9' 'Running'
Test-Owner 'managed' 'Stopped' 'WINDOWS_OWNER_SYNC_HOLD' 'NOT_NEEDED' 'time.windows.com,0x9' 'Stopped'
Test-Owner 'unsafe' 'Stopped' 'WINDOWS_OWNER_SYNC_HOLD' 'NOT_NEEDED' 'time.windows.com,0x9' 'Stopped'
Test-Owner 'no-sync' 'Stopped' 'WINDOWS_OWNER_SYNC_HOLD' 'VERIFIED' 'time.windows.com,0x9' 'Stopped'
Test-Owner 'post-fail' 'Stopped' 'WINDOWS_OWNER_SYNC_HOLD' 'VERIFIED' 'time.windows.com,0x9' 'Stopped'
Test-Owner 'partial' 'Stopped' 'WINDOWS_OWNER_SYNC_HOLD' 'VERIFIED' 'time.windows.com,0x9' 'Stopped'
Test-Owner 'concurrent' 'Stopped' 'WINDOWS_OWNER_SYNC_HOLD' 'NOT_NEEDED' 'time.windows.com,0x9' 'Running'
Test-Owner 'rollback-fail' 'Stopped' 'WINDOWS_OWNER_SYNC_HOLD' 'FAILED_OR_UNVERIFIED' 'time.windows.com,0x8' 'Running' $true
Test-Owner 'foreign' 'Stopped' 'WINDOWS_OWNER_SYNC_HOLD' 'FAILED_OR_UNVERIFIED' 'time.windows.com,0x8' 'Running' $true
Test-Owner 'coverage-recovered' 'Running' 'WINDOWS_OWNER_SYNC_CANDIDATE_REVIEW_REQUIRED' 'NOT_NEEDED' 'time.windows.com,0x8' 'Running'
Test-Owner 'coverage-fail' 'Running' 'WINDOWS_OWNER_SYNC_HOLD' 'VERIFIED' 'time.windows.com,0x9' 'Running'
Test-Owner 'coverage-bad-offset' 'Running' 'WINDOWS_OWNER_SYNC_HOLD' 'VERIFIED' 'time.windows.com,0x9' 'Running'
Test-Owner 'coverage-native-fail' 'Running' 'WINDOWS_OWNER_SYNC_HOLD' 'VERIFIED' 'time.windows.com,0x9' 'Running'
Test-Owner 'natural-stale' 'Running' 'WINDOWS_OWNER_SYNC_HOLD' 'VERIFIED' 'time.windows.com,0x9' 'Running'
Test-Owner 'natural-error' 'Running' 'WINDOWS_OWNER_SYNC_HOLD' 'VERIFIED' 'time.windows.com,0x9' 'Running'
Write-Host 'OWNER_RECOVERY_LIFECYCLE_QA_PASS fixture=true owner=false'
Test-Owner 'adaptive-healthy' 'Running' 'WINDOWS_OWNER_SYNC_CANDIDATE_REVIEW_REQUIRED' 'NOT_NEEDED' 'time.windows.com,0x8' 'Running'
Test-Owner 'post-stale' 'Running' 'WINDOWS_OWNER_SYNC_HOLD' 'VERIFIED' 'time.windows.com,0x9' 'Running'
Write-Host 'OWNER_NATURAL_SYNC_AND_COVERAGE_RECHECK_QA_PASS fixture=true owner=false'
Write-Host 'OWNER_PREDECLARED_SLEW_OBSERVATION_QA_PASS fixture=true owner=false'
