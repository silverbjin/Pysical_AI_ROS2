param(
    [switch]$LibraryOnly,
    [switch]$InspectOnly,
    [switch]$QualificationApproved,
    [string]$QualificationPin,
    [string]$QualificationSha256,
    [string]$PriorArchive,
    [string]$QualificationRoot=(Join-Path $HOME 'ch15-owner-qualification-evidence')
)
$ErrorActionPreference='Stop'
$script:priorSha='b4de34a71955e35aca3af03de4685d6d8d29014195bcb388e557e1102bae5071'
$script:priorSourceSha='8c4a0cf4c9b9ddc746879eb10533faed54ca835e8df2f35c23a2da0e8eee2ff7'
$script:candidatePin='96186f9f4cc33f9ac5be77abdf9c931bf0a59fd7'
$script:candidateSha='cdf36d0d4cf230ad87e37cbb2040360b53d354221f9e5d4a54a0ad530de1c8cb'

function Get-ZipEntrySha($Entry){
    $stream=$Entry.Open();$sha=[Security.Cryptography.SHA256]::Create()
    try{return ([BitConverter]::ToString($sha.ComputeHash($stream))).Replace('-','').ToLowerInvariant()}
    finally{$stream.Dispose();$sha.Dispose()}
}
function Read-ZipText($Entry){
    if($null -eq $Entry -or $Entry.Length -gt 4194304){throw 'ZIP_TEXT_ENTRY_MISSING_OR_TOO_LARGE'}
    $stream=$Entry.Open();$reader=New-Object IO.StreamReader($stream,(New-Object Text.UTF8Encoding($false,$true)),$true)
    try{return $reader.ReadToEnd()}finally{$reader.Dispose();$stream.Dispose()}
}
function Read-VerifiedZip([string]$Path,[string]$ExpectedSha,[int]$ExpectedMembers=0){
    if($ExpectedSha -notmatch '^[0-9a-f]{64}$' -or -not (Test-Path -LiteralPath $Path -PathType Leaf)){throw 'ZIP_MISSING_OR_HASH_INVALID'}
    if((Get-Item -LiteralPath $Path).Length -gt 134217728){throw 'ZIP_SIZE_LIMIT'}
    if((Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant() -cne $ExpectedSha){throw 'ZIP_SHA_MISMATCH'}
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    $zip=[IO.Compression.ZipFile]::OpenRead($Path)
    try{
        $entries=@{};$total=0L
        foreach($e in $zip.Entries){
            $n=$e.FullName
            # Owner runner and prior archive are flat. Reject aliases, directories and duplicates.
            if($n -notmatch '^[A-Za-z0-9_.-]+$' -or $n -in @('.','..') -or $entries.ContainsKey($n)){throw 'ZIP_ENTRY_INVALID_OR_DUPLICATE'}
            $total+=$e.Length
            if($entries.Count -ge 500 -or $total -gt 268435456){throw 'ZIP_EXPANSION_LIMIT'}
            $entries[$n]=$e
        }
        if(-not $entries.ContainsKey('manifest.sha256')){throw 'MANIFEST_MISSING'}
        $seen=@{}
        foreach($line in ((Read-ZipText $entries['manifest.sha256']) -split '\r?\n')){
            if(-not $line){continue}
            if($line -cnotmatch '^([0-9a-f]{64})  ([A-Za-z0-9_.-]+)$'){throw 'MANIFEST_ROW_INVALID'}
            $h=$Matches[1];$n=$Matches[2]
            if($n -eq 'manifest.sha256' -or $seen.ContainsKey($n) -or -not $entries.ContainsKey($n)){throw 'MANIFEST_COVERAGE'}
            if($entries[$n].FullName -cne $n -or (Get-ZipEntrySha $entries[$n]) -cne $h){throw 'MANIFEST_HASH_MISMATCH'}
            $seen[$n]=$true
        }
        if($seen.Count -ne $entries.Count-1 -or ($ExpectedMembers -gt 0 -and $seen.Count -ne $ExpectedMembers)){throw 'MANIFEST_COUNT'}
        $r=@{sha256=$ExpectedSha;members=$seen.Count}
        foreach($n in @('status.json','original-snapshot.json','source-receipt.json','runtime-fingerprint.json')){
            if($entries.ContainsKey($n)){$r[$n]=ConvertFrom-Json -InputObject (Read-ZipText $entries[$n])}
        }
        if($entries.ContainsKey('executed-source.ps1')){$r.executed_source_sha256=Get-ZipEntrySha $entries['executed-source.ps1']}
        return $r
    }finally{$zip.Dispose()}
}
function Get-ClientProfile($Fingerprint){
    # Allow only the observed optional build metadata, not an arbitrary version prefix.
    $version=[string]$Fingerprint.pktmon_version
    $m=[regex]::Match($version,'^\s*([0-9]+\.[0-9]+\.[0-9]+\.[0-9]+)(?: \(WinBuild\.[0-9]+\.[0-9]+\))?\s*$')
    $normalized=if($m.Success){$m.Groups[1].Value}else{$null}
    $checks=[ordered]@{build=([string]$Fingerprint.build -ceq '19045');product_type=($Fingerprint.product_type -eq 1);ps_version=($Fingerprint.ps_version -ceq '7.7.0');ui_culture=($Fingerprint.ui_culture -ceq 'ko-KR');pktmon_version=($normalized -ceq '10.0.19041.4522')}
    return @{match=(-not ($checks.Values -contains $false));pktmon_raw=$version;pktmon_normalized=$normalized;checks=$checks}
}
function Get-QualificationBlockers($InputState){
    $reasons=@()
    if(-not $InputState.prior_verified){$reasons+='PRIOR_EVIDENCE_HOLD'}
    if(-not $InputState.profile_match){$reasons+='CLIENT_PROFILE_HOLD'}
    if(-not $InputState.preflight_ok -or -not $InputState.static_equal){$reasons+='CONFIG_OR_MANAGEMENT_HOLD'}
    if($InputState.service_state -ne 'Stopped'){$reasons+='ORIGINAL_STOPPED_NOT_CONFIRMED_HOLD'}
    if(-not $InputState.pkt_idle){$reasons+='PKTMON_HOLD'}
    if(-not $InputState.references_safe){$reasons+='REFERENCE_HOLD'}
    return $reasons
}

function Decide-Qualification($InputState){
    # A new explicit approval is required; the prior resync approval is already consumed.
    if(-not $InputState.approved){return 'INSPECT_ONLY'}
    if(-not $InputState.prior_verified){return 'PRIOR_EVIDENCE_HOLD'}
    if(-not $InputState.profile_match){return 'CLIENT_PROFILE_HOLD'}
    if(-not $InputState.preflight_ok -or -not $InputState.static_equal){return 'CONFIG_OR_MANAGEMENT_HOLD'}
    if($InputState.service_state -ne 'Stopped'){return 'ORIGINAL_STOPPED_NOT_CONFIRMED_HOLD'}
    if(-not $InputState.pkt_idle){return 'PKTMON_HOLD'}
    if(-not $InputState.references_safe){return 'REFERENCE_HOLD'}
    return 'QUALIFICATION_ELIGIBLE'
}
function Invoke-QualificationChild([string]$Dependency,[string]$Pin,[string]$Sha,[string]$ChildRoot,[string]$EvidenceDir){
    # Production invokes the unmodified candidate entrypoint; fixture tests invoke a synthetic script.
    if((Get-FileHash -LiteralPath $Dependency -Algorithm SHA256).Hash.ToLowerInvariant() -cne $Sha){throw 'CHILD_RAW_HASH_INVALID'}
    $result=@{error=$null;archive_sha256=$null;members=0;status=$null;source_receipt=$null}
    try{
        & $Dependency -NtpTraceApproved -SourcePin $Pin -SourceSha256 $Sha -OutputRoot $ChildRoot
    }catch{$result.error=$_.Exception.Message}
    $archives=@(Get-ChildItem -LiteralPath $ChildRoot -Filter '*.zip' -File -ErrorAction SilentlyContinue)
    if($archives.Count -ne 1){throw 'CHILD_ARCHIVE_COUNT'}
    $child=$archives[0];$side=$child.FullName+'.sha256'
    # Preserve raw child archive and sidecar even if independent verification later fails.
    $dest=Join-Path $EvidenceDir 'production-evidence.zip'
    Copy-Item -LiteralPath $child.FullName -Destination $dest
    if(Test-Path -LiteralPath $side){Copy-Item -LiteralPath $side -Destination (Join-Path $EvidenceDir 'production-evidence-original.sha256')}
    $h=((Get-Content -LiteralPath $side -Raw) -split '\s+')[0]
    $checked=Read-VerifiedZip $dest $h
    $cs=$checked['status.json'];$sr=$checked['source-receipt.json']
    if($checked.executed_source_sha256 -cne $Sha -or $sr.pin -cne $Pin -or $sr.sha256 -cne $Sha -or $cs.start_attempts -notin @(0,1) -or $cs.resync_attempts -notin @(0,1) -or $cs.owner_environment_acceptance -ne $false){throw 'CHILD_CONTRACT_MISMATCH'}
    $result.archive_sha256=$checked.sha256;$result.members=$checked.members;$result.status=$cs;$result.source_receipt=$sr
    return $result
}

if($LibraryOnly){return}
if($InspectOnly -eq $QualificationApproved){throw 'SELECT_EXACTLY_ONE_MODE'}
if($QualificationPin -cnotmatch '^[0-9a-f]{40}$' -or $QualificationSha256 -cnotmatch '^[0-9a-f]{64}$' -or (Get-FileHash -LiteralPath $PSCommandPath -Algorithm SHA256).Hash.ToLowerInvariant() -cne $QualificationSha256){throw 'QUALIFICATION_SOURCE_HASH_INVALID'}
$principal=New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
if(-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)){throw 'ELEVATED_POWERSHELL_REQUIRED'}
$qualificationSource=$PSCommandPath
$qualificationDir=Join-Path $QualificationRoot ([Guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $qualificationDir -Force|Out-Null
$dependency=Join-Path $qualificationDir 'qualification-candidate.ps1'
$utf8=New-Object Text.UTF8Encoding($false)
function QSave($Name,$Value){
    [IO.File]::WriteAllText((Join-Path $qualificationDir $Name),(ConvertTo-Json -InputObject $Value -Depth 32),$utf8)
}
function QPack($Status){
    QSave 'status.json' $Status
    $rows=@(Get-ChildItem -LiteralPath $qualificationDir -File|Where-Object Name -ne 'manifest.sha256'|Sort-Object Name|ForEach-Object{
        (Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash.ToLowerInvariant()+'  '+$_.Name
    })
    [IO.File]::WriteAllLines((Join-Path $qualificationDir 'manifest.sha256'),[string[]]$rows,$utf8)
    $out=$qualificationDir+'.zip'
    Compress-Archive -Path (Join-Path $qualificationDir '*') -DestinationPath $out
    $h=(Get-FileHash -LiteralPath $out -Algorithm SHA256).Hash.ToLowerInvariant()
    [IO.File]::WriteAllText($out+'.sha256',($h+'  '+(Split-Path $out -Leaf)+[Environment]::NewLine),$utf8)
    Write-Host "EVIDENCE=$out";Write-Host "SHA256=$out.sha256"
}
$q=@{schema='ch15.owner-qualification.v1';qualification_pin=$QualificationPin;qualification_sha256=$QualificationSha256;candidate_pin=$script:candidatePin;candidate_sha256=$script:candidateSha;execution_status='INCOMPLETE';acceptance_status='HOLD';decision='NOT_RUN';production_invocations=0;owner_environment_acceptance=$false;release_authorized=$false;prior_resync_consumed=$true;qualification_approved=[bool]$QualificationApproved;errors=@{}}
$mutex=New-Object Threading.Mutex($false,'Global\Ch15WindowsTimeRecovery')
$locked=$false
try{
    Copy-Item -LiteralPath $qualificationSource -Destination (Join-Path $qualificationDir 'executed-source.ps1')
    $locked=$mutex.WaitOne(0)
    if(-not $locked){$q.decision='ANOTHER_RECOVERY_RUNNING_HOLD';$q.execution_status='COMPLETE';return}
    Invoke-WebRequest -UseBasicParsing -Uri "https://raw.githubusercontent.com/silverbjin/Pysical_AI_ROS2/$($script:candidatePin)/Ch15/scripts/windows_time_ntp_trace.ps1" -OutFile $dependency
    if((Get-FileHash -LiteralPath $dependency -Algorithm SHA256).Hash.ToLowerInvariant() -cne $script:candidateSha){throw 'DEPENDENCY_RAW_HASH_INVALID'}
    # Loading the pinned library does not execute the W32Time experiment.
    . $dependency -LibraryOnly
    $script:root=$qualificationDir
    $q.prior_verified=$false
    if(-not $PriorArchive){
        $PriorArchive=Join-Path (Join-Path $HOME 'ch15-windows-ntp-trace-evidence') '2440ed073a254d2c9267d6112ec64fb3.zip'
    }
    $old=$null
    if(Test-Path -LiteralPath $PriorArchive -PathType Leaf){
        try{
            $old=Read-VerifiedZip $PriorArchive $script:priorSha 102
            $s=$old['status.json']
            if($old.executed_source_sha256 -cne $script:priorSourceSha -or $s.resync_attempts -ne 1 -or $s.start_attempts -ne 1 -or $s.rollback -ne 'FAILED_OR_UNVERIFIED' -or $old['original-snapshot.json'].state.state -ne 'Stopped'){throw 'PRIOR_CONTRACT_MISMATCH'}
            $q.prior_verified=$true
            QSave 'prior-receipt.json' @{sha256=$old.sha256;members=$old.members;source_sha256=$old.executed_source_sha256;original_state='Stopped';previous_resync_consumed=$true}
        }catch{$q.errors.prior=$_.Exception.Message}
    }else{$q.errors.prior='PRIOR_ARCHIVE_NOT_FOUND'}
    $os=Get-CimInstance Win32_OperatingSystem -OperationTimeoutSec 5
    $fp=@{build=[string]$os.BuildNumber;product_type=[int]$os.ProductType;ps_version=$PSVersionTable.PSVersion.ToString();ui_culture=(Get-UICulture).Name;pktmon_version=(Get-Item -LiteralPath (Join-Path $env:SystemRoot 'System32\pktmon.exe')).VersionInfo.FileVersion;last_boot=$os.LastBootUpTime;computer_name=$env:COMPUTERNAME}
    QSave 'runtime-fingerprint.json' $fp
    $profile=Get-ClientProfile $fp
    QSave 'client-profile-comparison.json' $profile
    $q.profile_match=$profile.match
    $q.service_state='UNKNOWN';$q.preflight_ok=$false;$q.static_equal=$false;$q.pkt_idle=$false;$q.references_safe=$false
    try{
        $cur=Read-Snapshot 'qualification-before';$q.service_state=$cur.state.state
        $management=Get-Management;QSave 'management.json' $management
        try{Check-Preflight $cur.state $management;$q.preflight_ok=$true}catch{$q.errors.management=$_.Exception.Message}
        if($q.prior_verified){
            $orig=$old['original-snapshot.json']
            QSave 'prior-registry-diff.json' (Compare-RegistryState $orig.registry_json $cur.registry_json $orig.state.peers)
            $q.static_equal=Same-Static $orig $cur
        }
        $obs=Observe-Service;QSave 'current-service.json' $obs
        if($obs.state -ne $cur.state.state){$q.preflight_ok=$false;$q.errors.state='SERVICE_STATE_CHANGED_DURING_INSPECTION'}
        if($obs.state -eq 'Running'){[void](Read-Sync 'qualification-current')}
    }catch{$q.errors.snapshot=$_.Exception.Message}
    try{$q.pkt_idle=Pkt-Idle 'qualification';[void](Pkt 'qualification-help' @('help'))}catch{$q.errors.pktmon=$_.Exception.Message}
    try{
        $refs=@(Measure-Refs 'qualification')
        $q.references_safe=Safe-Refs $refs
        $q.external_offsets_pass=Check-Offsets $refs
    }catch{$q.errors.references=$_.Exception.Message}
    try{[void](Event-Head 'qualification')}catch{$q.errors.events=$_.Exception.Message;$q.preflight_ok=$false}
    $qualificationState=@{approved=[bool]$QualificationApproved;prior_verified=$q.prior_verified;profile_match=$q.profile_match;preflight_ok=$q.preflight_ok;static_equal=$q.static_equal;service_state=$q.service_state;pkt_idle=$q.pkt_idle;references_safe=$q.references_safe}
    $q.blockers=@(Get-QualificationBlockers $qualificationState)
    $decision=Decide-Qualification $qualificationState
    $q.decision=$decision
    if($decision -ne 'QUALIFICATION_ELIGIBLE'){$q.execution_status='COMPLETE';return}
    # Recheck immediately before the candidate reads its own baseline under the same mutex.
    $recheck=Read-Snapshot 'qualification-pre-invoke'
    if(-not (Is-Expected $recheck) -or -not (Same-Static $orig $recheck)){
        $q.decision='STATE_OR_CONFIG_CHANGED_BEFORE_INVOKE_HOLD';$q.execution_status='COMPLETE';return
    }
    Check-Preflight $recheck.state (Get-Management)
    if(-not (Pkt-Idle 'qualification-pre-invoke')){$q.decision='PKTMON_CHANGED_BEFORE_INVOKE_HOLD';$q.execution_status='COMPLETE';return}
    # One authorized candidate invocation only, synchronous and same named mutex.
    # Never stop a pre-existing Running service based on stale evidence.
    $childRoot=Join-Path $QualificationRoot ('child-'+[Guid]::NewGuid().ToString('N'))
    $q.production_invocations=1
    $result=Invoke-QualificationChild $dependency $script:candidatePin $script:candidateSha $childRoot $qualificationDir
    if($result.error){$q.errors.child=$result.error}
    $cs=$result.status;$sr=$result.source_receipt
    QSave 'production-receipt.json' @{sha256=$result.archive_sha256;members=$result.members;source_pin=$sr.pin;source_sha256=$sr.sha256;status=$cs}
    $q.production_status=$cs.result;$q.production_rollback=$cs.rollback
    $q.decision='QUALIFICATION_EVIDENCE_REVIEW_REQUIRED'
    if($cs.execution_status -ne 'COMPLETE' -or $q.errors.ContainsKey('child')){throw 'PRODUCTION_EXECUTION_INCOMPLETE'}
    $q.execution_status='COMPLETE'
}catch{$q.errors.fatal=$_.Exception.Message;$q.execution_status='INCOMPLETE'}
finally{
    if($locked){$mutex.ReleaseMutex()}
    $mutex.Dispose()
    QPack $q
    Write-Host "QUALIFICATION_DECISION=$($q.decision)"
    Write-Host "EXECUTION_STATUS=$($q.execution_status)"
    Write-Host 'RELEASE_STATUS=HOLD; NO_AUTOMATIC_RETRY'
    if($q.execution_status -ne 'COMPLETE'){throw 'QUALIFICATION_INCOMPLETE'}
}
