param([string]$RunnerPath,[string]$OutputRoot)
$ErrorActionPreference='Stop'
. $RunnerPath -LibraryOnly
$base=@{approved=$true;prior_verified=$true;profile_match=$true;preflight_ok=$true;static_equal=$true;service_state='Stopped';pkt_idle=$true;references_safe=$true}
if((Decide-Qualification $base) -ne 'QUALIFICATION_ELIGIBLE'){throw 'ELIGIBLE_FAIL'}
foreach($case in @(@('approved',$false,'INSPECT_ONLY'),@('prior_verified',$false,'PRIOR_EVIDENCE_HOLD'),@('profile_match',$false,'CLIENT_PROFILE_HOLD'),@('preflight_ok',$false,'CONFIG_OR_MANAGEMENT_HOLD'),@('static_equal',$false,'CONFIG_OR_MANAGEMENT_HOLD'),@('service_state','Running','ORIGINAL_STOPPED_NOT_CONFIRMED_HOLD'),@('service_state','UNKNOWN','ORIGINAL_STOPPED_NOT_CONFIRMED_HOLD'),@('pkt_idle',$false,'PKTMON_HOLD'),@('references_safe',$false,'REFERENCE_HOLD'))){
    $x=$base.Clone();$x[$case[0]]=$case[1]
    if((Decide-Qualification $x) -ne $case[2]){throw "DECISION_FAIL $($case[0])"}
}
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
