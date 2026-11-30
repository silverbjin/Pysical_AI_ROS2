[CmdletBinding()]
param([ValidateSet('Plan','InstallOwner','InstallCi','Dispatch','Guard','Worker')][string]$Mode='Plan',[string]$ExpectedSha)
$ErrorActionPreference='Stop'
if($Mode -eq 'Plan'){Write-Output 'P2_R03_PLAN_ONLY; fake files only; two fixed scheduler tasks; no time/service/WSL changes';return}
$id=[Security.Principal.WindowsIdentity]::GetCurrent()
$sid=$id.User.Value
$ba=[Security.Principal.SecurityIdentifier]::new('S-1-5-32-544')
$sy=[Security.Principal.SecurityIdentifier]::new('S-1-5-18')
if(-not ([Security.Principal.WindowsPrincipal]::new($id)).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)){throw 'ADMIN_REQUIRED'}
$utf=[Text.UTF8Encoding]::new($false)
$psExe=Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'
$caseNames=@('normal','exception','forced','evidence','foreign','duplicate','rollback_failure','long')
function Hash($p){(Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.ToLowerInvariant()}
function Resolve-Sid($name){if($name -match '^S-1-'){return $name};return ([Security.Principal.NTAccount]::new($name)).Translate([Security.Principal.SecurityIdentifier]).Value}
function Assert-Plain($p){
    $full=[IO.Path]::GetFullPath($p)
    while($full){
        $f=Get-Item -LiteralPath $full -Force
        if($f.Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'REPARSE_NO_CHANGE'}
        $parent=[IO.Directory]::GetParent($full);if(-not $parent){break};$full=$parent.FullName
    }
}
function Protect-Root($p){
    $acl=[Security.AccessControl.DirectorySecurity]::new()
    $acl.SetAccessRuleProtection($true,$false);$acl.SetOwner($ba)
    foreach($s in @($ba,$sy,$id.User)){
        $rights=if($s.Value -eq $sid){'ReadAndExecute'}else{'FullControl'}
        $acl.AddAccessRule([Security.AccessControl.FileSystemAccessRule]::new($s,$rights,'ContainerInherit,ObjectInherit','None','Allow'))
    }
    Set-Acl -LiteralPath $p -AclObject $acl
}
function Assert-Root($p){
    Assert-Plain $p
    $acl=Get-Acl -LiteralPath $p
    if(-not $acl.AreAccessRulesProtected -or (Resolve-Sid $acl.Owner) -ne $ba.Value){throw 'ROOT_ACL_OWNER'}
    $rules=@($acl.GetAccessRules($true,$true,[Security.Principal.SecurityIdentifier]))
    if($rules.Count -ne 3){throw 'ROOT_ACL_COUNT'}
    foreach($s in @($ba,$sy,$id.User)){
        $r=@($rules|Where-Object {$_.IdentityReference.Value -eq $s.Value})
        $want=if($s.Value -eq $sid){[Security.AccessControl.FileSystemRights]::ReadAndExecute -bor [Security.AccessControl.FileSystemRights]::Synchronize}else{[Security.AccessControl.FileSystemRights]::FullControl}
        if($r.Count -ne 1 -or $r[0].AccessControlType.ToString() -ne 'Allow' -or $r[0].FileSystemRights -ne $want){throw 'ROOT_ACL_RIGHTS'}
    }
}
function Assert-EvidenceParent($p){
    Assert-Plain $p
    $acl=Get-Acl -LiteralPath $p
    $rules=@($acl.GetAccessRules($true,$true,[Security.Principal.SecurityIdentifier]))
    if((Resolve-Sid $acl.Owner) -notin @($ba.Value,$sy.Value) -or $rules.Count -ne 3){throw 'EVIDENCE_PARENT_ACL'}
    foreach($s in @($ba,$sy,$id.User)){
        $r=@($rules|Where-Object {$_.IdentityReference.Value -eq $s.Value})
        $want=if($s.Value -eq $sid){[Security.AccessControl.FileSystemRights]::ReadAndExecute -bor [Security.AccessControl.FileSystemRights]::Synchronize}else{[Security.AccessControl.FileSystemRights]::FullControl}
        if($r.Count -ne 1 -or $r[0].AccessControlType.ToString() -ne 'Allow' -or $r[0].FileSystemRights -ne $want){throw 'EVIDENCE_PARENT_RIGHTS'}
    }
}
function Save($p,$obj){
    $tmp=$p+'.'+[guid]::NewGuid().ToString('N')+'.tmp'
    [IO.File]::WriteAllText($tmp,($obj|ConvertTo-Json -Depth 12),$utf)
    [IO.File]::Move($tmp,$p)
}
function Read-J($p){Get-Content -LiteralPath $p -Raw|ConvertFrom-Json}
function Once($p,$obj){
    $s=[IO.File]::Open($p,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::Read)
    try{$b=$utf.GetBytes(($obj|ConvertTo-Json -Compress));$s.Write($b,0,$b.Length);$s.Flush($true)}finally{$s.Dispose()}
}
function Get-Qpc{[Diagnostics.Stopwatch]::GetTimestamp()}
function Elapsed($q){((Get-Qpc)-[long]$q)/[double][Diagnostics.Stopwatch]::Frequency}
function Atomic-Replace($p,[string]$new,[string]$oldHash){
    if((Hash $p) -cne $oldHash){throw 'FIXTURE_CONFLICT_NO_OVERWRITE'}
    $tmp=$p+'.'+[guid]::NewGuid().ToString('N')+'.tmp';$swap=$tmp+'.bak'
    [IO.File]::WriteAllText($tmp,$new,$utf)
    if((Hash $p) -cne $oldHash){throw 'FIXTURE_CONFLICT_NO_OVERWRITE'}
    [IO.File]::Replace($tmp,$p,$swap)
}
function Restore-Fake($path,$original,$applied){
    try{
        $h=Hash $path
        if($h -ceq $original){return 'RESTORED_VERIFIED'}
        if($h -cne $applied){return 'CONFLICT_HOLD'}
        Atomic-Replace $path 'original' $applied
        if((Hash $path) -cne $original){throw 'READBACK_FAILED'}
        return 'RESTORED_VERIFIED'
    }catch{return 'ROLLBACK_UNVERIFIED_HOLD'}
}
function Set-Names{
    $script:token=Split-Path $root -Leaf
    if($token -cnotmatch '^p2-r03-(owner|ci)-[a-f0-9]{32}$'){throw 'BAD_FIXED_ROOT'}
    $script:guardName='Ch15P2R03Guard-'+$token
    $script:workerName='Ch15P2R03Worker-'+$token
    $script:fixed=Join-Path $root 'fixture.ps1'
    $script:scheduler=New-Object -ComObject 'Schedule.Service'
    $scheduler.Connect();$script:folder=$scheduler.GetFolder('\')
}
function Args-For($role){'-NoLogo -NoProfile -NonInteractive -ExecutionPolicy Bypass -File "'+$fixed+'" -Mode '+$role+' -ExpectedSha '+$ExpectedSha}
function Register-Role($name,$role){
    $d=$scheduler.NewTask(0)
    $d.RegistrationInfo.Description='Ch15 P2-R03 isolated fake-file fixture; on-demand only.'
    $d.Principal.UserId=$sid;$d.Principal.LogonType=3;$d.Principal.RunLevel=1
    $d.Settings.Enabled=$true;$d.Settings.AllowDemandStart=$true;$d.Settings.MultipleInstances=2
    $d.Settings.DisallowStartIfOnBatteries=$false;$d.Settings.StopIfGoingOnBatteries=$false
    $d.Settings.RunOnlyIfIdle=$false;$d.Settings.ExecutionTimeLimit='PT0S'
    $a=$d.Actions.Create(0);$a.Path=$psExe;$a.Arguments=Args-For $role;$a.WorkingDirectory=$root
    $sddl='O:BAG:BAD:P(A;;GA;;;SY)(A;;GA;;;BA)(A;;GRGX;;;'+$sid+')'
    [void]$folder.RegisterTaskDefinition($name,$d,18,$sid,$null,3,$sddl)
}
function Assert-Role($name,$role){
    $t=$folder.GetTask($name);$d=$t.Definition;$a=$d.Actions.Item(1)
    if($d.Actions.Count -ne 1 -or $d.Triggers.Count -ne 0 -or $d.Principal.RunLevel -ne 1 -or $d.Principal.LogonType -ne 3 -or (Resolve-Sid $d.Principal.UserId) -ne $sid -or $d.Settings.MultipleInstances -ne 2 -or $d.Settings.ExecutionTimeLimit -ne 'PT0S' -or $d.Settings.RunOnlyIfIdle -or $a.Path -cne $psExe -or $a.Arguments -cne (Args-For $role) -or $a.WorkingDirectory -cne $root){throw 'FIXED_TASK_DRIFT'}
    $sd=[Security.AccessControl.RawSecurityDescriptor]::new($t.GetSecurityDescriptor(7))
    if($sd.Owner.Value -ne $ba.Value -or $sd.DiscretionaryAcl.Count -ne 3 -or -not ($sd.ControlFlags -band [Security.AccessControl.ControlFlags]::DiscretionaryAclProtected)){throw 'TASK_DACL'}
    $mine=@($sd.DiscretionaryAcl|Where-Object {$_.SecurityIdentifier.Value -eq $sid})
    if($mine.Count -ne 1 -or ($mine[0].AccessMask -band 0x500D0116) -ne 0){throw 'TASK_DACL_WRITE'}
    foreach($ace in $sd.DiscretionaryAcl){
        if($ace.AceType.ToString() -ne 'AccessAllowed' -or $ace.SecurityIdentifier.Value -notin @($ba.Value,$sy.Value,$sid)){throw 'TASK_DACL_UNEXPECTED'}
    }
    if(-not (($mine[0].AccessMask -band 0x20000000) -or ($mine[0].AccessMask -band 0x20))){throw 'TASK_EXECUTE_MISSING'}
    foreach($s in @($ba,$sy)){
        $a=@($sd.DiscretionaryAcl|Where-Object {$_.SecurityIdentifier.Value -eq $s.Value})
        if($a.Count -ne 1 -or -not (($a[0].AccessMask -band 0x10000000) -or (($a[0].AccessMask -band 0x1f01ff) -eq 0x1f01ff))){throw 'TASK_ADMIN_SYSTEM_FULL_CONTROL_REQUIRED'}
    }
    return $t
}
function Wait-Ready($name,$role,[int]$seconds){
    $q=Get-Qpc
    do{
        $t=Assert-Role $name $role
        if($t.State -eq 3){return $t}
        Start-Sleep -Milliseconds 250
    }while((Elapsed $q) -lt $seconds)
    throw 'TASK_READY_TIMEOUT'
}
if($Mode -in @('InstallOwner','InstallCi')){
    if($ExpectedSha -cnotmatch '^[0-9a-f]{64}$' -or (Hash $PSCommandPath) -cne $ExpectedSha){throw 'SOURCE_HASH_REQUIRED'}
    if($Mode -eq 'InstallOwner'){
        $ownerRoot=Join-Path $env:ProgramData 'Ch15OwnerP0';Assert-Root $ownerRoot
        $base=Join-Path $ownerRoot 'evidence';Assert-EvidenceParent $base
        $p2=Get-ScheduledTask -TaskPath '\' -TaskName 'Ch15OwnerP2AdaptiveOnce'
        if($p2.State.ToString() -ne 'Ready'){throw 'P2_NOT_IDLE'}
        $kind='owner';$duration=2100
    }else{
        $base=$env:RUNNER_TEMP;Assert-Plain $base
        $kind='ci';$duration=12
    }
    $root=Join-Path $base ('p2-r03-'+$kind+'-'+[guid]::NewGuid().ToString('N'))
    New-Item -ItemType Directory -Path $root|Out-Null
    Protect-Root $root;Assert-Root $root
    Set-Names
    Copy-Item -LiteralPath $PSCommandPath -Destination $fixed
    if((Hash $fixed) -cne $ExpectedSha){throw 'COPY_HASH'}
    Save (Join-Path $root 'install.json') @{kind=$kind;duration_s=$duration;sha256=$ExpectedSha;clock_mutation=$false}
    $created=@()
    try{
        Register-Role $workerName 'Worker';$created+=@($workerName)
        Register-Role $guardName 'Guard';$created+=@($guardName)
        [void](Assert-Role $workerName 'Worker');[void](Assert-Role $guardName 'Guard')
        # This short-lived, separate caller exits after the fixed scheduler request.
        # The guard is launched by the scheduler, not as a child owned by that caller.
        & $psExe -NoLogo -NoProfile -NonInteractive -ExecutionPolicy Bypass -File $fixed -Mode Dispatch -ExpectedSha $ExpectedSha
        if($LASTEXITCODE -ne 0){throw 'DISPATCHER_EXIT_NONZERO'}
        $dispatchExit=Get-Qpc
        $dispatch=Read-J (Join-Path $root 'dispatch.json')
        if(-not $dispatch.requested -or $dispatch.dispatcher_pid -eq $PID -or $dispatch.qpc -gt $dispatchExit){throw 'DISPATCH_RECEIPT_INVALID'}
        Save (Join-Path $root 'dispatch-exit.json') @{exit=0;qpc=$dispatchExit;dispatcher_pid=$dispatch.dispatcher_pid;observer_pid=$PID}
        Write-Output ('P2_R03_FIXTURE_DISPATCHED; kind='+$kind+'; long_duration_s='+$duration)
        # Simulate an observation gap without touching either task or disconnecting the PC.
        $q=Get-Qpc
        Start-Sleep -Seconds 10
        $observerResume=Get-Qpc
        Save (Join-Path $root 'observer-resume.json') @{qpc=$observerResume;gap_s=($observerResume-$q)/[double][Diagnostics.Stopwatch]::Frequency}
        do{
            Start-Sleep -Seconds 2
            $g=Assert-Role $guardName 'Guard'
            if((Test-Path -LiteralPath (Join-Path $root 'guard-start.json')) -and $g.State -eq 3){break}
        }while((Elapsed $q) -lt ($duration+240))
        if($g.State -ne 3 -or -not (Test-Path -LiteralPath (Join-Path $root 'guard-result.json'))){throw 'GUARD_TERMINAL_UNVERIFIED'}
        $r=Read-J (Join-Path $root 'guard-result.json')
        $gs=Read-J (Join-Path $root 'guard-start.json')
        $later=@(Get-ChildItem -LiteralPath (Join-Path $root 'case-long') -Filter 'heartbeat-*.json'|ForEach-Object {Read-J $_.FullName}|Where-Object {$_.qpc -gt $observerResume})
        $independent=($gs.pid -ne $dispatch.dispatcher_pid -and $gs.pid -ne $PID -and $later.Count -gt 0)
        Save (Join-Path $root 'dispatch-terminal.json') @{guard_last_result=$g.LastTaskResult;guard_state=$g.State;receipt=$r.status;elapsed_qpc_s=(Elapsed $q);dispatcher_exit_verified=$true;guard_pid=$gs.pid;post_observer_gap_heartbeats=$later.Count;independent=$independent;clock_mutation=$false}
        if($g.LastTaskResult -ne 0 -or $r.status -ne 'P2_R03_FAKE_FIXTURE_PASS' -or -not $independent){throw 'GUARD_FAIL'}
        if($kind -eq 'ci'){
            foreach($row in $r.cases){Write-Output ('R03_CASE '+$row.case+' pass='+$row.pass+' worker_exit='+$row.worker_exit+' restore='+$row.restore+' heartbeat='+$row.heartbeat_count+' qpc_s='+$row.elapsed_qpc_s)}
            Write-Output ('R03_INDEPENDENT_DISPATCH_EXIT_AND_OBSERVER_GAP_PASS; post_gap_heartbeats='+$later.Count)
        }
        Write-Output ('P2_R03_FAKE_FIXTURE_PASS; kind='+$kind+'; clock_mutation=false')
    }finally{
        # Only CI cleanup, and only exact fixture tasks, never a live task.
        if($kind -eq 'ci'){
            foreach($n in $created){try{if($folder.GetTask($n).State -eq 3){$folder.DeleteTask($n,0)}}catch{Write-Warning 'Fixture cleanup requires review'}}
        }
    }
    return
}
$root=$PSScriptRoot
Assert-Root $root;Set-Names
if($PSCommandPath -cne $fixed -or $ExpectedSha -cnotmatch '^[0-9a-f]{64}$' -or (Hash $fixed) -cne $ExpectedSha){throw 'FIXED_SOURCE_DRIFT'}
$install=Read-J (Join-Path $root 'install.json')
if($install.sha256 -cne $ExpectedSha -or $install.kind -notin @('owner','ci') -or ($install.kind -eq 'owner' -and $install.duration_s -ne 2100) -or ($install.kind -eq 'ci' -and $install.duration_s -ne 12)){throw 'FIXTURE_INSTALL_DRIFT'}
if($Mode -eq 'Dispatch'){
    [void](Assert-Role $workerName 'Worker')
    $g=Assert-Role $guardName 'Guard'
    if($g.State -ne 3 -or (Test-Path -LiteralPath (Join-Path $root 'dispatch.json')) -or (Test-Path -LiteralPath (Join-Path $root 'guard-start.json'))){throw 'ALREADY_DISPATCHED'}
    [void]$g.Run($null)
    Save (Join-Path $root 'dispatch.json') @{requested=$true;qpc=(Get-Qpc);dispatcher_pid=$PID}
    exit 0
}
if($Mode -eq 'Worker'){
    [void](Assert-Role $workerName 'Worker')
    $request=Read-J (Join-Path $root 'request.json')
    if($request.case -cnotin $caseNames){throw 'FIXTURE_CASE'}
    $dir=Join-Path $root ('case-'+$request.case);Assert-Plain $dir
    $cfg=Join-Path $dir 'configuration.txt'
    $start=Get-Qpc
    Once (Join-Path $dir 'worker-start.json') @{pid=$PID;qpc=$start;case=$request.case}
    try{
        Atomic-Replace $cfg 'applied' $request.original_hash
        $i=0
        $limit=if($request.case -eq 'long'){$install.duration_s}elseif($request.case -in @('forced','foreign','duplicate')){30}else{2}
        do{
            $i++
            Save (Join-Path $dir ('heartbeat-'+$i+'.json')) @{pid=$PID;qpc=(Get-Qpc);elapsed_qpc_s=(Elapsed $start)}
            if($request.case -eq 'exception'){throw 'INJECTED_WORKER_EXCEPTION'}
            if((Elapsed $start) -ge $limit){break}
            Start-Sleep -Seconds $(if($request.case -eq 'long'){5}else{1})
        }while($true)
        Save (Join-Path $dir 'worker-result.json') @{pid=$PID;exit=0;elapsed_qpc_s=(Elapsed $start);heartbeat_count=$i}
        exit 0
    }catch{
        Save (Join-Path $dir 'worker-error.json') @{pid=$PID;error=$_.Exception.Message}
        exit 1
    }
}
[void](Assert-Role $guardName 'Guard')
Once (Join-Path $root 'guard-start.json') @{pid=$PID;qpc=(Get-Qpc)}
$results=@()
try{
    foreach($case in $caseNames){
        $w=Wait-Ready $workerName 'Worker' 30
        $dir=Join-Path $root ('case-'+$case);New-Item -ItemType Directory -Path $dir|Out-Null
        $cfg=Join-Path $dir 'configuration.txt'
        [IO.File]::WriteAllText($cfg,'original',$utf)
        [IO.File]::WriteAllText((Join-Path $dir 'backup.txt'),'original',$utf)
        [IO.File]::WriteAllText((Join-Path $dir 'expected-applied.txt'),'applied',$utf)
        $orig=Hash (Join-Path $dir 'backup.txt');$applied=Hash (Join-Path $dir 'expected-applied.txt')
        if($case -eq 'evidence'){New-Item -ItemType Directory -Path (Join-Path $dir 'worker-result.json')|Out-Null}
        $req=Join-Path $root 'request.json'
        if(Test-Path -LiteralPath $req){Remove-Item -LiteralPath $req -Force}
        Save $req @{case=$case;original_hash=$orig;applied_hash=$applied}
        [void]$w.Run($null)
        $q=Get-Qpc
        do{Start-Sleep -Milliseconds 200}while(-not (Test-Path -LiteralPath (Join-Path $dir 'heartbeat-1.json')) -and (Elapsed $q) -lt 25)
        if(-not (Test-Path -LiteralPath (Join-Path $dir 'heartbeat-1.json'))){throw 'WORKER_START_OR_HEARTBEAT_MISSING'}
        $first=Read-J (Join-Path $dir 'worker-start.json')
        if($first.pid -eq $PID){throw 'NOT_INDEPENDENT'}
        if($case -eq 'duplicate'){
            $w=Assert-Role $workerName 'Worker';if($w.State -ne 4){throw 'DUPLICATE_NOT_RUNNING'}
            [void]$w.Run($null)
            Start-Sleep -Seconds 3
            if((Read-J (Join-Path $dir 'worker-start.json')).pid -ne $first.pid){throw 'DUPLICATE_STARTED'}
        }
        if($case -eq 'foreign'){Atomic-Replace $cfg 'foreign' $applied}
        if($case -in @('forced','foreign','duplicate')){
            $w=Assert-Role $workerName 'Worker';$w.Stop(0)
        }
        $w=Wait-Ready $workerName 'Worker' $(if($case -eq 'long'){$install.duration_s+60}else{45})
        $exitCode=$w.LastTaskResult
        $terminal=Test-Path -LiteralPath (Join-Path $dir 'worker-result.json') -PathType Leaf
        $heartbeats=@(Get-ChildItem -LiteralPath $dir -Filter 'heartbeat-*.json'|ForEach-Object {Read-J $_.FullName}|Sort-Object qpc)
        $valid=($heartbeats.Count -ge 1 -and @($heartbeats|Where-Object {$_.pid -ne $first.pid}).Count -eq 0)
        for($i=1;$i -lt $heartbeats.Count;$i++){
            if($heartbeats[$i].qpc -le $heartbeats[$i-1].qpc){$valid=$false}
        }
        $lock=$null
        try{
            if($case -eq 'rollback_failure'){$lock=[IO.File]::Open($cfg,[IO.FileMode]::Open,[IO.FileAccess]::Read,[IO.FileShare]::None)}
            if((Hash (Join-Path $dir 'backup.txt')) -cne $orig){throw 'BACKUP_DRIFT'}
            $restore=Restore-Fake $cfg $orig $applied
        }finally{if($null -ne $lock){$lock.Dispose()}}
        $current=Hash $cfg
        $expectedRestore=if($case -eq 'foreign'){'CONFLICT_HOLD'}elseif($case -eq 'rollback_failure'){'ROLLBACK_UNVERIFIED_HOLD'}else{'RESTORED_VERIFIED'}
        $expectedTerminal=$case -in @('normal','rollback_failure','long')
        $expectedHash=if($case -eq 'foreign'){[IO.File]::WriteAllText((Join-Path $dir 'expected-foreign.txt'),'foreign',$utf);Hash (Join-Path $dir 'expected-foreign.txt')}elseif($case -eq 'rollback_failure'){$applied}else{$orig}
        $ok=($valid -and $restore -ceq $expectedRestore -and $current -ceq $expectedHash -and $terminal -eq $expectedTerminal -and (($expectedTerminal -and $exitCode -eq 0) -or (-not $expectedTerminal -and $exitCode -ne 0)))
        $elapsed=$null
        if($terminal){
            $wr=Read-J (Join-Path $dir 'worker-result.json')
            $elapsed=$wr.elapsed_qpc_s
            if($wr.pid -ne $first.pid -or $wr.exit -ne 0 -or $wr.heartbeat_count -ne $heartbeats.Count){$ok=$false}
            if($case -eq 'long' -and ($elapsed -lt $install.duration_s -or $heartbeats.Count -lt [Math]::Floor($install.duration_s/5))){$ok=$false}
        }
        $row=@{case=$case;pass=$ok;worker_pid=$first.pid;guard_pid=$PID;worker_exit=$exitCode;terminal=$terminal;heartbeat_count=$heartbeats.Count;elapsed_qpc_s=$elapsed;restore=$restore;current_hash=$current}
        Save (Join-Path $dir 'guard-decision.json') $row
        $results+=@($row)
        if(-not $ok){throw ('FIXTURE_CASE_FAIL_'+$case)}
    }
    Save (Join-Path $root 'guard-result.json') @{status='P2_R03_FAKE_FIXTURE_PASS';cases=$results;kind=$install.kind;clock_mutation=$false;owner_acceptance=$false}
    exit 0
}catch{
    Save (Join-Path $root 'guard-error.json') @{status='P2_R03_INCOMPLETE';error=$_.Exception.Message;cases=$results;clock_mutation=$false}
    exit 1
}
