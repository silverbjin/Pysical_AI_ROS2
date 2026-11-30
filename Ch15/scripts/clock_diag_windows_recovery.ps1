[CmdletBinding()]
param([switch]$LibraryOnly,[switch]$VerifyOnly,[switch]$Approved,[switch]$PollChangeApproved,[switch]$LifecycleApproved,[switch]$OwnerRecoveryApproved,[string]$SourcePin,[string]$SourceSha256,
      [string]$OutputRoot=(Join-Path $HOME 'ch15-windows-time-evidence'))
$ErrorActionPreference='Stop'
$script:root=$null
$script:utf8=New-Object System.Text.UTF8Encoding($false)
$script:changed=$false
$script:status=$null
function Save-Json($Name,$Value) {
    [IO.File]::WriteAllText((Join-Path $script:root $Name),($Value|ConvertTo-Json -Depth 10),$script:utf8)
}
function Note([string]$Message) {
    Write-Host $Message
    [IO.File]::AppendAllText((Join-Path $script:root 'progress.log'),("$([Diagnostics.Stopwatch]::GetTimestamp()) $Message"+[Environment]::NewLine),$script:utf8)
}
function Native([string]$Exe,[string[]]$ArgList,[int]$Seconds,[string]$Name) {
    $psi=New-Object Diagnostics.ProcessStartInfo
    $psi.FileName=Join-Path $env:SystemRoot ('System32\'+$Exe)
    $psi.Arguments=$ArgList -join ' '
    $psi.UseShellExecute=$false; $psi.RedirectStandardOutput=$true; $psi.RedirectStandardError=$true; $psi.CreateNoWindow=$true
    $p=New-Object Diagnostics.Process
    $p.StartInfo=$psi
    try {
        if (-not $p.Start()) { throw 'NATIVE_START_FAILED' }
        $o=$p.StandardOutput.ReadToEndAsync(); $e=$p.StandardError.ReadToEndAsync()
        if (-not $p.WaitForExit($Seconds*1000)) {
            $p.Kill(); [void]$p.WaitForExit(5000)
            $r=@{exit=-1;stdout='';stderr='TIMEOUT'}
        } else {
            $r=@{exit=$p.ExitCode;stdout=$o.GetAwaiter().GetResult();stderr=$e.GetAwaiter().GetResult()}
        }
        Save-Json ($Name+'.json') $r
        return $r
    } finally { $p.Dispose() }
}
function Require-Ok($R,$Label) { if ($R.exit -ne 0) { throw "$Label exit=$($R.exit)" } }
function Get-State {
    $k='HKLM:\SYSTEM\CurrentControlSet\Services\W32Time'
    $base=Get-ItemProperty -LiteralPath $k
    $par=Get-ItemProperty -LiteralPath ($k+'\Parameters')
    $ntp=Get-ItemProperty -LiteralPath ($k+'\TimeProviders\NtpClient')
    $d=$null
    if ($base.PSObject.Properties['DelayedAutoStart']) { $d=[int]$base.DelayedAutoStart }
    return @{state=(Get-Service W32Time).Status.ToString(); start=[int]$base.Start; delayed=$d; type=[string]$par.Type; peers=[string]$par.NtpServer; ntp_enabled=[int]$ntp.Enabled}
}
function Get-Management {
    $cs=Get-CimInstance Win32_ComputerSystem
    $ds=Native 'dsregcmd.exe' @('/status') 30 'dsreg-status'
    Require-Ok $ds 'IDENTITY_QUERY_FAILED'
    $fields=@{}
    foreach($field in @('AzureAdJoined','EnterpriseJoined','DomainJoined','WorkplaceJoined')) {
        $m=[regex]::Match($ds.stdout,('(?im)^\s*'+$field+'\s*:\s*(YES|NO)\s*$'))
        $fields[$field]=if($m.Success){$m.Groups[1].Value}else{'UNKNOWN'}
    }
    $enrolled=$false
    $ek='HKLM:\SOFTWARE\Microsoft\Enrollments'
    if(Test-Path $ek) {
        foreach($k in (Get-ChildItem -LiteralPath $ek)) {
            $v=Get-ItemProperty -LiteralPath $k.PSPath
            if($v.PSObject.Properties['EnrollmentState'] -and $v.EnrollmentState -eq 1 -and
              (($v.PSObject.Properties['ProviderID'] -and $v.ProviderID) -or ($v.PSObject.Properties['DiscoveryServiceFullURL'] -and $v.DiscoveryServiceFullURL))) {$enrolled=$true}
        }
    }
    return @{domain=[bool]$cs.PartOfDomain; identity=$fields;
      mdm_url=([regex]::IsMatch($ds.stdout,'(?im)^[ \t]*MdmUrl[ \t]*:[ \t]*\S+')); enrollment=$enrolled;
      policy=(Test-Path 'HKLM:\SOFTWARE\Policies\Microsoft\W32Time');
      mdm_policy=(Test-Path 'HKLM:\SOFTWARE\Microsoft\PolicyManager\current\device\ADMX_W32Time')}
}
function Get-Peers($State) {
    $peers=@()
    foreach($entry in ($State.peers -split '\s+')) {
        if(-not $entry){continue}
        if($entry -notmatch '^[A-Za-z0-9][A-Za-z0-9.-]*(?:,0x[0-9a-fA-F]+)?$'){throw 'UNSUPPORTED_PEER_FORMAT'}
        $peers+=($entry -split ',')[0].ToLowerInvariant()
    }
    if($peers.Count -eq 0){throw 'NO_CONFIGURED_PEERS'}
    return $peers
}
function Check-Preflight($S,$M) {
    if($M.domain -or $M.policy -or $M.mdm_policy -or $M.mdm_url -or $M.enrollment){throw 'MANAGED_OR_UNKNOWN_NO_CHANGE'}
    foreach($k in @('AzureAdJoined','EnterpriseJoined','DomainJoined','WorkplaceJoined')){
        if($M.identity[$k] -ne 'NO'){throw 'MANAGED_OR_UNKNOWN_NO_CHANGE'}
    }
    if($S.state -notin @('Running','Stopped') -or $S.start -notin @(2,3) -or $S.type -ne 'NTP' -or $S.ntp_enabled -ne 1){throw 'UNSUPPORTED_CONFIG_NO_CHANGE'}
    # No startup-type change: preserve native trigger policy, including Manual.
    [void](Get-Peers $S)
}
function Parse-Offsets([string]$Text) {
    $values=@()
    foreach($line in ($Text -split '\r?\n')) {
        if($line -match '(?i)([+-]\d+(?:[.,]\d+)?)\s*s\s*$'){
            $values+=[double]::Parse($Matches[1].Replace(',','.'),[Globalization.CultureInfo]::InvariantCulture)
        }
    }
    return $values
}
function Measure-Refs([string]$Phase) {
    $rows=@()
    foreach($server in @('time.windows.com','time.cloudflare.com')){
        $r=Native 'w32tm.exe' @('/stripchart',"/computer:$server",'/dataonly','/samples:5','/period:1') 40 ($Phase+'-'+$server)
        $v=@(Parse-Offsets $r.stdout);$med=$null;$max=$null
        if($v.Count){
            $sorted=@($v|Sort-Object);$mid=[int][Math]::Floor($v.Count/2)
            if($v.Count%2){$med=$sorted[$mid]}else{$med=($sorted[$mid-1]+$sorted[$mid])/2}
            $max=($v|ForEach-Object{[Math]::Abs($_)}|Measure-Object -Maximum).Maximum
        }
        $rows+=@{host=$server;count=$v.Count;values_s=$v;median_s=$med;max_abs_s=$max;reachable=($r.exit -eq 0 -and $v.Count -ge 4)}
    }
    Save-Json ($Phase+'-offsets.json') $rows
    return $rows
}
function Check-Offsets($Rows,[switch]$ReachableOnly) {
    if(@($Rows).Count -ne 2){return $false}
    foreach($x in $Rows){
        if(-not $x.reachable -or $x.count -lt 4){return $false}
        if(-not $ReachableOnly -and ([Math]::Abs($x.median_s) -gt .1 -or $x.max_abs_s -gt .2)){return $false}
    }
    return $true
}
function Parse-SyncStatus([string]$Text) {
    # Match numeric fields, not translated success words. ASCII regex escapes for PS 5.1 raw UTF-8.
    $fields=@{leap='Leap Indicator|\uc724\ucd08 \uc870\uc815';stratum='Stratum|\uacc4\uce35';last_error='Last Sync Error|\ub9c8\uc9c0\ub9c9 \ub3d9\uae30\ud654 \uc624\ub958'}
    $r=@{leap=$null;stratum=$null;last_error=$null;reference_id=$null;age_s=$null;last_sync_text=$null;healthy=$false}
    foreach($k in $fields.Keys){
        $m=[regex]::Matches($Text,('(?im)^[ \t]*(?:'+$fields[$k]+')[ \t]*:[ \t]*(\d+)\b'))
        if($m.Count -eq 1){$r[$k]=[long]$m[0].Groups[1].Value}
    }
    $m=[regex]::Matches($Text,'(?im)^[ \t]*(?:ReferenceId|Reference ID|\ucc38\uc870 ID)[ \t]*:[ \t]*(0x[0-9a-f]{8})\b')
    if($m.Count -eq 1){$r.reference_id=$m[0].Groups[1].Value.ToLowerInvariant()}
    $m=[regex]::Matches($Text,'(?im)^[ \t]*(?:Time since Last Good Sync Time|\ub9c8\uc9c0\ub9c9\uc73c\ub85c \ub3d9\uae30\ud654\ud55c \ud6c4 \uc9c0\ub09c \uc2dc\uac04)[ \t]*:[ \t]*(\d+(?:[.,]\d+)?)[ \t]*s\b')
    if($m.Count -eq 1){$r.age_s=[double]::Parse($m[0].Groups[1].Value.Replace(',','.'),[Globalization.CultureInfo]::InvariantCulture)}
    $m=[regex]::Matches($Text,'(?im)^[ \t]*(?:Last Successful Sync Time|\ub9c8\uc9c0\ub9c9\uc73c\ub85c \ub3d9\uae30\ud654\ud55c \uc2dc\uac04)[ \t]*:[ \t]*([^\r\n]+)')
    if($m.Count -eq 1){$r.last_sync_text=$m[0].Groups[1].Value.Trim()}
    $r.healthy=($null -ne $r.leap -and $r.leap -in @(0,1,2) -and $null -ne $r.stratum -and $r.stratum -ge 1 -and $r.stratum -le 15 -and $null -ne $r.last_error -and $r.last_error -eq 0 -and $null -ne $r.reference_id -and $r.reference_id -ne '0x00000000' -and $null -ne $r.age_s -and $r.age_s -le 3600)
    return $r
}
function Check-Sync($Q,$S) {
    return ((Check-Source $Q $S) -and $null -ne $Q.sync -and $Q.sync.healthy -eq $true)
}
function Invoke-VerifyOnly($Original) {
    Note 'READ_ONLY_NO_SERVICE_OR_CLOCK_MUTATION'
    $results=@()
    foreach($phase in @('verify-1','verify-2')){
        if($phase -eq 'verify-2'){Note 'VERIFY_WINDOW_2_AFTER_30S';Start-Sleep -Seconds 30}
        $rows=@(Measure-Refs $phase)
        $q=Query-Time $phase
        $s=Get-State
        $row=@{phase=$phase;offsets_pass=(Check-Offsets $rows);sync_pass=(Check-Sync $q $Original);state=$s.state;config_unchanged=(Same-Config $s $Original)}
        $reasons=@()
        if(-not $row.offsets_pass){$reasons+='EXTERNAL_OFFSET_OR_COVERAGE'}
        if(-not $row.sync_pass){$reasons+='W32TIME_SYNC_OR_SOURCE'}
        if($row.state -ne 'Running'){$reasons+='SERVICE_NOT_RUNNING'}
        if(-not $row.config_unchanged){$reasons+='CONFIG_CHANGED'}
        $row.reasons=$reasons
        $results+=$row
        Note ("WINDOW_RESULT="+$phase+" reasons="+($reasons -join ','))
    }
    Save-Json 'verify-summary.json' $results
    if(@($results|Where-Object {-not $_.offsets_pass -or -not $_.sync_pass -or $_.state -ne 'Running' -or -not $_.config_unchanged}).Count -eq 0){
        $script:status.result='WINDOWS_TIME_CANDIDATE_REVIEW_REQUIRED'
    }else{$script:status.result='WINDOWS_TIME_SYNC_HOLD'}
}
function Query-Time([string]$Phase) {
    $s=Native 'w32tm.exe' @('/query','/source') 15 ($Phase+'-source')
    $t=Native 'w32tm.exe' @('/query','/status','/verbose') 15 ($Phase+'-status')
    [void](Native 'w32tm.exe' @('/query','/configuration') 15 ($Phase+'-configuration'))
    [void](Native 'w32tm.exe' @('/query','/peers') 15 ($Phase+'-peers'))
    $sync=Parse-SyncStatus $t.stdout
    Save-Json ($Phase+'-sync-fields.json') $sync
    return @{source=$s.stdout.Trim();source_exit=$s.exit;status_exit=$t.exit;sync=$sync}
}
function Check-Source($Q,$S) {
    if($Q.source_exit -ne 0 -or $Q.status_exit -ne 0){return $false}
    return ((($Q.source -split ',')[0].Trim().ToLowerInvariant()) -in @(Get-Peers $S))
}
function Same-Config($A,$B) {
    return ($A.start -eq $B.start -and $A.delayed -eq $B.delayed -and $A.type -ceq $B.type -and $A.peers -ceq $B.peers -and $A.ntp_enabled -eq $B.ntp_enabled)
}
function Start-Time {
    if ((Get-Service W32Time).Status -ne 'Running') { Require-Ok (Native 'sc.exe' @('start','W32Time') 25 'start-service') 'START_FAILED' }
    (Get-Service W32Time).WaitForStatus('Running',[TimeSpan]::FromSeconds(20))
}
function Stop-Time {
    if ((Get-Service W32Time).Status -ne 'Stopped') { Require-Ok (Native 'sc.exe' @('stop','W32Time') 25 'rollback-stop-service') 'STOP_FAILED' }
    (Get-Service W32Time).WaitForStatus('Stopped',[TimeSpan]::FromSeconds(20))
}
function Restore-State($Original) {
    $s=Get-State
    if(-not (Same-Config $s $Original)){throw 'EXTERNAL_CONFIG_CHANGE_MANUAL_REVIEW'}
    if($Original.state -eq 'Stopped' -and $s.state -ne 'Stopped'){Stop-Time}
    $after=Get-State
    Save-Json 'rollback-state.json' $after
    if($after.state -ne $Original.state -or -not (Same-Config $after $Original)){throw 'ROLLBACK_STATE_MISMATCH'}
}
function Invoke-Repair($Original,$Mgmt) {
    Check-Preflight $Original $Mgmt
    Note 'PRECHECK_PASS_MEASURE_EXTERNAL_NTP'
    $before=@(Measure-Refs 'before')
    if(-not (Check-Offsets $before -ReachableOnly)){throw 'NTP_REFERENCE_UNAVAILABLE_NO_CHANGE'}
    if ([Math]::Abs($before[0].median_s-$before[1].median_s) -gt .2 -or $before[0].max_abs_s -gt 30 -or $before[1].max_abs_s -gt 30) { throw 'REFERENCE_DISAGREEMENT_OR_LARGE_OFFSET_NO_CHANGE' }
    $q=Query-Time 'before'
    $healthy=($Original.state -eq 'Running' -and (Check-Sync $q $Original) -and (Check-Offsets $before))
    if($Original.state -eq 'Running' -and (Check-Offsets $before) -and -not $healthy){throw 'ACCURATE_CLOCK_SYNC_STATE_UNCONFIRMED_USE_VERIFYONLY'}
    if(-not $healthy){
        $script:status.clock_correction_attempted=$true
        if($Original.state -eq 'Stopped'){
            $script:changed=$true
            Note 'START_EXISTING_W32TIME'
            Start-Time
        }
        Note 'RESYNC_EXISTING_NTP_SOURCE'
        Require-Ok (Native 'w32tm.exe' @('/resync','/rediscover') 60 'resync') 'RESYNC_FAILED'
    }else{Note 'ALREADY_SYNCHRONIZED_NO_RESYNC'}
    Note 'VERIFY_WINDOW_1'
    $one=@(Measure-Refs 'after-1')
    if(-not (Check-Offsets $one) -or -not (Check-Sync (Query-Time 'after-1') $Original)){throw 'FIRST_SYNC_VERIFICATION_FAILED'}
    Note 'VERIFY_WINDOW_2_AFTER_30S'
    Start-Sleep -Seconds 30
    $two=@(Measure-Refs 'after-2');$s=Get-State
    Save-Json 'after-state.json' $s
    if(-not (Check-Offsets $two) -or -not (Check-Sync (Query-Time 'after-2') $Original) -or $s.state -ne 'Running' -or -not (Same-Config $s $Original)){throw 'FINAL_SYNC_VERIFICATION_FAILED'}
    $script:status.result='WINDOWS_TIME_CANDIDATE_REVIEW_REQUIRED'
}
function Write-Backup($Original) {
    Save-Json 'before-state.json' $Original
    $path=Join-Path $script:root 'w32time-before.reg'
    & reg.exe export 'HKLM\SYSTEM\CurrentControlSet\Services\W32Time' $path /y | Out-Null
    if($LASTEXITCODE -ne 0 -or -not (Test-Path $path)){throw 'REGISTRY_EXPORT_FAILED_NO_CHANGE'}
    Require-Ok (Native 'sc.exe' @('qc','W32Time') 15 'service-qc-before') 'SC_QC_FAILED'
    Require-Ok (Native 'sc.exe' @('qtriggerinfo','W32Time') 15 'service-triggers-before') 'SC_TRIGGER_QUERY_FAILED'
    $lines=@('# Elevated PowerShell: only if original service state needs restoration.','# Do not rewind the clock or import the registry backup blindly.')
    if($Original.state -eq 'Stopped'){$lines+='Stop-Service -Name W32Time'}else{$lines+='Start-Service -Name W32Time'}
    $lines+='Get-Service W32Time';$lines+='sc.exe qc W32Time'
    [IO.File]::WriteAllLines((Join-Path $script:root 'manual-rollback.txt'),[string[]]$lines,$script:utf8)
}
function Pack {
    Save-Json 'status.json' $script:status
    $manifest=@(Get-ChildItem $script:root -File -Recurse|Sort-Object FullName|ForEach-Object{
        $rel=$_.FullName.Substring($script:root.Length+1).Replace('\','/')
        ((Get-FileHash $_.FullName -Algorithm SHA256).Hash.ToLowerInvariant()+'  '+$rel)
    })
    [IO.File]::WriteAllLines((Join-Path $script:root 'manifest.sha256'),[string[]]$manifest,$script:utf8)
    $zip=$script:root+'.zip'
    Compress-Archive -Path (Join-Path $script:root '*') -DestinationPath $zip
    [IO.File]::WriteAllText($zip+'.sha256',((Get-FileHash $zip -Algorithm SHA256).Hash.ToLowerInvariant()+'  '+(Split-Path $zip -Leaf)+[Environment]::NewLine),$script:utf8)
    Write-Host "EVIDENCE=$zip";Write-Host "SHA256=$zip.sha256"
}
function Complete-Run {
    # A completed read-only observation may fail the environment gate.
    # Preserve genuine execution failures and never promote HOLD to acceptance.
    $candidate=($script:status.result -eq 'WINDOWS_TIME_CANDIDATE_REVIEW_REQUIRED')
    $hold=($script:status.result -eq 'WINDOWS_TIME_SYNC_HOLD' -and $script:status.verify_only -eq $true -and -not $script:changed -and -not $script:status.clock_correction_attempted -and $script:status.rollback -eq 'NOT_NEEDED')
    $complete=(($candidate -or $hold) -and -not $script:status.error -and -not $script:status.final_state_error)
    $script:status.execution_status=if($complete){'COMPLETE'}else{'INCOMPLETE'}
    $script:status.acceptance_status=if($complete -and $candidate){'CANDIDATE_REVIEW_REQUIRED'}else{'HOLD'}
    $script:status.owner_environment_acceptance=$false
    if(-not $complete){$script:status.result='WINDOWS_TIME_INCOMPLETE'}
    # Pack must succeed before announcing completion. Pack exceptions propagate.
    Pack
    Write-Host "EXECUTION_STATUS=$($script:status.execution_status)"
    Write-Host "ACCEPTANCE_STATUS=$($script:status.acceptance_status)"
    Write-Host $script:status.result
    Write-Host "ROLLBACK=$($script:status.rollback)"
    if(-not $complete){throw 'WINDOWS_TIME_EXECUTION_INCOMPLETE; review evidence (rollback only for repair mode)'}
    if($hold){Write-Host 'NEXT_ACTION=UPLOAD_EVIDENCE_FOR_REVIEW; NO_AUTOMATIC_RETRY; WSL2_GATE_HOLD'}
}
# R10 approved single-variable adaptive polling experiment.
$script:pollOld='time.windows.com,0x9'
$script:pollNew='time.windows.com,0x8'
function Poll-Now { return ([double][Diagnostics.Stopwatch]::GetTimestamp()/[Diagnostics.Stopwatch]::Frequency) }
function Poll-Wait([int]$Seconds) { Start-Sleep -Seconds $Seconds }
function Read-PollRegistry {
    $base='HKLM:\SYSTEM\CurrentControlSet\Services\W32Time'
    $rows=@()
    foreach($section in @('Config','Parameters','TimeProviders')){
        $path=Join-Path $base $section
        $keys=@(Get-Item -LiteralPath $path)+@(Get-ChildItem -LiteralPath $path -Recurse)
        foreach($key in ($keys|Sort-Object Name)){
            foreach($name in ($key.GetValueNames()|Sort-Object)){
                $v=$key.GetValue($name,$null,[Microsoft.Win32.RegistryValueOptions]::DoNotExpandEnvironmentNames)
                $rows+=[ordered]@{key=$key.Name;name=$name;kind=$key.GetValueKind($name).ToString();value_json=(ConvertTo-Json -InputObject $v -Compress -Depth 10)}
            }
        }
    }
    return $rows
}
function Get-PollSnapshot([string]$Phase) {
    $s=Get-State
    $rows=@(Read-PollRegistry)
    $tr=Native 'sc.exe' @('qtriggerinfo','W32Time') 15 ($Phase+'-trigger')
    $qc=Native 'sc.exe' @('qc','W32Time') 15 ($Phase+'-qc')
    Require-Ok $tr 'TRIGGER_QUERY_FAILED'
    Require-Ok $qc 'SERVICE_CONFIG_QUERY_FAILED'
    $peer=@($rows|Where-Object {$_.key -match '\\Parameters$' -and $_.name -eq 'NtpServer'})
    if($peer.Count -ne 1 -or ($peer[0].value_json|ConvertFrom-Json) -cne $s.peers){throw 'PEER_SNAPSHOT_INCONSISTENT'}
    $other=@($rows|Where-Object {-not ($_.key -match '\\Parameters$' -and $_.name -eq 'NtpServer')})
    $snap=@{state=$s;registry=$rows;other_json=(ConvertTo-Json -InputObject $other -Depth 10 -Compress);peer_kind=$peer[0].kind;trigger=$tr.stdout;qc=$qc.stdout}
    Save-Json ($Phase+'-snapshot.json') $snap
    return $snap
}
function Same-PollSnapshot($Original,$Actual,[string]$ExpectedPeer) {
    $a=$Original.state;$b=$Actual.state
    return ($b.peers -ceq $ExpectedPeer -and $a.state -eq $b.state -and $a.start -eq $b.start -and $a.delayed -eq $b.delayed -and $a.type -ceq $b.type -and $a.ntp_enabled -eq $b.ntp_enabled -and $Original.other_json -ceq $Actual.other_json -and $Original.peer_kind -ceq $Actual.peer_kind -and $Original.trigger -ceq $Actual.trigger -and $Original.qc -ceq $Actual.qc)
}
function Set-PollPeer([string]$Peer,[string]$Phase) {
    if($Peer -cnotin @($script:pollOld,$script:pollNew)){throw 'UNAPPROVED_PEER_CHANGE'}
    # Type already NTP. Omit /syncfromflags to avoid rewriting unrelated settings.
    return (Native 'w32tm.exe' @('/config',"/manualpeerlist:$Peer",'/update') 30 $Phase)
}
function Write-PollRollback {
    $lines=@(
        '# Elevated PowerShell. Use only if this experiment left 0x8 and rollback is needed.',
        '# Do not run if another administrator changed the peer or management policy.',
        '$p=(Get-ItemProperty -LiteralPath "HKLM:\SYSTEM\CurrentControlSet\Services\W32Time\Parameters").NtpServer',
        'if ($p -ne "time.windows.com,0x8") { throw "UNEXPECTED_PEER_NO_CHANGE" }',
        'w32tm.exe /config /manualpeerlist:time.windows.com,0x9 /update',
        'if ($LASTEXITCODE -ne 0) { throw "ROLLBACK_COMMAND_FAILED" }',
        '$p=(Get-ItemProperty -LiteralPath "HKLM:\SYSTEM\CurrentControlSet\Services\W32Time\Parameters").NtpServer',
        'if ($p -ne "time.windows.com,0x9") { throw "ROLLBACK_READBACK_FAILED" }',
        'w32tm.exe /query /configuration',
        '# No forced clock rewind, service restart or resync. Review full configuration against backup.'
    )
    [IO.File]::WriteAllLines((Join-Path $script:root 'manual-rollback.txt'),[string[]]$lines,$script:utf8)
}
function Restore-Poll($Original) {
    $script:status.rollback='FAILED_OR_UNVERIFIED'
    try {
        $mg=Get-Management
        Check-Preflight (Get-State) $mg
        $current=Get-PollSnapshot 'rollback-before'
        if($current.state.peers -ceq $script:pollNew){
            Require-Ok (Set-PollPeer $script:pollOld 'rollback-peer') 'ROLLBACK_COMMAND_FAILED'
        }elseif($current.state.peers -cne $script:pollOld){throw 'EXTERNAL_PEER_CHANGE_NO_OVERWRITE'}
        $after=Get-PollSnapshot 'rollback-after'
        if(-not (Same-PollSnapshot $Original $after $script:pollOld)){throw 'ROLLBACK_CONFIG_MISMATCH'}
        $script:status.rollback='VERIFIED'
        Note 'ORIGINAL_POLL_CONFIGURATION_RESTORED'
    }catch{
        $script:status.rollback_error=$_.Exception.Message
        Note ('ROLLBACK_UNVERIFIED '+$_.Exception.Message)
    }
}
function Has-PollFields($Q) {
    if($Q.source_exit -ne 0 -or $Q.status_exit -ne 0 -or $null -eq $Q.sync){return $false}
    foreach($k in @('leap','stratum','last_error','reference_id','age_s','last_sync_text')){
        if($null -eq $Q.sync[$k]){return $false}
    }
    return $true
}
function Test-FreshPoll($Before,$After,[double]$BeforeQpc,[double]$ChangeQpc,[double]$AfterQpc) {
    if(-not (Has-PollFields $Before) -or -not (Has-PollFields $After)){return $false}
    $elapsed=$AfterQpc-$BeforeQpc
    $sinceChange=$AfterQpc-$ChangeQpc
    if($elapsed -lt 0 -or $sinceChange -lt 0){return $false}
    # Require a different last-successful-sync timestamp and a sufficiently large age reset within the intervention window.
    # QPC is independent of wall-clock steps. No stale successful status reuse.
    return ($Before.sync.last_sync_text -cne $After.sync.last_sync_text -and $After.sync.age_s -ge 0 -and $After.sync.age_s -le ($sinceChange+2) -and ($Before.sync.age_s+$elapsed-$After.sync.age_s) -ge 3)
}
function Set-PollHold([string]$Reason) {
    $script:status.result='WINDOWS_POLL_CHANGE_HOLD'
    $script:status.hold_reason=$Reason
    Note ("POLL_HOLD="+$Reason)
}
function Invoke-PollExperiment($Original,$Mgmt) {
    try{Check-Preflight $Original.state $Mgmt}
    catch{Set-PollHold $_.Exception.Message;return}
    if($Original.state.state -ne 'Running' -or $Original.state.peers -cne $script:pollOld){
        Set-PollHold 'EXPECTED_RUNNING_0X9_NOT_PRESENT_NO_CHANGE';return
    }
    $refs=@(Measure-Refs 'poll-before')
    if(-not (Check-Offsets $refs)){Set-PollHold 'EXTERNAL_REFERENCE_NOT_IN_SAFE_RANGE_NO_CHANGE';return}
    $before=Query-Time 'poll-before'
    $beforeQpc=Poll-Now
    if(-not (Has-PollFields $before)){Set-PollHold 'BASELINE_SYNC_FIELDS_UNAVAILABLE_NO_CHANGE';return}
    if(Check-Sync $before $Original.state){Set-PollHold 'ALREADY_SYNCHRONIZED_NO_CHANGE';return}
    $latest=Get-PollSnapshot 'poll-preapply'
    if(-not (Same-PollSnapshot $Original $latest $script:pollOld)){Set-PollHold 'CONFIG_DRIFT_BEFORE_APPLY_NO_CHANGE';return}
    try{Check-Preflight $latest.state (Get-Management)}
    catch{Set-PollHold $_.Exception.Message;return}
    # Save restoration instructions before the first mutating command.
    Write-PollRollback
    $changeQpc=Poll-Now
    $script:status.change_qpc_s=$changeQpc
    $script:changed=$true
    $script:status.clock_correction_attempted=$true
    $script:status.mutation_attempted=$true
    Note 'APPLY_POLL_FLAG_0X9_TO_0X8'
    Require-Ok (Set-PollPeer $script:pollNew 'apply-peer') 'APPLY_COMMAND_FAILED'
    $applied=Get-PollSnapshot 'poll-applied'
    if(-not (Same-PollSnapshot $Original $applied $script:pollNew)){Set-PollHold 'CONFIG_CHANGE_NOT_ISOLATED';return}
    Note 'SINGLE_RESYNC_REQUEST'
    $res=Native 'w32tm.exe' @('/resync','/rediscover') 60 'poll-resync'
    $script:status.resync_exit=$res.exit
    # Exit zero or a localized success message is not a sync certificate.
    $fresh=$false
    for($i=1;$i -le 6;$i++){
        $q=Query-Time ("poll-settle-"+$i)
        $now=Poll-Now
        $ok=(Check-Sync $q $applied.state)
        $fresh=(Test-FreshPoll $before $q $beforeQpc $changeQpc $now)
        Save-Json ("poll-settle-"+$i+"-decision.json") @{qpc_s=$now;sync_ok=$ok;fresh=$fresh}
        Note ("SYNC_OBSERVATION=$i healthy=$ok fresh=$fresh")
        if($ok -and $fresh){break}
        if($i -lt 6){Poll-Wait 10}
    }
    if(-not ($ok -and $fresh)){Set-PollHold 'NO_FRESH_SERVICE_SYNC_AFTER_SINGLE_RESYNC';return}
    $results=@()
    foreach($phase in @('poll-after-1','poll-after-2')){
        if($phase -eq 'poll-after-2'){Note 'VERIFY_WINDOW_2_AFTER_30S';Poll-Wait 30}
        $rows=@(Measure-Refs $phase)
        $q=Query-Time $phase
        $now=Poll-Now
        $snap=Get-PollSnapshot $phase
        $row=@{phase=$phase;qpc_s=$now;offsets_pass=(Check-Offsets $rows);sync_pass=(Check-Sync $q $applied.state);fresh=(Test-FreshPoll $before $q $beforeQpc $changeQpc $now);config_isolated=(Same-PollSnapshot $Original $snap $script:pollNew)}
        $results+=$row
        Note ("POLL_WINDOW="+$phase+" offsets="+$row.offsets_pass+" sync="+$row.sync_pass+" fresh="+$row.fresh+" isolated="+$row.config_isolated)
    }
    Save-Json 'poll-verify-summary.json' $results
    if(@($results|Where-Object {-not $_.offsets_pass -or -not $_.sync_pass -or -not $_.fresh -or -not $_.config_isolated}).Count){Set-PollHold 'POST_CHANGE_GATE_FAILED';return}
    $script:status.result='WINDOWS_POLL_CHANGE_CANDIDATE_REVIEW_REQUIRED'
}
function Complete-Poll($Original) {
    $candidate=($script:status.result -eq 'WINDOWS_POLL_CHANGE_CANDIDATE_REVIEW_REQUIRED' -and $script:changed -and -not $script:status.error)
    if($candidate){
        try{
            $final=Get-PollSnapshot 'poll-final'
            if(-not (Same-PollSnapshot $Original $final $script:pollNew)){Set-PollHold 'FINAL_CONFIG_DRIFT';$candidate=$false}
        }catch{$script:status.error=$_.Exception.Message;$candidate=$false}
    }
    if(-not $candidate -and $script:changed){Restore-Poll $Original}
    $hold=($script:status.result -eq 'WINDOWS_POLL_CHANGE_HOLD' -and -not $script:status.error -and ((-not $script:changed -and $script:status.rollback -eq 'NOT_NEEDED') -or ($script:changed -and $script:status.rollback -eq 'VERIFIED')))
    $complete=($candidate -or $hold)
    $script:status.execution_status=if($complete){'COMPLETE'}else{'INCOMPLETE'}
    $script:status.acceptance_status=if($candidate){'CANDIDATE_REVIEW_REQUIRED'}else{'HOLD'}
    $script:status.owner_environment_acceptance=$false
    $script:status.flag_retained=$candidate
    if(-not $complete){$script:status.result='WINDOWS_POLL_CHANGE_INCOMPLETE'}
    try{Pack}
    catch{
        # Do not leave a permanent change accepted without evidence.
        $script:status.archive_error=$_.Exception.Message
        if($candidate){Restore-Poll $Original}
        $script:status.result='WINDOWS_POLL_CHANGE_INCOMPLETE'
        $script:status.execution_status='INCOMPLETE'
        $script:status.acceptance_status='HOLD'
        $script:status.flag_retained=$false
        try{Save-Json 'status.json' $script:status}catch{}
        throw 'POLL_EVIDENCE_PACK_FAILED; review local directory and rollback state'
    }
    Write-Host "EXECUTION_STATUS=$($script:status.execution_status)"
    Write-Host "ACCEPTANCE_STATUS=$($script:status.acceptance_status)"
    Write-Host $script:status.result
    Write-Host "ROLLBACK=$($script:status.rollback)"
    Write-Host 'NEXT_ACTION=UPLOAD_EVIDENCE_FOR_REVIEW; NO_AUTOMATIC_RETRY; WSL2_GATE_HOLD'
    if(-not $complete){throw 'WINDOWS_POLL_EXECUTION_INCOMPLETE; review evidence and rollback'}
}
function Invoke-PollLifecycle {
    $original=$null
    $script:status.mode='POLL_CHANGE_0X9_TO_0X8'
    $script:status.mutation_attempted=$false
    try{
        $state=Get-State
        Write-Backup $state
        Write-PollRollback
        Note "BACKUP_SAVED=$script:root"
        $mg=Get-Management
        Save-Json 'poll-management.json' $mg
        try{Save-Json 'poll-time-events-before.json' @(Get-WinEvent -FilterHashtable @{LogName='System';ProviderName='Microsoft-Windows-Time-Service'} -MaxEvents 50|Select-Object RecordId,TimeCreated,Id,Message)}
        catch{Save-Json 'poll-time-events-before-error.json' @{error=$_.Exception.Message}}
        $original=Get-PollSnapshot 'poll-original'
        if(-not (Same-Config $state $original.state) -or $state.state -ne $original.state.state){Set-PollHold 'BACKUP_STATE_CHANGED_NO_CHANGE'}
        else{Invoke-PollExperiment $original $mg}
    }catch{
        $script:status.error=$_.Exception.Message
        Note ('POLL_EXECUTION_ERROR '+$_.Exception.Message)
    }finally{
        try{Save-Json 'poll-time-events.json' @(Get-WinEvent -FilterHashtable @{LogName='System';ProviderName='Microsoft-Windows-Time-Service'} -MaxEvents 50|Select-Object RecordId,TimeCreated,Id,Message)}
        catch{Save-Json 'poll-time-events-error.json' @{error=$_.Exception.Message}}
        Complete-Poll $original
    }
}

# R10 lifecycle experiment: typed SCM readback and exact supported restoration.
function Initialize-TriggerApi {
    if ('Ch15TriggerNative' -as [type]) {return}
    Add-Type -TypeDefinition @'
using System;
using System.ComponentModel;
using System.Runtime.InteropServices;
public static class Ch15TriggerNative {
    [StructLayout(LayoutKind.Sequential)] struct Info { public uint Count; public IntPtr Triggers, Reserved; }
    [StructLayout(LayoutKind.Sequential)] struct Trigger { public uint Type, Action; public IntPtr Subtype; public uint DataCount; public IntPtr Data; }
    [DllImport("advapi32.dll", CharSet=CharSet.Unicode, SetLastError=true)] static extern IntPtr OpenSCManager(string a,string b,uint access);
    [DllImport("advapi32.dll", CharSet=CharSet.Unicode, SetLastError=true)] static extern IntPtr OpenService(IntPtr scm,string name,uint access);
    [DllImport("advapi32.dll", SetLastError=true)] static extern bool CloseServiceHandle(IntPtr h);
    [DllImport("advapi32.dll", EntryPoint="QueryServiceConfig2W", SetLastError=true)] static extern bool Query(IntPtr h,uint level,IntPtr data,uint size,out uint needed);
    [DllImport("advapi32.dll", EntryPoint="ChangeServiceConfig2W", SetLastError=true)] static extern bool Change(IntPtr h,uint level,ref Info info);
    static void Fail() { throw new Win32Exception(Marshal.GetLastWin32Error()); }
    public static string[] Read(string name) {
        IntPtr scm=OpenSCManager(null,null,1), h=IntPtr.Zero, mem=IntPtr.Zero;
        if(scm==IntPtr.Zero) Fail();
        try {
            h=OpenService(scm,name,1); if(h==IntPtr.Zero) Fail();
            uint n; bool ok=Query(h,8,IntPtr.Zero,0,out n);
            if(ok || Marshal.GetLastWin32Error()!=122 || n==0 || n>65536) throw new InvalidOperationException("TRIGGER_QUERY_SIZE");
            mem=Marshal.AllocHGlobal((int)n); if(!Query(h,8,mem,n,out n)) Fail();
            Info x=(Info)Marshal.PtrToStructure(mem,typeof(Info));
            if(x.Count>64 || (x.Count>0 && x.Triggers==IntPtr.Zero)) throw new InvalidOperationException("TRIGGER_QUERY_COUNT");
            string[] result=new string[x.Count];
            for(int i=0;i<result.Length;i++) {
                Trigger t=(Trigger)Marshal.PtrToStructure(IntPtr.Add(x.Triggers,i*Marshal.SizeOf(typeof(Trigger))),typeof(Trigger));
                if(t.Subtype==IntPtr.Zero) throw new InvalidOperationException("TRIGGER_NO_SUBTYPE");
                Guid g=(Guid)Marshal.PtrToStructure(t.Subtype,typeof(Guid));
                result[i]=t.Type+":"+t.Action+":"+g.ToString("D")+":"+t.DataCount;
            }
            return result;
        } finally {if(mem!=IntPtr.Zero)Marshal.FreeHGlobal(mem);if(h!=IntPtr.Zero)CloseServiceHandle(h);CloseServiceHandle(scm);}
    }
    // Only the exact known, data-free domain trigger configurations may be restored.
    public static void RestoreDomain(string name,string[] rows) {
        const string start="3:1:1ce20aba-9851-4421-9430-1ddeb766e809:0";
        const string stop="3:2:ddaf516e-58c2-4866-9574-c3b615d42ea1:0";
        if(rows==null || rows.Length<1 || rows.Length>2 || Array.IndexOf(rows,start)<0 || (rows.Length==2 && Array.IndexOf(rows,stop)<0)) throw new InvalidOperationException("UNSUPPORTED_ORIGINAL_TRIGGER");
        IntPtr scm=OpenSCManager(null,null,1),h=IntPtr.Zero,mem=IntPtr.Zero;
        if(scm==IntPtr.Zero)Fail();
        IntPtr[] guids=new IntPtr[rows.Length];
        try {
            h=OpenService(scm,name,2);if(h==IntPtr.Zero)Fail();
            int size=Marshal.SizeOf(typeof(Trigger));
            mem=Marshal.AllocHGlobal(size*rows.Length);
            for(int i=0;i<rows.Length;i++){
                string[] p=rows[i].Split(':'); guids[i]=Marshal.AllocHGlobal(16);
                Marshal.StructureToPtr(new Guid(p[2]),guids[i],false);
                Trigger t=new Trigger{Type=3,Action=UInt32.Parse(p[1]),Subtype=guids[i],DataCount=0,Data=IntPtr.Zero};
                Marshal.StructureToPtr(t,IntPtr.Add(mem,i*size),false);
            }
            Info x=new Info{Count=(uint)rows.Length,Triggers=mem,Reserved=IntPtr.Zero};
            if(!Change(h,8,ref x))Fail();
        } finally {foreach(IntPtr p in guids)if(p!=IntPtr.Zero)Marshal.FreeHGlobal(p);if(mem!=IntPtr.Zero)Marshal.FreeHGlobal(mem);if(h!=IntPtr.Zero)CloseServiceHandle(h);CloseServiceHandle(scm);}
    }
}
'@
}
$script:domainStart='3:1:1ce20aba-9851-4421-9430-1ddeb766e809:0'
$script:domainStop='3:2:ddaf516e-58c2-4866-9574-c3b615d42ea1:0'
$script:networkTriggers=@('2:1:4f27f2de-14e2-430b-a549-7cd48cbc8245:0','2:2:cc4ba62a-162e-4648-847a-b6bdf993e335:0')
function Supported-Domain($Rows) {
    return (@($Rows).Count -in @(1,2) -and $script:domainStart -cin @($Rows) -and (@($Rows).Count -eq 1 -or $script:domainStop -cin @($Rows)))
}
function Same-Triggers($A,$B) {return ((@($A) -join '|') -ceq (@($B) -join '|'))}
function Network-Triggers($Rows) {return (@($Rows).Count -eq 2 -and $script:networkTriggers[0] -cin @($Rows) -and $script:networkTriggers[1] -cin @($Rows))}
function Read-LifeTriggers {Initialize-TriggerApi;return [Ch15TriggerNative]::Read('W32Time')}
function Restore-LifeTriggers($Rows) {Initialize-TriggerApi;[Ch15TriggerNative]::RestoreDomain('W32Time',[string[]]$Rows)}
function Read-LifeTasks([string]$Phase) {
    $tasks=@(Get-ScheduledTask -TaskPath '\Microsoft\Windows\Time Synchronization\' -ErrorAction Stop | Sort-Object TaskName)
    if(-not $tasks.Count){throw 'TASK_BACKUP_UNAVAILABLE'}
    $rows=@();$i=0
    foreach($t in $tasks){
        $xml=Export-ScheduledTask -TaskName $t.TaskName -TaskPath $t.TaskPath -ErrorAction Stop
        if(-not $xml){throw 'TASK_XML_EMPTY'}
        $i++
        [IO.File]::WriteAllText((Join-Path $script:root "$Phase-task-$i.xml"),[string]$xml,[Text.Encoding]::Unicode)
        $rows+= [ordered]@{name=$t.TaskName;path=$t.TaskPath;enabled=[bool]$t.Settings.Enabled;xml=[string]$xml}
        try{Save-Json "$Phase-task-$i-runtime.json" (Get-ScheduledTaskInfo -TaskName $t.TaskName -TaskPath $t.TaskPath -ErrorAction Stop)}
        catch{Save-Json "$Phase-task-$i-runtime-error.json" @{error=$_.Exception.Message}}
    }
    return $rows
}
function Life-Snapshot([string]$Phase) {
    $s=Get-State
    $rows=@(Read-PollRegistry)
    $qc=Native 'sc.exe' @('qc','W32Time') 15 ($Phase+'-qc');Require-Ok $qc 'SERVICE_CONFIG_QUERY_FAILED'
    $raw=Native 'sc.exe' @('qtriggerinfo','W32Time') 15 ($Phase+'-trigger');Require-Ok $raw 'TRIGGER_QUERY_FAILED'
    $tr=@(Read-LifeTriggers)
    $tasks=@(Read-LifeTasks $Phase)
    $snap=@{state=$s;registry_json=(ConvertTo-Json -InputObject $rows -Depth 10 -Compress);qc=$qc.stdout;triggers=$tr;tasks_json=(ConvertTo-Json -InputObject $tasks -Depth 10 -Compress)}
    Save-Json ($Phase+'-snapshot.json') $snap
    return $snap
}
function Same-LifeConfig($A,$B) {
    return ((Same-Config $A.state $B.state) -and $A.registry_json -ceq $B.registry_json -and $A.qc -ceq $B.qc -and $A.tasks_json -ceq $B.tasks_json)
}
function Life-History([string]$Phase) {
    # Only read logs; never enable an event channel or alter tasks.
    try{
        $name=(Get-Service W32Time).DisplayName
        $scm=@(Get-WinEvent -FilterHashtable @{LogName='System';ProviderName='Service Control Manager';Id=7035,7036,7040,7000,7001,7023,7024,7031,7034} -MaxEvents 2000 -ErrorAction Stop | Where-Object {$_.ToXml() -match ('W32Time|'+[regex]::Escape($name))} | Select-Object RecordId,TimeCreated,Id,Message)
        Save-Json ($Phase+'-scm.json') $scm
    }catch{Save-Json ($Phase+'-scm-error.json') @{error=$_.Exception.Message}}
    try{Save-Json ($Phase+'-boot.json') @(Get-WinEvent -FilterHashtable @{LogName='System';ProviderName='Microsoft-Windows-Kernel-General';Id=12,13} -MaxEvents 12|Select-Object RecordId,TimeCreated,Id,Message)}
    catch{Save-Json ($Phase+'-boot-error.json') @{error=$_.Exception.Message}}
    try{Save-Json ($Phase+'-task-events.json') @(Get-WinEvent -FilterHashtable @{LogName='Microsoft-Windows-TaskScheduler/Operational'} -MaxEvents 2000 -ErrorAction Stop|Where-Object {$_.ToXml() -match 'Time Synchronization'}|Select-Object RecordId,TimeCreated,Id,Message)}
    catch{Save-Json ($Phase+'-task-events-error.json') @{error=$_.Exception.Message}}
}
function Life-Hold([string]$Reason) {
    $script:status.result='WINDOWS_LIFECYCLE_HOLD';$script:status.hold_reason=$Reason;Note ("LIFECYCLE_HOLD="+$Reason)
}
function Apply-LifeTrigger {Require-Ok (Native 'sc.exe' @('triggerinfo','W32Time','start/networkon','stop/networkoff') 30 'life-apply') 'TRIGGER_APPLY_FAILED'}
function Restore-Life($Original) {
    $script:status.rollback='FAILED_OR_UNVERIFIED'
    try{
        Check-Preflight (Get-State) (Get-Management)
        $cur=Life-Snapshot 'life-rollback-before'
        if(-not (Same-LifeConfig $Original $cur)){throw 'EXTERNAL_CONFIG_CHANGE_NO_OVERWRITE'}
        if(Network-Triggers $cur.triggers){Restore-LifeTriggers $Original.triggers}
        elseif(-not (Same-Triggers $cur.triggers $Original.triggers)){throw 'UNEXPECTED_TRIGGER_NO_OVERWRITE'}
        if($Original.state.state -eq 'Stopped' -and (Get-State).state -ne 'Stopped'){Stop-Time}
        if($Original.state.state -eq 'Running' -and (Get-State).state -ne 'Running'){Start-Time}
        $after=Life-Snapshot 'life-rollback-after'
        if(-not (Same-LifeConfig $Original $after) -or -not (Same-Triggers $Original.triggers $after.triggers) -or $after.state.state -ne $Original.state.state){throw 'LIFECYCLE_ROLLBACK_MISMATCH'}
        $script:status.rollback='VERIFIED';Note 'ORIGINAL_TRIGGER_AND_SERVICE_STATE_RESTORED'
    }catch{$script:status.rollback_error=$_.Exception.Message;Note ('ROLLBACK_UNVERIFIED '+$_.Exception.Message)}
}
function Write-LifeRollback {
    $lines=@(
      '# Elevated PowerShell: only if rollback is needed. Keep the original run directory intact.',
      '# Do not import the entire registry or change tasks. No UTC rewind.',
      '# Run the following commands from the ORIGINAL evidence directory:',
      '$dir=(Get-Location).Path',
      '$receipt=Get-Content (Join-Path $dir "source-receipt.json") -Raw | ConvertFrom-Json',
      '$src=Join-Path $dir "executed-source.ps1"',
      'if ((Get-FileHash $src -Algorithm SHA256).Hash.ToLowerInvariant() -ne $receipt.sha256) { throw "SOURCE_HASH_MISMATCH" }',
      '. $src -LibraryOnly',
      '$script:root=Join-Path $dir ("manual-rollback-"+[Guid]::NewGuid().ToString("N"))',
      'New-Item -ItemType Directory -Path $script:root | Out-Null',
      '$original=Get-Content (Join-Path $dir "life-original-snapshot.json") -Raw | ConvertFrom-Json',
      '$script:status=@{rollback="NOT_NEEDED"}',
      'if (-not (Supported-Domain $original.triggers)) { throw "UNSUPPORTED_ORIGINAL_TRIGGER" }',
      'Restore-Life $original',
      'Save-Json "manual-rollback-result.json" $script:status',
      'if ($script:status.rollback -ne "VERIFIED") { throw "ROLLBACK_UNVERIFIED" }'
    )
    [IO.File]::WriteAllLines((Join-Path $script:root 'manual-rollback.txt'),[string[]]$lines,$script:utf8)
}
function Invoke-LifeExperiment($Original,$Mgmt) {
    try{Check-Preflight $Original.state $Mgmt}catch{Life-Hold $_.Exception.Message;return}
    if($Original.state.start -ne 3 -or $Original.state.peers -cne 'time.windows.com,0x9' -or -not (Supported-Domain $Original.triggers)){Life-Hold 'UNSUPPORTED_ORIGINAL_LIFECYCLE_NO_CHANGE';return}
    $refs=@(Measure-Refs 'life-before')
    if(-not (Check-Offsets $refs -ReachableOnly) -or [Math]::Abs($refs[0].median_s-$refs[1].median_s) -gt .2 -or $refs[0].max_abs_s -gt 30 -or $refs[1].max_abs_s -gt 30){Life-Hold 'EXTERNAL_REFERENCE_UNSAFE_NO_CHANGE';return}
    $pre=Life-Snapshot 'life-preapply'
    if(-not (Same-LifeConfig $Original $pre) -or -not (Same-Triggers $Original.triggers $pre.triggers) -or $pre.state.state -ne $Original.state.state){Life-Hold 'CONFIG_DRIFT_NO_CHANGE';return}
    try{Check-Preflight $pre.state (Get-Management)}catch{Life-Hold $_.Exception.Message;return}
    Write-LifeRollback
    $script:changed=$true;$script:status.mutation_attempted=$true
    $script:status.clock_correction_attempted=$true # service may synchronize as a side effect
    Note 'APPLY_NETWORK_TRIGGER_ONLY'
    Apply-LifeTrigger
    $applied=Life-Snapshot 'life-applied'
    if(-not (Same-LifeConfig $Original $applied) -or -not (Network-Triggers $applied.triggers)){Life-Hold 'TRIGGER_CHANGE_NOT_ISOLATED';return}
    if($applied.state.state -ne 'Running'){Note 'START_EXISTING_W32TIME_ONCE';Start-Time}
    $start=Poll-Now
    $rows=@()
    # Observe a bounded 60s minimum, no forced network disconnect/reboot/resync.
    foreach($i in 0..6){
        if($i -gt 0){Poll-Wait 10}
        $s=Get-State
        $rows+=@{qpc_s=(Poll-Now);state=$s.state}
        Save-Json 'life-service-observations.json' $rows
        if($s.state -ne 'Running'){Life-Hold 'SERVICE_STOPPED_DURING_OBSERVATION';return}
    }
    if((Poll-Now)-$start -lt 59.9){Life-Hold 'OBSERVATION_TOO_SHORT';return}
    $external=@(Measure-Refs 'life-after')
    $q=Query-Time 'life-after'
    $script:status.sync_healthy=(Check-Sync $q $Original.state)
    $script:status.external_offsets_pass=(Check-Offsets $external)
    $after=Life-Snapshot 'life-after'
    if(-not (Same-LifeConfig $Original $after) -or -not (Network-Triggers $after.triggers) -or $after.state.state -ne 'Running'){Life-Hold 'POST_LIFECYCLE_GATE_FAILED';return}
    if(-not $script:status.external_offsets_pass){Life-Hold 'POST_EXTERNAL_OFFSET_GATE_FAILED';return}
    # Lifecycle candidate is independent from actual NTP synchronization acceptance.
    $script:status.result='WINDOWS_LIFECYCLE_CANDIDATE_REVIEW_REQUIRED'
}
function Complete-Life($Original) {
    $candidate=($script:status.result -eq 'WINDOWS_LIFECYCLE_CANDIDATE_REVIEW_REQUIRED' -and $script:changed -and -not $script:status.error)
    if($candidate){
        try{$final=Life-Snapshot 'life-final';if(-not (Same-LifeConfig $Original $final) -or -not (Network-Triggers $final.triggers) -or $final.state.state -ne 'Running'){Life-Hold 'FINAL_LIFECYCLE_DRIFT';$candidate=$false}}
        catch{$script:status.error=$_.Exception.Message;$candidate=$false}
    }
    if(-not $candidate -and $script:changed){Restore-Life $Original}
    $hold=($script:status.result -eq 'WINDOWS_LIFECYCLE_HOLD' -and -not $script:status.error -and ((-not $script:changed -and $script:status.rollback -eq 'NOT_NEEDED') -or ($script:changed -and $script:status.rollback -eq 'VERIFIED')))
    $complete=($candidate -or $hold)
    $script:status.execution_status=if($complete){'COMPLETE'}else{'INCOMPLETE'}
    $script:status.acceptance_status=if($candidate){'LIFECYCLE_CANDIDATE_REVIEW_REQUIRED'}else{'HOLD'}
    $script:status.trigger_retained=$candidate
    $script:status.owner_environment_acceptance=$false
    $script:status.reboot_persistence='NOT_RUN'
    $script:status.network_transition='NOT_RUN'
    if(-not $complete){$script:status.result='WINDOWS_LIFECYCLE_INCOMPLETE'}
    try{Pack}catch{
        $script:status.archive_error=$_.Exception.Message
        if($candidate){Restore-Life $Original}
        $script:status.result='WINDOWS_LIFECYCLE_INCOMPLETE';$script:status.execution_status='INCOMPLETE';$script:status.acceptance_status='HOLD';$script:status.trigger_retained=$false
        try{Save-Json 'status.json' $script:status}catch{}
        throw 'LIFECYCLE_EVIDENCE_PACK_FAILED'
    }
    Write-Host "EXECUTION_STATUS=$($script:status.execution_status)"
    Write-Host "ACCEPTANCE_STATUS=$($script:status.acceptance_status)"
    Write-Host $script:status.result
    Write-Host "ROLLBACK=$($script:status.rollback)"
    Write-Host "W32TIME_SYNC_HEALTHY=$($script:status.sync_healthy)"
    Write-Host 'NEXT_ACTION=UPLOAD_EVIDENCE_FOR_REVIEW; NO_AUTOMATIC_RETRY; WSL2_GATE_HOLD'
    if(-not $complete){throw 'WINDOWS_LIFECYCLE_EXECUTION_INCOMPLETE'}
}
function Invoke-LifeLifecycle {
    $original=$null;$script:status.mode='NETWORK_TRIGGER_CHANGE';$script:status.mutation_attempted=$false
    try{
        $state=Get-State
        Write-Backup $state
        $mg=Get-Management;Save-Json 'life-management.json' $mg
        Life-History 'life-before'
        $original=Life-Snapshot 'life-original'
        if(-not (Same-Config $state $original.state) -or $state.state -ne $original.state.state){Life-Hold 'BACKUP_STATE_CHANGED_NO_CHANGE'}
        else{Invoke-LifeExperiment $original $mg}
    }catch{$script:status.error=$_.Exception.Message;Note ('LIFECYCLE_EXECUTION_ERROR '+$_.Exception.Message)}
    finally{Life-History 'life-after';Complete-Life $original}
}

# Owner PC supervised repair. Reuse existing native operations and archive.
function Owner-Static($A,$B,[string]$ExpectedPeer) {
    if($B.state.peers -cne $ExpectedPeer -or $A.state.start -ne $B.state.start -or
       $A.state.delayed -ne $B.state.delayed -or $A.state.type -cne $B.state.type -or
       $A.state.ntp_enabled -ne $B.state.ntp_enabled -or $A.qc -cne $B.qc -or
       $A.tasks_json -cne $B.tasks_json -or -not (Same-Triggers $A.triggers $B.triggers)){return $false}
    try {
        $x=Owner-Registry $A.registry_json $A.state.peers
        $y=Owner-Registry $B.registry_json $ExpectedPeer
        return ($x -ceq $y)
    }catch{return $false}
}
function Owner-Registry([string]$Raw,[string]$Peer) {
    $rows=@(ConvertFrom-Json -InputObject $Raw -ErrorAction Stop)
    $root='HKEY_LOCAL_MACHINE\SYSTEM\CurrentControlSet\Services\W32Time'
    $seen=@{};$peers=0
    foreach($r in $rows){
        $key=$r.key+'|'+$r.name
        if($seen.ContainsKey($key)){throw 'DUPLICATE_REGISTRY_ROW'}
        $seen[$key]=$true
        if($key -ceq ($root+'\Parameters|NtpServer')){
            if($r.kind -cne 'String' -or (ConvertFrom-Json -InputObject $r.value_json) -cne $Peer){throw 'PEER_ROW_INVALID'}
            $r.value_json='"time.windows.com,0x9"';$peers++
        }elseif($key -ceq ($root+'\Config|LastKnownGoodTime')){
            $v=0L
            if($r.kind -cne 'QWord' -or -not [long]::TryParse([string]$r.value_json,[ref]$v) -or $v -lt 0){throw 'RUNTIME_QWORD_INVALID'}
            $r.value_json='0'
        }elseif($key -ceq ($root+'\Config\Status|LastGoodSampleInfo')){
            $v=ConvertFrom-Json -InputObject $r.value_json
            if($r.kind -cne 'String' -or $v -isnot [string] -or $v -cnotmatch '^[0-9]{1,19};time\.windows\.com,0x[89]
if((([int][bool]$VerifyOnly+[int][bool]$Approved+[int][bool]$PollChangeApproved+[int][bool]$LifecycleApproved+[int][bool]$OwnerRecoveryApproved) -ne 1) -or $SourcePin -notmatch '^[0-9a-f]{40}$' -or $SourceSha256 -notmatch '^[0-9a-f]{64}$' -or (Get-FileHash $PSCommandPath -Algorithm SHA256).Hash.ToLowerInvariant() -ne $SourceSha256){throw 'APPROVAL_OR_SOURCE_HASH_INVALID'}
$principal=New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
if(-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)){throw 'ELEVATED_POWERSHELL_REQUIRED'}
$mutex=New-Object Threading.Mutex($false,'Global\Ch15WindowsTimeRecovery')
$owned=$false
try{
    $owned=$mutex.WaitOne(0)
    if(-not $owned){throw 'ANOTHER_RECOVERY_RUNNING'}
    $script:root=Join-Path $OutputRoot ([Guid]::NewGuid().ToString('N'))
    New-Item -ItemType Directory -Path $script:root -Force|Out-Null
    $script:status=@{result='WINDOWS_TIME_INCOMPLETE';source_pin=$SourcePin;source_sha256=$SourceSha256;clock_correction_attempted=$false;rollback='NOT_NEEDED';owner_environment_acceptance=$false}
    if($OwnerRecoveryApproved){
        Copy-Item -LiteralPath $PSCommandPath -Destination (Join-Path $script:root 'executed-source.ps1')
        Save-Json 'source-receipt.json' @{pin=$SourcePin;sha256=$SourceSha256;owner_recovery_approved=$true}
        Invoke-OwnerRecovery
        return
    }
    if($LifecycleApproved){
        Copy-Item -LiteralPath $PSCommandPath -Destination (Join-Path $script:root 'executed-source.ps1')
        Save-Json 'source-receipt.json' @{pin=$SourcePin;sha256=$SourceSha256;lifecycle_approved=$true}
        Invoke-LifeLifecycle
        return
    }
    if($PollChangeApproved){
        Copy-Item -LiteralPath $PSCommandPath -Destination (Join-Path $script:root 'executed-source.ps1')
        Save-Json 'source-receipt.json' @{pin=$SourcePin;sha256=$SourceSha256;poll_change_approved=$true;approved=$false;verify_only=$false}
        Invoke-PollLifecycle
        return
    }
    $original=$null
    try{
        Copy-Item -LiteralPath $PSCommandPath -Destination (Join-Path $script:root 'executed-source.ps1')
        Save-Json 'source-receipt.json' @{pin=$SourcePin;sha256=$SourceSha256;approved=[bool]$Approved;verify_only=[bool]$VerifyOnly}
        $original=Get-State
        $script:status.verify_only=[bool]$VerifyOnly
        if($VerifyOnly){
            Save-Json 'before-state.json' $original
            Invoke-VerifyOnly $original
        }else{
            Write-Backup $original
            Note "BACKUP_SAVED=$script:root"
            $mgmt=Get-Management;Save-Json 'management.json' $mgmt
            [void](Native 'wsl.exe' @('--list','--verbose') 20 'wsl-inventory')
            Invoke-Repair $original $mgmt
        }
    }catch{
        $script:status.error=$_.Exception.Message
        Note ('RECOVERY_NOT_ACCEPTED '+$_.Exception.Message)
    }finally{
        if($script:status.result -ne 'WINDOWS_TIME_CANDIDATE_REVIEW_REQUIRED' -and $script:changed){
            try{Restore-State $original;$script:status.rollback='VERIFIED'}
            catch{$script:status.rollback='FAILED_OR_UNVERIFIED';$script:status.rollback_error=$_.Exception.Message}
        }
        try{Save-Json 'final-state.json' (Get-State)}catch{$script:status.final_state_error=$_.Exception.Message}
        try{[void](Native 'sc.exe' @('qtriggerinfo','W32Time') 15 'service-triggers-after')}catch{}
        try{Save-Json 'time-events.json' @(Get-WinEvent -FilterHashtable @{LogName='System';ProviderName='Microsoft-Windows-Time-Service'} -MaxEvents 30|Select-Object TimeCreated,Id,Message)}
        catch{Save-Json 'time-events-error.json' @{error=$_.Exception.Message}}
        Complete-Run
    }
}finally{
    if($owned){$mutex.ReleaseMutex()}
    $mutex.Dispose()
}
){throw 'RUNTIME_SAMPLE_INVALID'}
            $r.value_json='"0;time.windows.com,0x9"'
        }elseif($key -ceq ($root+'\TimeProviders\NtpClient|SpecialPollTimeRemaining')){
            if($r.kind -cne 'MultiString' -or -not $r.value_json.TrimStart().StartsWith('[')){throw 'RUNTIME_POLL_KIND_INVALID'}
            $v=@(ConvertFrom-Json -InputObject $r.value_json)
            if($v.Count -lt 1 -or $v.Count -gt 16 -or @($v|Where-Object {$_ -isnot [string] -or ($_ -cne '' -and $_ -cnotmatch '^time\.windows\.com,[0-9a-fA-F]{1,16}
if((([int][bool]$VerifyOnly+[int][bool]$Approved+[int][bool]$PollChangeApproved+[int][bool]$LifecycleApproved) -ne 1) -or $SourcePin -notmatch '^[0-9a-f]{40}$' -or $SourceSha256 -notmatch '^[0-9a-f]{64}$' -or (Get-FileHash $PSCommandPath -Algorithm SHA256).Hash.ToLowerInvariant() -ne $SourceSha256){throw 'APPROVAL_OR_SOURCE_HASH_INVALID'}
$principal=New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
if(-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)){throw 'ELEVATED_POWERSHELL_REQUIRED'}
$mutex=New-Object Threading.Mutex($false,'Global\Ch15WindowsTimeRecovery')
$owned=$false
try{
    $owned=$mutex.WaitOne(0)
    if(-not $owned){throw 'ANOTHER_RECOVERY_RUNNING'}
    $script:root=Join-Path $OutputRoot ([Guid]::NewGuid().ToString('N'))
    New-Item -ItemType Directory -Path $script:root -Force|Out-Null
    $script:status=@{result='WINDOWS_TIME_INCOMPLETE';source_pin=$SourcePin;source_sha256=$SourceSha256;clock_correction_attempted=$false;rollback='NOT_NEEDED';owner_environment_acceptance=$false}
    if($LifecycleApproved){
        Copy-Item -LiteralPath $PSCommandPath -Destination (Join-Path $script:root 'executed-source.ps1')
        Save-Json 'source-receipt.json' @{pin=$SourcePin;sha256=$SourceSha256;lifecycle_approved=$true}
        Invoke-LifeLifecycle
        return
    }
    if($PollChangeApproved){
        Copy-Item -LiteralPath $PSCommandPath -Destination (Join-Path $script:root 'executed-source.ps1')
        Save-Json 'source-receipt.json' @{pin=$SourcePin;sha256=$SourceSha256;poll_change_approved=$true;approved=$false;verify_only=$false}
        Invoke-PollLifecycle
        return
    }
    $original=$null
    try{
        Copy-Item -LiteralPath $PSCommandPath -Destination (Join-Path $script:root 'executed-source.ps1')
        Save-Json 'source-receipt.json' @{pin=$SourcePin;sha256=$SourceSha256;approved=[bool]$Approved;verify_only=[bool]$VerifyOnly}
        $original=Get-State
        $script:status.verify_only=[bool]$VerifyOnly
        if($VerifyOnly){
            Save-Json 'before-state.json' $original
            Invoke-VerifyOnly $original
        }else{
            Write-Backup $original
            Note "BACKUP_SAVED=$script:root"
            $mgmt=Get-Management;Save-Json 'management.json' $mgmt
            [void](Native 'wsl.exe' @('--list','--verbose') 20 'wsl-inventory')
            Invoke-Repair $original $mgmt
        }
    }catch{
        $script:status.error=$_.Exception.Message
        Note ('RECOVERY_NOT_ACCEPTED '+$_.Exception.Message)
    }finally{
        if($script:status.result -ne 'WINDOWS_TIME_CANDIDATE_REVIEW_REQUIRED' -and $script:changed){
            try{Restore-State $original;$script:status.rollback='VERIFIED'}
            catch{$script:status.rollback='FAILED_OR_UNVERIFIED';$script:status.rollback_error=$_.Exception.Message}
        }
        try{Save-Json 'final-state.json' (Get-State)}catch{$script:status.final_state_error=$_.Exception.Message}
        try{[void](Native 'sc.exe' @('qtriggerinfo','W32Time') 15 'service-triggers-after')}catch{}
        try{Save-Json 'time-events.json' @(Get-WinEvent -FilterHashtable @{LogName='System';ProviderName='Microsoft-Windows-Time-Service'} -MaxEvents 30|Select-Object TimeCreated,Id,Message)}
        catch{Save-Json 'time-events-error.json' @{error=$_.Exception.Message}}
        Complete-Run
    }
}finally{
    if($owned){$mutex.ReleaseMutex()}
    $mutex.Dispose()
}
)}).Count){throw 'RUNTIME_POLL_INVALID'}
            $r.value_json='["time.windows.com,0"]'
        }
    }
    if($peers -ne 1){throw 'PEER_ROW_MISSING'}
    return (ConvertTo-Json -InputObject $rows -Depth 10 -Compress)
}
function Owner-Service {
    $s=Get-CimInstance Win32_Service -Filter "Name='W32Time'" -OperationTimeoutSec 5
    if(-not $s){throw 'SERVICE_IDENTITY_UNAVAILABLE'}
    return @{state=[string]$s.State;pid=[long]$s.ProcessId}
}
function Owner-Live([long]$PidExpected) {
    $s=Owner-Service
    if($s.state -ne 'Running' -or $s.pid -le 0 -or $s.pid -ne $PidExpected){throw 'SERVICE_IDENTITY_CHANGED'}
}
function Owner-SafeRefs($Rows) {
    return ((Check-Offsets $Rows -ReachableOnly) -and [Math]::Abs($Rows[0].median_s-$Rows[1].median_s) -le .2 -and $Rows[0].max_abs_s -le 30 -and $Rows[1].max_abs_s -le 30)
}
function Owner-Restore($Original) {
    $script:status.rollback='FAILED_OR_UNVERIFIED'
    try{
        $cur=Life-Snapshot 'owner-rollback-before'
        Check-Preflight $cur.state (Get-Management)
        if($cur.state.peers -cnotin @($Original.state.peers,'time.windows.com,0x8') -or -not (Owner-Static $Original $cur $cur.state.peers)){throw 'FOREIGN_CONFIG_NO_OVERWRITE'}
        if($cur.state.peers -cne $Original.state.peers){
            if(-not $script:status.peer_attempted){throw 'PEER_OWNERSHIP_UNCONFIRMED'}
            Owner-Live $script:status.service_pid
            Require-Ok (Set-PollPeer $Original.state.peers 'owner-rollback-peer') 'PEER_ROLLBACK_FAILED'
        }
        if($Original.state.state -eq 'Stopped' -and (Get-State).state -ne 'Stopped'){
            if(-not $script:status.started_by_runner){throw 'START_OWNERSHIP_UNCONFIRMED_NO_STOP'}
            Owner-Live $script:status.service_pid
            $rest=Life-Snapshot 'owner-before-stop'
            if(-not (Owner-Static $Original $rest $Original.state.peers)){throw 'CONFIG_DRIFT_NO_STOP'}
            Stop-Time
        }
        $after=Life-Snapshot 'owner-restored'
        if($after.state.state -ne $Original.state.state -or -not (Owner-Static $Original $after $Original.state.peers)){throw 'OWNER_RESTORE_MISMATCH'}
        $script:status.rollback='VERIFIED'
    }catch{$script:status.rollback_error=$_.Exception.Message;Note ('ROLLBACK_UNVERIFIED '+$_.Exception.Message)}
}
function Owner-Run($Original,$Mgmt) {
    Check-Preflight $Original.state $Mgmt
    if($Original.state.peers -cnotin @('time.windows.com,0x9','time.windows.com,0x8')){throw 'UNEXPECTED_PEER_NO_CHANGE'}
    if(-not (Owner-Static $Original $Original $Original.state.peers)){throw 'ORIGINAL_REGISTRY_UNSUPPORTED'}
    $refs=@(Measure-Refs 'owner-before')
    if(-not (Owner-SafeRefs $refs)){throw 'EXTERNAL_REFERENCE_UNSAFE_NO_CHANGE'}
    $pre=Life-Snapshot 'owner-preapply'
    Check-Preflight $pre.state (Get-Management)
    if($pre.state.state -ne $Original.state.state -or -not (Owner-Static $Original $pre $Original.state.peers)){throw 'CONFIG_DRIFT_NO_CHANGE'}
    Write-PollRollback
    Add-Content -LiteralPath (Join-Path $script:root 'manual-rollback.txt') -Value ('# Original service state: '+$Original.state.state+'. Stop only if this run started the service and ownership/config are verified; no clock rewind.')
    $script:status.start_qpc_s=Poll-Now
    if($Original.state.state -eq 'Stopped'){
        # Do not infer ownership from an already-running service or retry a lost reply.
        if((Get-State).state -ne 'Stopped'){throw 'CONCURRENT_START_NO_CHANGE'}
        $script:changed=$true;$script:status.clock_correction_attempted=$true
        $script:status.start_attempts=1
        $res=Native 'sc.exe' @('start','W32Time') 25 'owner-start'
        $script:status.start_exit=$res.exit
        if($res.exit -eq 1056){$script:changed=$false;throw 'CONCURRENT_START_NO_OWNERSHIP'}
        Require-Ok $res 'OWNER_START_FAILED'
        $end=(Poll-Now)+20
        while((Get-State).state -eq 'StartPending' -and (Poll-Now) -lt $end){Poll-Wait 1}
        $svc=Owner-Service
        if($svc.state -ne 'Running' -or $svc.pid -le 0){throw 'OWNER_START_NOT_VERIFIED'}
        $script:status.service_pid=$svc.pid
        $script:status.started_by_runner=$true
    }else{
        $svc=Owner-Service
        if($svc.state -ne 'Running' -or $svc.pid -le 0){throw 'OWNER_SERVICE_NOT_RUNNING'}
        $script:status.service_pid=$svc.pid
    }
    $peer=$Original.state.peers
    $running=Life-Snapshot 'owner-running'
    if(-not (Owner-Static $Original $running $peer)){throw 'CONFIG_DRIFT_AFTER_START'}
    Owner-Live $script:status.service_pid
    $before=Query-Time 'owner-before-resync';$beforeQpc=Poll-Now
    if(Check-Sync $before $running.state){$refs=@(Measure-Refs "owner-running-reference")}
    if(-not (Owner-SafeRefs $refs)){throw "CURRENT_REFERENCE_UNSAFE_NO_CHANGE"}
    $needRepair=-not ((Check-Sync $before $running.state) -and (Check-Offsets $refs))
    $freshRequired=$false;$changeQpc=$beforeQpc
    if($needRepair){
        if($peer -cne 'time.windows.com,0x9'){throw 'ADAPTIVE_PEER_ALREADY_SET_NO_REPEAT'}
        if(-not (Has-PollFields $before)){throw 'SYNC_BASELINE_FIELDS_UNAVAILABLE'}
        Check-Preflight (Get-State) (Get-Management)
        Owner-Live $script:status.service_pid
        $latest=Life-Snapshot 'owner-before-peer'
        if(-not (Owner-Static $Original $latest $peer)){throw 'CONFIG_DRIFT_BEFORE_PEER'}
        $script:changed=$true;$script:status.peer_attempted=$true;$script:status.clock_correction_attempted=$true
        $changeQpc=Poll-Now
        Require-Ok (Set-PollPeer 'time.windows.com,0x8' 'owner-apply-peer') 'OWNER_PEER_APPLY_FAILED'
        $peer='time.windows.com,0x8';$applied=Life-Snapshot 'owner-applied'
        if(-not (Owner-Static $Original $applied $peer)){throw 'PEER_CHANGE_NOT_ISOLATED'}
        Owner-Live $script:status.service_pid
        $script:status.resync_attempts=1
        $res=Native 'w32tm.exe' @('/resync','/rediscover') 60 'owner-resync'
        $script:status.resync_exit=$res.exit
        Require-Ok $res 'OWNER_RESYNC_FAILED'
        $freshRequired=$true;$ok=$false
        foreach($i in 1..6){
            Owner-Live $script:status.service_pid
            $q=Query-Time "owner-settle-$i"
            $ok=(Check-Sync $q $applied.state) -and (Test-FreshPoll $before $q $beforeQpc $changeQpc (Poll-Now))
            if($ok){break}
            if($i -lt 6){Poll-Wait 10}
        }
        if(-not $ok){throw 'NO_FRESH_SERVICE_SYNC'}
    }
    foreach($i in 1..2){
        if($i -eq 2){Poll-Wait 30}
        Owner-Live $script:status.service_pid
        $ref=@(Measure-Refs "owner-after-$i")
        $q=Query-Time "owner-after-$i";$snap=Life-Snapshot "owner-after-$i"
        $fresh=if($freshRequired){Test-FreshPoll $before $q $beforeQpc $changeQpc (Poll-Now)}elseif($script:status.started_by_runner){$null -ne $q.sync.age_s -and $q.sync.age_s -le ((Poll-Now)-$script:status.start_qpc_s+2)}else{$true}
        $ok=(Check-Offsets $ref) -and (Check-Sync $q $snap.state) -and $fresh -and (Owner-Static $Original $snap $peer)
        Save-Json "owner-window-$i-decision.json" @{pass=$ok;fresh=$fresh;peer=$peer}
        if(-not $ok){throw 'OWNER_POST_SYNC_GATE_FAILED'}
        Owner-Live $script:status.service_pid
    }
    $script:status.retained_peer=$peer
    $script:status.result='WINDOWS_OWNER_SYNC_CANDIDATE_REVIEW_REQUIRED'
}
function Invoke-OwnerRecovery {
    $script:changed=$false
    $script:status.mode='OWNER_START_AND_ADAPTIVE_POLL'
    $script:status.start_attempts=0;$script:status.resync_attempts=0
    $script:status.started_by_runner=$false;$script:status.peer_attempted=$false
    $original=$null
    try{
        $s=Get-State;Write-Backup $s
        $original=Life-Snapshot 'owner-original'
        if(-not (Same-Config $s $original.state) -or $s.state -ne $original.state.state){throw 'BACKUP_STATE_CHANGED'}
        $m=Get-Management;Save-Json 'owner-management.json' $m
        Owner-Run $original $m
    }catch{
        $script:status.error=$_.Exception.Message
        $script:status.result='WINDOWS_OWNER_SYNC_HOLD'
        Note ('OWNER_HOLD='+$_.Exception.Message)
    }
    $candidate=$script:status.result -eq 'WINDOWS_OWNER_SYNC_CANDIDATE_REVIEW_REQUIRED'
    if(-not $candidate -and $script:changed){Owner-Restore $original}
    $script:status.execution_status=if($candidate -or $script:status.rollback -in @('VERIFIED','NOT_NEEDED')){'COMPLETE'}else{'INCOMPLETE'}
    $script:status.acceptance_status=if($candidate){'CANDIDATE_REVIEW_REQUIRED'}else{'HOLD'}
    $script:status.owner_environment_acceptance=$false
    try{Pack}catch{
        if($candidate -and $script:changed){Owner-Restore $original}
        $script:status.result='WINDOWS_OWNER_SYNC_INCOMPLETE';$script:status.execution_status='INCOMPLETE';$script:status.acceptance_status='HOLD'
        try{Save-Json 'status.json' $script:status}catch{}
        throw 'OWNER_EVIDENCE_PACK_FAILED'
    }
    Write-Host "EXECUTION_STATUS=$($script:status.execution_status)"
    Write-Host "ACCEPTANCE_STATUS=$($script:status.acceptance_status)"
    Write-Host $script:status.result
    Write-Host "ROLLBACK=$($script:status.rollback)"
    Write-Host 'NEXT_ACTION=UPLOAD_EVIDENCE_FOR_REVIEW; NO_AUTOMATIC_RETRY; WSL2_GATE_HOLD'
    if($script:status.execution_status -ne 'COMPLETE'){throw 'OWNER_RESTORE_UNVERIFIED'}
}

if($LibraryOnly){return}
if((([int][bool]$VerifyOnly+[int][bool]$Approved+[int][bool]$PollChangeApproved+[int][bool]$LifecycleApproved) -ne 1) -or $SourcePin -notmatch '^[0-9a-f]{40}$' -or $SourceSha256 -notmatch '^[0-9a-f]{64}$' -or (Get-FileHash $PSCommandPath -Algorithm SHA256).Hash.ToLowerInvariant() -ne $SourceSha256){throw 'APPROVAL_OR_SOURCE_HASH_INVALID'}
$principal=New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
if(-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)){throw 'ELEVATED_POWERSHELL_REQUIRED'}
$mutex=New-Object Threading.Mutex($false,'Global\Ch15WindowsTimeRecovery')
$owned=$false
try{
    $owned=$mutex.WaitOne(0)
    if(-not $owned){throw 'ANOTHER_RECOVERY_RUNNING'}
    $script:root=Join-Path $OutputRoot ([Guid]::NewGuid().ToString('N'))
    New-Item -ItemType Directory -Path $script:root -Force|Out-Null
    $script:status=@{result='WINDOWS_TIME_INCOMPLETE';source_pin=$SourcePin;source_sha256=$SourceSha256;clock_correction_attempted=$false;rollback='NOT_NEEDED';owner_environment_acceptance=$false}
    if($LifecycleApproved){
        Copy-Item -LiteralPath $PSCommandPath -Destination (Join-Path $script:root 'executed-source.ps1')
        Save-Json 'source-receipt.json' @{pin=$SourcePin;sha256=$SourceSha256;lifecycle_approved=$true}
        Invoke-LifeLifecycle
        return
    }
    if($PollChangeApproved){
        Copy-Item -LiteralPath $PSCommandPath -Destination (Join-Path $script:root 'executed-source.ps1')
        Save-Json 'source-receipt.json' @{pin=$SourcePin;sha256=$SourceSha256;poll_change_approved=$true;approved=$false;verify_only=$false}
        Invoke-PollLifecycle
        return
    }
    $original=$null
    try{
        Copy-Item -LiteralPath $PSCommandPath -Destination (Join-Path $script:root 'executed-source.ps1')
        Save-Json 'source-receipt.json' @{pin=$SourcePin;sha256=$SourceSha256;approved=[bool]$Approved;verify_only=[bool]$VerifyOnly}
        $original=Get-State
        $script:status.verify_only=[bool]$VerifyOnly
        if($VerifyOnly){
            Save-Json 'before-state.json' $original
            Invoke-VerifyOnly $original
        }else{
            Write-Backup $original
            Note "BACKUP_SAVED=$script:root"
            $mgmt=Get-Management;Save-Json 'management.json' $mgmt
            [void](Native 'wsl.exe' @('--list','--verbose') 20 'wsl-inventory')
            Invoke-Repair $original $mgmt
        }
    }catch{
        $script:status.error=$_.Exception.Message
        Note ('RECOVERY_NOT_ACCEPTED '+$_.Exception.Message)
    }finally{
        if($script:status.result -ne 'WINDOWS_TIME_CANDIDATE_REVIEW_REQUIRED' -and $script:changed){
            try{Restore-State $original;$script:status.rollback='VERIFIED'}
            catch{$script:status.rollback='FAILED_OR_UNVERIFIED';$script:status.rollback_error=$_.Exception.Message}
        }
        try{Save-Json 'final-state.json' (Get-State)}catch{$script:status.final_state_error=$_.Exception.Message}
        try{[void](Native 'sc.exe' @('qtriggerinfo','W32Time') 15 'service-triggers-after')}catch{}
        try{Save-Json 'time-events.json' @(Get-WinEvent -FilterHashtable @{LogName='System';ProviderName='Microsoft-Windows-Time-Service'} -MaxEvents 30|Select-Object TimeCreated,Id,Message)}
        catch{Save-Json 'time-events-error.json' @{error=$_.Exception.Message}}
        Complete-Run
    }
}finally{
    if($owned){$mutex.ReleaseMutex()}
    $mutex.Dispose()
}
