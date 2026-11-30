param([string]$RunnerPath,[string]$OutputRoot)
$ErrorActionPreference='Stop'
. $RunnerPath -LibraryOnly
$fp=@{build='19045';product_type=1;ps_version='7.7.0';ui_culture='ko-KR';pktmon_version='10.0.19041.4522 (WinBuild.160101.0800)'}
$profile=Get-ClientProfile $fp
if(-not $profile.match -or $profile.pktmon_normalized -cne '10.0.19041.4522'){throw 'ACTUAL_OWNER_VERSION_REGRESSION'}
foreach($v in @('10.0.19041.4522','10.0.19041.4522 (WinBuild.160101.0800)')){
    $fp.pktmon_version=$v;if(-not (Get-ClientProfile $fp).match){throw 'VALID_VERSION_REJECTED'}
}
foreach($v in @('10.0.19041.45220','10.0.19041.4523','10.0.19041.4522 extra','10.0.19041.4522 (WinBuild.invalid)','10.0.19041.4522.1','')){
    $fp.pktmon_version=$v;if((Get-ClientProfile $fp).match){throw 'INVALID_VERSION_ACCEPTED'}
}
$fp.pktmon_version='10.0.19041.4522 (WinBuild.160101.0800)'
foreach($pair in @(@('build','22631'),@('product_type',3),@('ps_version','7.6.0'),@('ui_culture','en-US'))){
    $x=$fp.Clone();$x[$pair[0]]=$pair[1];if((Get-ClientProfile $x).match){throw 'OTHER_PROFILE_MISMATCH_ACCEPTED'}
}
Write-Host 'OWNER_EXACT_PROFILE_REGRESSION_PASS'
$base=@{approved=$true;prior_verified=$true;profile_match=$true;preflight_ok=$true;static_equal=$true;service_state='Stopped';pkt_idle=$true;references_safe=$true}
if((Decide-Qualification $base) -ne 'QUALIFICATION_ELIGIBLE'){throw 'ELIGIBLE_FAIL'}
foreach($case in @(@('approved',$false,'INSPECT_ONLY'),@('prior_verified',$false,'PRIOR_EVIDENCE_HOLD'),@('profile_match',$false,'CLIENT_PROFILE_HOLD'),@('preflight_ok',$false,'CONFIG_OR_MANAGEMENT_HOLD'),@('static_equal',$false,'CONFIG_OR_MANAGEMENT_HOLD'),@('service_state','Running','ORIGINAL_STOPPED_NOT_CONFIRMED_HOLD'),@('service_state','UNKNOWN','ORIGINAL_STOPPED_NOT_CONFIRMED_HOLD'),@('pkt_idle',$false,'PKTMON_HOLD'),@('references_safe',$false,'REFERENCE_HOLD'))){
    $x=$base.Clone();$x[$case[0]]=$case[1]
    if((Decide-Qualification $x) -ne $case[2]){throw "DECISION_FAIL $($case[0])"}
}
$actual=$base.Clone();$actual.service_state='Running';$actual.references_safe=$false
$reasons=@(Get-QualificationBlockers $actual)
if(($reasons -join '|') -cne 'ORIGINAL_STOPPED_NOT_CONFIRMED_HOLD|REFERENCE_HOLD' -or (Decide-Qualification $actual) -ne 'ORIGINAL_STOPPED_NOT_CONFIRMED_HOLD'){throw 'ACTUAL_OWNER_MULTI_BLOCKER_REGRESSION'}
Write-Host 'OWNER_MULTI_BLOCKER_REGRESSION_PASS'
New-Item -ItemType Directory -Path $OutputRoot -Force|Out-Null
$d=Join-Path $OutputRoot 'zip-fixture';New-Item -ItemType Directory -Path $d|Out-Null
Set-Content -LiteralPath (Join-Path $d 'status.json') -Value '{"execution_status":"COMPLETE"}' -Encoding ASCII
Set-Content -LiteralPath (Join-Path $d 'executed-source.ps1') -Value '# synthetic' -Encoding ASCII
$rows=@(Get-ChildItem -LiteralPath $d -File|ForEach-Object{(Get-FileHash $_.FullName -Algorithm SHA256).Hash.ToLowerInvariant()+'  '+$_.Name})
Set-Content -LiteralPath (Join-Path $d 'manifest.sha256') -Value $rows -Encoding ASCII
$z=$d+'.zip';Compress-Archive -Path (Join-Path $d '*') -DestinationPath $z
$h=(Get-FileHash $z -Algorithm SHA256).Hash.ToLowerInvariant()
$r=Read-VerifiedZip $z $h 2
if($r.members -ne 2 -or $r['status.json'].execution_status -ne 'COMPLETE'){throw 'ZIP_VERIFY_FAIL'}
foreach($case in @('wrong-hash','wrong-count','member-tamper')){
    $failed=$false
    try{
        switch($case){
            'wrong-hash' {[void](Read-VerifiedZip $z ('0'*64) 2)}
            'wrong-count' {[void](Read-VerifiedZip $z $h 3)}
            'member-tamper' {
                Add-Content (Join-Path $d 'status.json') 'tamper'
                $z2=$d+'-bad.zip';Compress-Archive -Path (Join-Path $d '*') -DestinationPath $z2
                [void](Read-VerifiedZip $z2 ((Get-FileHash $z2 -Algorithm SHA256).Hash.ToLowerInvariant()) 2)
            }
        }
    }catch{$failed=$true}
    if(-not $failed){throw "ZIP_BAD_ACCEPTED $case"}
}
# Verify same-thread named mutex reentrancy, as used by synchronous candidate invocation.
$m1=New-Object Threading.Mutex($false,'Global\Ch15QualificationFixture');$m2=New-Object Threading.Mutex($false,'Global\Ch15QualificationFixture')
$a=$false;$b=$false
try{$a=$m1.WaitOne(0);$b=$m2.WaitOne(0);if(-not ($a -and $b)){throw 'MUTEX_REENTRANCY_FAIL'}}
finally{if($b){$m2.ReleaseMutex()};if($a){$m1.ReleaseMutex()};$m2.Dispose();$m1.Dispose()}
Write-Host 'OWNER_QUALIFICATION_FIXTURES_PASS'

# Exercise real synchronous child invocation and artifact preservation without W32Time mutation.
$child=Join-Path $OutputRoot 'synthetic-child.ps1'
$childCode=@'
param([switch]$NtpTraceApproved,[string]$SourcePin,[string]$SourceSha256,[string]$OutputRoot)
$ErrorActionPreference='Stop'
if(-not $NtpTraceApproved){throw 'MISSING_APPROVAL'}
$m=New-Object Threading.Mutex($false,'Global\Ch15QualificationFixture')
$acquired=$false
try{
    $acquired=$m.WaitOne(0);if(-not $acquired){throw 'CHILD_MUTEX_FAIL'}
    $d=Join-Path $OutputRoot 'inner';New-Item -ItemType Directory -Force -Path $d|Out-Null
    Copy-Item $PSCommandPath (Join-Path $d 'executed-source.ps1')
    @{pin=$SourcePin;sha256=$SourceSha256}|ConvertTo-Json|Set-Content -Encoding ASCII (Join-Path $d 'source-receipt.json')
    @{execution_status=$(if($env:CH15_QA_CHILD_CASE -eq 'throw'){'INCOMPLETE'}else{'COMPLETE'});result='SYNTHETIC';start_attempts=1;resync_attempts=1;owner_environment_acceptance=$false;rollback='VERIFIED'}|ConvertTo-Json|Set-Content -Encoding ASCII (Join-Path $d 'status.json')
    $rows=@(Get-ChildItem $d -File|ForEach-Object{(Get-FileHash $_.FullName -Algorithm SHA256).Hash.ToLowerInvariant()+'  '+$_.Name})
    Set-Content -Encoding ASCII (Join-Path $d 'manifest.sha256') $rows
    $zip=$d+'.zip';Compress-Archive -Path (Join-Path $d '*') -DestinationPath $zip
    $h=(Get-FileHash $zip -Algorithm SHA256).Hash.ToLowerInvariant()
    if($env:CH15_QA_CHILD_CASE -eq 'bad-sidecar'){$h='0'*64}
    Set-Content -Encoding ASCII ($zip+'.sha256') ($h+'  inner.zip')
    if($env:CH15_QA_CHILD_CASE -eq 'throw'){throw 'SYNTHETIC_CHILD_FAILED'}
}finally{if($acquired){$m.ReleaseMutex()};$m.Dispose()}
'@
Set-Content -Encoding ASCII -LiteralPath $child -Value $childCode
$h=(Get-FileHash -LiteralPath $child -Algorithm SHA256).Hash.ToLowerInvariant()
$m=New-Object Threading.Mutex($false,'Global\Ch15QualificationFixture');$locked=$false
try{
    $locked=$m.WaitOne(0);if(-not $locked){throw 'FIXTURE_MUTEX_FAIL'}
    foreach($case in @('complete','throw','bad-sidecar')){
        $env:CH15_QA_CHILD_CASE=$case
        $e=Join-Path $OutputRoot ('child-evidence-'+$case);New-Item -ItemType Directory -Path $e|Out-Null
        $r=$null;$failed=$false
        try{$r=Invoke-QualificationChild $child ('a'*40) $h (Join-Path $OutputRoot ('child-root-'+$case)) $e}catch{$failed=$true;if($case -ne 'bad-sidecar'){throw}}
        if(-not (Test-Path (Join-Path $e 'production-evidence.zip')) -or -not (Test-Path (Join-Path $e 'production-evidence-original.sha256'))){throw 'RAW_CHILD_EVIDENCE_LOST'}
        if($case -eq 'complete' -and ($failed -or $r.error -or $r.status.execution_status -ne 'COMPLETE' -or $r.members -ne 3)){throw 'CHILD_COMPLETE_FAIL'}
        if($case -eq 'throw' -and ($failed -or $r.error -ne 'SYNTHETIC_CHILD_FAILED' -or $r.status.execution_status -ne 'INCOMPLETE')){throw 'CHILD_INCOMPLETE_FAIL'}
        if($case -eq 'bad-sidecar' -and -not $failed){throw 'CHILD_BAD_HASH_ACCEPTED'}
        Write-Host "QUALIFICATION_CHILD_FIXTURE_PASS=$case"
    }
}finally{Remove-Item Env:CH15_QA_CHILD_CASE -ErrorAction SilentlyContinue;if($locked){$m.ReleaseMutex()};$m.Dispose()}
