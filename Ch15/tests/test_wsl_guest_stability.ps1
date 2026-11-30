param([string]$RunnerPath,[string]$OutputRoot)
$ErrorActionPreference='Stop'
$qaRoot=$OutputRoot
. $RunnerPath -LibraryOnly
$OutputRoot=$qaRoot
$script:src=Join-Path $OutputRoot 'source'
New-Item -ItemType Directory -Force -Path $OutputRoot|Out-Null
$rows=@(Expand-VerifiedBundle $script:src)
if($rows.Count -ne 12){throw 'BUNDLE_COUNT'}
foreach($r in $rows){if((Get-FileHash (Join-Path $script:src $r.path) -Algorithm SHA256).Hash.ToLowerInvariant() -cne $r.sha256){throw 'BUNDLE_HASH'}}
$originalPack=(Get-Item Function:Pack-Evidence).ScriptBlock
$script:root=$OutputRoot
$exe=(Get-Process -Id $PID).Path
$child='[Console]::OpenStandardOutput().Write([byte[]](65,66,67),0,3);exit 0'
$arg=[Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($child))
$r=Invoke-Bounded $exe @('-NoProfile','-NonInteractive','-EncodedCommand',$arg) 15 'native-byte-fixture'
if($r.exit -ne 0 -or $r.stdout -cne 'ABC' -or $r.stdout_base64 -cne 'QUJD'){throw 'NATIVE_RAW_PIPE_FAIL'}
$arg=[Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes('Start-Sleep -Seconds 30'))
$timeout=$false
try{[void](Invoke-Bounded $exe @('-NoProfile','-NonInteractive','-EncodedCommand',$arg) 1 'native-timeout-fixture')}catch{if($_.Exception.Message -match 'NATIVE_TIMEOUT'){$timeout=$true}else{throw}}
if(-not $timeout){throw 'NATIVE_TIMEOUT_FALSE_PASS'}
Write-Host 'NATIVE_RAW_PIPE_AND_TIMEOUT_PASS'
foreach($case in @('pass','host-fail','prepare-fail','preflight-fail','smoke-fail','smoke-gate-fail','apply-fail','apply-no-mutation','postflight-fail','restart-fail','verify-fail','diagnostic-fail','gate-fail','final-fail','restore-fail','pack-fail')){
    $script:root=Join-Path $OutputRoot $case;New-Item -ItemType Directory -Path $script:root|Out-Null
    $script:case=$case;$script:actions=@();$script:actualDisabled=$false
    function Guest($Action,[bool]$Root=$true){
        $script:actions+=($Action+':'+$Root)
        if($Action -eq 'apply'){
            if($script:case -eq 'apply-no-mutation'){throw 'BASELINE_CHANGED'}
            $script:actualDisabled=$true
            New-Item -ItemType Directory -Force -Path (Join-Path $script:root 'guest')|Out-Null
            Save-Json (Join-Path $script:root 'guest/apply-attempt.json') @{attempted=$true}
        }
        if($Action -eq 'restore'){
            if($script:case -eq 'restore-fail'){throw 'RESTORE_FAIL'}
            $script:actualDisabled=$false
        }
        if($script:case -eq ($Action+'-fail')){throw 'FIXTURE_FAILURE'}
    }
    function Host-Reference($Phase){return ($script:case -ne 'host-fail')}
    function Restart-Target {if($script:case -eq 'restart-fail'){throw 'RESTART_FAIL'}}
    function Invoke-Diagnostic([bool]$Preflight=$false){if(($Preflight -and $script:case -eq 'smoke-fail') -or (-not $Preflight -and $script:case -eq 'diagnostic-fail')){return 1};return 0}
    function Evaluate-Preflight {if($script:case -eq 'smoke-gate-fail'){throw 'SMOKE_GATE_FAIL'}}
    function Restore-GuestTransaction {if(-not $script:actualDisabled){return 'NOT_NEEDED_NO_OWNED_MUTATION'};Guest 'restore';return 'VERIFIED'}
    function Evaluate-Guest {return @{exit=$(if($script:case -in @('gate-fail','restore-fail')){1}else{0});gate=@{guest_stability_candidate=($script:case -notin @('gate-fail','restore-fail'))}}}
    if($case -eq 'pack-fail'){function Pack-Evidence {throw 'PACK_FAIL'}}
    $thrown=$false
    try{Run-GuestTransaction}catch{$thrown=$true}
    if($case -eq 'pack-fail'){Set-Item Function:Pack-Evidence $originalPack}
    $s=Get-Content -Raw (Join-Path $script:root 'status.json')|ConvertFrom-Json
    $ok=$case -in @('pass','host-fail')
    if($ok){
        if($thrown -or -not $s.retained -or -not $script:actualDisabled -or $s.guest_stability -ne 'PASS_CANDIDATE'){throw "FALSE_FAIL $case"}
        if($case -eq 'host-fail' -and $s.windows_accuracy -ne 'FAIL_OR_UNVERIFIED'){throw 'FALSE_WINDOWS_PASS'}
    }else{
        if(-not $thrown -or $s.guest_stability -ne 'HOLD'){throw "FALSE_PASS $case"}
        if($case -in @('prepare-fail','preflight-fail','smoke-fail','smoke-gate-fail')){if($s.mutation_attempts -ne 0 -or $s.rollback -ne 'NOT_NEEDED' -or $script:actions -contains 'apply:True'){throw 'PREFLIGHT_MUTATION'}}
        elseif($case -eq 'apply-no-mutation'){if($s.rollback -ne 'NOT_NEEDED_NO_OWNED_MUTATION' -or $s.mutation_attempts -ne 0){throw 'FALSE_OWNERSHIP'}}
        elseif($case -eq 'restore-fail'){if($s.rollback -ne 'FAILED_OR_UNVERIFIED'){throw 'RESTORE_FALSE_PASS'}}
        elseif($s.rollback -ne 'VERIFIED' -or $script:actualDisabled -or $s.retained){throw "ROLLBACK_FAIL $case"}
    }
    if($case -ne 'pack-fail'){
        $zip=$script:root+'.zip';$h=(Get-FileHash $zip -Algorithm SHA256).Hash.ToLowerInvariant()
        if($h -cne ((Get-Content ($zip+'.sha256') -Raw)-split '\s+')[0] -or (Verify-Archive $zip) -lt 1){throw 'ZIP_VERIFY'}
    }
    Write-Host "GUEST_TRANSACTION_FIXTURE_PASS=$case"
}
