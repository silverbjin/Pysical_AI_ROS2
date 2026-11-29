# Ch15 Remote QA: explicit operator upgrade of installed diagnostic runner only.
# Execute locally in an elevated PowerShell belonging to the same logged-in
# Windows user as the existing SentinelX per-user scheduled task.
[CmdletBinding()]
param()
$ErrorActionPreference='Stop'
$me=[Security.Principal.WindowsIdentity]::GetCurrent()
$principalCheck=[Security.Principal.WindowsPrincipal]::new($me)
if(-not $principalCheck.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)){throw 'RQA_ELEVATED_INSTALL_REQUIRED'}
$root=Join-Path $env:ProgramData 'Ch15RemoteQA'
$agent=Join-Path $env:LOCALAPPDATA 'SentinelX'
$private=Join-Path $env:LOCALAPPDATA 'Ch15RemoteQA'
$inbox=Join-Path $agent 'uploads/ch15-rqa-inbox'
$results=Join-Path $agent 'workspace/ch15-rqa-control'
$state=Join-Path $private 'state'
$python=Join-Path $agent '.venv/Scripts/python.exe'
$taskName='Ch15RemoteQA'
$utf8=[System.Text.UTF8Encoding]::new($false)
$admins=[Security.Principal.SecurityIdentifier]::new('S-1-5-32-544')
$system=[Security.Principal.SecurityIdentifier]::new('S-1-5-18')
$user=$me.User
$taskArgs='-I -B "'+(Join-Path $root 'remote_qa_broker.py')+'"'
$specs=@(
    @{dest='remote_qa_runner.py';src='Ch15/python/remote_qa_runner.py';pin='a4d942e900fd4ad789f528f95b11f7c1cb0ccea1';sha='1689ea5a42cb1e1a8d980e10f36e8f1e832cadee92c7eb2a950f30404ae75343'}
    @{dest='remote_qa_broker.py';src='Ch15/python/remote_qa_broker.py';pin='60af941974a3c51e4ed57f8f83935304c568dfa3';sha='1362616b4af2ec411f8c4166be497b496b09a421319c5f2965b8ea3bd9ab3589'}
    @{dest='remote_qa_bundle_manifest.json';src='Ch15/python/remote_qa_bundle_manifest.json';pin='a4d942e900fd4ad789f528f95b11f7c1cb0ccea1';sha='631dc66d8a72446bdeabb8035d5436cd5f168d7f2c53ebca309b27e906b53213'}
    @{dest='bundle/scripts/clock_diag_windows.ps1';src='Ch15/scripts/guest_stability_collect_windows.ps1';pin='0816a5d116063fd0816c3de50d3a00a4fe0043cb';sha='8428047b702118265131a8a73765e942c279b74cffb3ac68304f0c9af7edd2f0'}
    @{dest='bundle/scripts/clock_diag_cross_layer.sh';src='Ch15/scripts/guest_stability_collect_phase.sh';pin='0816a5d116063fd0816c3de50d3a00a4fe0043cb';sha='2de99f249f4b3778693f8bb6bce941b8a5c7fc9fc848c975b6dca63e65f6bf66'}
    @{dest='bundle/scripts/clock_diag_wsl2.sh';src='Ch15/scripts/guest_stability_collect_wsl.sh';pin='0816a5d116063fd0816c3de50d3a00a4fe0043cb';sha='1a4a1c8a2aee2654534b7bae3b8c5a93638bcaa1d9a9ff47878ec9fa1c44faf1'}
    @{dest='bundle/python/clock_diag.py';src='Ch15/python/clock_diag.py';pin='0816a5d116063fd0816c3de50d3a00a4fe0043cb';sha='c6ee266b655763f20a39fce748df75ab2433d0668e7ddd281ea524164a74fc89'}
    @{dest='bundle/python/clock_drift_analyzer.py';src='Ch15/python/clock_drift_analyzer.py';pin='0816a5d116063fd0816c3de50d3a00a4fe0043cb';sha='fb2715dadfbfb6f92dc46788a744c869e54a6467d0a785c464ff4c0654bca5ae'}
    @{dest='bundle/python/clock_cross_layer_analyzer.py';src='Ch15/python/clock_cross_layer_analyzer.py';pin='0816a5d116063fd0816c3de50d3a00a4fe0043cb';sha='b2e2813dec556d63f196c68d2ca4487d5d287ac660aa5495512f36c28a55ea96'}
    @{dest='bundle/python/clock_timex_read.c';src='Ch15/python/clock_timex_read.c';pin='0816a5d116063fd0816c3de50d3a00a4fe0043cb';sha='681ae894cce1fdc6b7a44e12f810ede8a3ff4c5d1a1137bc70c3d3798554e776'}
    @{dest='bundle/python/guest_stability_guard.py';src='Ch15/python/guest_stability_guard.py';pin='0816a5d116063fd0816c3de50d3a00a4fe0043cb';sha='dd3bedafe111ac4ce2ad053da311f34ad29283ec3b7030fe2f6910578408dfff'}
    @{dest='bundle/python/guest_stability_verify.py';src='Ch15/python/guest_stability_verify.py';pin='0816a5d116063fd0816c3de50d3a00a4fe0043cb';sha='65effd00bf4311eb5fed3e5e27c5806542187307545fefe397bd31e921bbf973'}
    @{dest='bundle/scripts/guest_timesyncd_transaction.py';src='Ch15/scripts/guest_timesyncd_transaction.py';pin='0816a5d116063fd0816c3de50d3a00a4fe0043cb';sha='b61f58567766d79eccd14eae70d86dbb7815f8a69dcc58ffc8f81ae004c7edbc'}
    @{dest='bundle/python/guest_container_anchors.py';src='Ch15/python/guest_container_anchors.py';pin='0816a5d116063fd0816c3de50d3a00a4fe0043cb';sha='b49dcc925017c7efd18d1bbed2d093bcbf62b0af1965314ba86779b38e8b9ca4'}
    @{dest='bundle/python/guest_preflight_verify.py';src='Ch15/python/guest_preflight_verify.py';pin='0816a5d116063fd0816c3de50d3a00a4fe0043cb';sha='9669d0e8576e1a278ec057e139b22c0dafd20f5a9ec60d3536730345575f74ed'}
)
function Assert-Plain([string]$p){
    $full=[IO.Path]::GetFullPath($p)
    while($full){
        $i=Get-Item -LiteralPath $full -Force -ErrorAction Stop
        if($i.Attributes -band [IO.FileAttributes]::ReparsePoint){throw "RQA_REPARSE_POINT $full"}
        $parent=[IO.Directory]::GetParent($full)
        if(-not $parent){break}
        $full=$parent.FullName
    }
}
function Sid([string]$name){
    if($name -match '^S-1-'){return $name}
    return ([Security.Principal.NTAccount]::new($name)).Translate([Security.Principal.SecurityIdentifier]).Value
}
function Verify-Agent {
    Assert-Plain $agent
    Assert-Plain $python
    Assert-Plain (Join-Path $agent 'config.yaml')
    $a=Get-ScheduledTask -TaskName SentinelX -ErrorAction Stop
    if($a.Principal.RunLevel.ToString() -ne 'Limited' -or $a.Principal.LogonType.ToString() -ne 'Interactive' -or (Sid $a.Principal.UserId) -ne $user.Value){throw 'RQA_AGENT_IDENTITY_OR_PRIVILEGE'}
    $cfg=Get-Content -LiteralPath (Join-Path $agent 'config.yaml') -Raw | ConvertFrom-Json
    if($cfg.exec_mode -ne 'allowlist' -or 'script_run' -notin @($cfg.disabled_ops)){throw 'RQA_AGENT_POLICY_MISMATCH'}
    $expected=@([IO.Path]::GetFullPath((Join-Path $agent 'workspace')),[IO.Path]::GetFullPath((Join-Path $agent 'uploads')))
    $paths=@($cfg.file_ops.paths)
    if($paths.Count -ne 2){throw 'RQA_AGENT_FILE_SCOPE'}
    foreach($p in $paths){
        if($p.access -ne 'rw' -or [IO.Path]::GetFullPath($p.path) -notin $expected){throw 'RQA_AGENT_FILE_SCOPE'}
    }
    if(@($paths | ForEach-Object {[IO.Path]::GetFullPath($_.path)} | Select-Object -Unique).Count -ne 2){throw 'RQA_AGENT_FILE_SCOPE'}
    foreach($p in $expected){Assert-Plain $p}
}
function Protect-Root([string]$p){
    $acl=[Security.AccessControl.DirectorySecurity]::new()
    $acl.SetAccessRuleProtection($true,$false)
    $acl.SetOwner($admins)
    foreach($s in @($admins,$system,$user)){
        $rights=if($s.Value -eq $user.Value){'ReadAndExecute'}else{'FullControl'}
        $rule=[Security.AccessControl.FileSystemAccessRule]::new($s,$rights,'ContainerInherit,ObjectInherit','None','Allow')
        $acl.AddAccessRule($rule)
    }
    Set-Acl -LiteralPath $p -AclObject $acl
}
function Verify-RootACL {
    Assert-Plain $root
    $acl=Get-Acl -LiteralPath $root
    if(-not $acl.AreAccessRulesProtected -or (Sid $acl.Owner) -ne $admins.Value){throw 'RQA_ROOT_ACL'}
    $rules=@($acl.GetAccessRules($true,$true,[Security.Principal.SecurityIdentifier]))
    if($rules.Count -ne 3){throw 'RQA_ROOT_ACL_COUNT'}
    foreach($s in @($admins,$system,$user)){
        $r=@($rules | Where-Object {$_.IdentityReference.Value -eq $s.Value})
        if($r.Count -ne 1 -or $r[0].AccessControlType.ToString() -ne 'Allow'){throw 'RQA_ROOT_ACL_RULE'}
        $expected=if($s.Value -eq $user.Value){[Security.AccessControl.FileSystemRights]::ReadAndExecute -bor [Security.AccessControl.FileSystemRights]::Synchronize}else{[Security.AccessControl.FileSystemRights]::FullControl}
        if($r[0].FileSystemRights -ne $expected){throw 'RQA_ROOT_ACL_RIGHTS'}
    }
}
function Verify-Files {
    Verify-RootACL
    $expected=@('installed-files.json')+@($specs | ForEach-Object {$_.dest})
    $actual=@(Get-ChildItem -LiteralPath $root -File -Recurse -Force | ForEach-Object {$_.FullName.Substring($root.Length+1).Replace('\','/')})
    if($actual.Count -ne $expected.Count -or @($actual | Where-Object {$_ -notin $expected}).Count){throw 'RQA_INSTALL_FILE_SET'}
    $manifestPath=Join-Path $root 'installed-files.json'
    Assert-Plain $manifestPath
    $manifest=Get-Content -LiteralPath $manifestPath -Raw | ConvertFrom-Json
    if(@($manifest.PSObject.Properties).Count -ne $specs.Count){throw 'RQA_INSTALLED_MANIFEST_COUNT'}
    foreach($s in $specs){
        $p=Join-Path $root $s.dest
        Assert-Plain $p
        if($manifest.PSObject.Properties[$s.dest].Value -ne $s.sha -or (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.ToLowerInvariant() -ne $s.sha){throw "RQA_INSTALL_HASH_MISMATCH $($s.dest)"}
    }
}
function Verify-Task([switch]$AllowDisabled) {
    $t=Get-ScheduledTask -TaskName $taskName -ErrorAction Stop
    if((Sid $t.Principal.UserId) -ne $user.Value -or $t.Principal.RunLevel.ToString() -ne 'Limited' -or $t.Principal.LogonType.ToString() -ne 'Interactive'){throw 'RQA_TASK_PRINCIPAL'}
    if(@($t.Actions).Count -ne 1 -or $t.Actions[0].Execute -ne $python -or $t.Actions[0].Arguments -ne $taskArgs -or $t.Actions[0].WorkingDirectory -ne $root){throw 'RQA_TASK_ACTION'}
    if($t.Settings.MultipleInstances.ToString() -ne 'IgnoreNew' -or $t.Settings.ExecutionTimeLimit -ne 'PT20M'){throw 'RQA_TASK_LIMITS'}
    if(@($t.Triggers).Count -ne 2 -or -not @($t.Triggers | Where-Object {$_.Repetition.Interval -eq 'PT1M'}).Count){throw 'RQA_TASK_TRIGGER'}
    if(@($t.Triggers | Where-Object {-not $_.Enabled}).Count){throw 'RQA_TASK_TRIGGER_DISABLED'}
    if(-not $AllowDisabled -and (-not $t.Settings.Enabled -or $t.State.ToString() -eq 'Disabled')){throw 'RQA_TASK_DISABLED'}
    if(-not $AllowDisabled -and $t.State.ToString() -notin @('Ready','Running','Queued')){throw 'RQA_TASK_NOT_RUNNABLE'}
}
# Do not install on a fresh PC or silently enable a disabled task.
$oldSpecs=$specs
$newSpecs=@($oldSpecs | ForEach-Object {$_.Clone()})
foreach($s in $newSpecs){
    if($s.dest -eq 'remote_qa_runner.py'){
        $s.pin='e9ca48d2a83aabe2bdd185f90f565aeeba4fc3f4'
        $s.sha='638660f8f525d4bda907089d3fc52862f9da11afe87953eab09613157a112d55'
    }
    if($s.dest -eq 'remote_qa_broker.py'){
        $s.pin='1c126b65d6f748998e243fac349a2a1c4528c0b3'
        $s.sha='760962e3b2c8ef1ad3600a3137fc2692d2d58bfa26c4ab06279d44dcb8c37554'
    }
}
function Assert-IdleQueue {
    foreach($p in @($inbox,$results,$state)){Assert-Plain $p}
    foreach($f in @(Get-ChildItem -LiteralPath $inbox -File -Filter '*.json')){
        if($f.BaseName -notmatch '^[0-9a-f]{32}$'){continue}
        Assert-Plain $f.FullName
        $terminal=Join-Path $state ($f.BaseName+'.done.json')
        if(-not (Test-Path -LiteralPath $terminal)){throw 'RQA_PENDING_REQUEST'}
        Assert-Plain $terminal
        $receipt=Get-Content -LiteralPath $terminal -Raw | ConvertFrom-Json
        if($receipt.request_id -ne $f.BaseName -or $receipt.status -notin @('COMPLETE','FAILED','REJECTED')){throw 'RQA_PENDING_OR_UNCERTAIN_REQUEST'}
    }
    foreach($f in @(Get-ChildItem -LiteralPath $state -File -Filter '*.claim.json')){
        $id=$f.Name.Split('.')[0]
        $terminal=Join-Path $state ($id+'.done.json')
        if(-not (Test-Path -LiteralPath $terminal)){throw 'RQA_UNRESOLVED_CLAIM'}
        Assert-Plain $terminal
        $receipt=Get-Content -LiteralPath $terminal -Raw | ConvertFrom-Json
        if($receipt.request_id -ne $id -or $receipt.status -notin @('COMPLETE','FAILED','REJECTED')){throw 'RQA_UNCERTAIN_CLAIM'}
    }
}
function Assert-NoTaskInstance {
    $scheduler=New-Object -ComObject Schedule.Service
    $scheduler.Connect()
    $instanceCount=$scheduler.GetFolder('\').GetTask($taskName).GetInstances(0).Count
    if($instanceCount -ne 0){throw 'RQA_ACTIVE_TASK_INSTANCE'}
}
Verify-Agent
Assert-Plain $root
Verify-Task
$currentHash=(Get-FileHash -LiteralPath (Join-Path $root 'remote_qa_runner.py') -Algorithm SHA256).Hash.ToLowerInvariant()
if($currentHash -eq $newSpecs[0].sha){
    $specs=$newSpecs
    Verify-Files
    Write-Host 'RQA_UPGRADE_ALREADY_VERIFIED'
    return
}
$specs=$oldSpecs
Verify-Files
Assert-IdleQueue
Assert-NoTaskInstance
if((Get-ScheduledTask -TaskName $taskName).State.ToString() -ne 'Ready'){throw 'RQA_TASK_NOT_IDLE'}
$stage=Join-Path $env:ProgramData ('Ch15RemoteQA-upgrade-'+[guid]::NewGuid().ToString('N'))
$disabled=$false
$changed=$false
$keepStage=$false
$stageCreated=$false
$names=@('remote_qa_runner.py','remote_qa_broker.py','installed-files.json')
try {
    Assert-Plain $env:ProgramData
    New-Item -ItemType Directory -Path $stage -ErrorAction Stop | Out-Null
    $stageCreated=$true
    Protect-Root $stage
    foreach($s in @($newSpecs | Where-Object {$_.dest -in @('remote_qa_runner.py','remote_qa_broker.py')})){
        $dest=Join-Path $stage ('new-'+$s.dest)
        $url="https://raw.githubusercontent.com/silverbjin/Pysical_AI_ROS2/$($s.pin)/$($s.src)"
        Invoke-WebRequest -UseBasicParsing -Uri $url -OutFile $dest -ErrorAction Stop
        Assert-Plain $dest
        if((Get-FileHash -LiteralPath $dest -Algorithm SHA256).Hash.ToLowerInvariant() -ne $s.sha){throw 'RQA_UPGRADE_DOWNLOAD_HASH'}
    }
    # A single admin-authorized pause of the QA task, never SentinelX or WSL.
    Verify-Task
    Assert-IdleQueue
    Assert-NoTaskInstance
    if((Get-ScheduledTask -TaskName $taskName).State.ToString() -ne 'Ready'){throw 'RQA_TASK_NOT_IDLE'}
    Disable-ScheduledTask -TaskName $taskName -ErrorAction Stop | Out-Null
    $disabled=$true
    Assert-NoTaskInstance
    Assert-IdleQueue
    Verify-Files
    Verify-Task -AllowDisabled
    foreach($name in $names){Copy-Item -LiteralPath (Join-Path $root $name) -Destination (Join-Path $stage ('old-'+$name))}
    $map=[ordered]@{}
    foreach($s in $newSpecs){$map[$s.dest]=$s.sha}
    [IO.File]::WriteAllText((Join-Path $stage 'new-installed-files.json'),($map | ConvertTo-Json -Depth 4),$utf8)
    $changed=$true
    foreach($name in $names){
        Copy-Item -LiteralPath (Join-Path $stage ('new-'+$name)) -Destination (Join-Path $root $name) -Force
    }
    $specs=$newSpecs
    Verify-Files
    Verify-Task -AllowDisabled
    Assert-IdleQueue
    Enable-ScheduledTask -TaskName $taskName -ErrorAction Stop | Out-Null
    Verify-Task
    $disabled=$false
    Write-Host 'RQA_UPGRADE_READY runner_pin=e9ca48d2a83aabe2bdd185f90f565aeeba4fc3f4 files=15 agent_policy_unchanged=true'
} catch {
    $failure=$_
    if($disabled){
        try {
            Assert-NoTaskInstance
            if($changed){
                foreach($name in $names){Copy-Item -LiteralPath (Join-Path $stage ('old-'+$name)) -Destination (Join-Path $root $name) -Force}
            }
            $specs=$oldSpecs
            Verify-Files
            Verify-Task -AllowDisabled
            Enable-ScheduledTask -TaskName $taskName -ErrorAction Stop | Out-Null
            Verify-Task
            $disabled=$false
            Write-Host 'RQA_UPGRADE_ROLLBACK_VERIFIED'
        } catch {
            # If restoration is uncertain, preserve backup and require review.
            Disable-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue | Out-Null
            $keepStage=$true
            Write-Warning "RQA_UPGRADE_RECOVERY_REQUIRED: $stage"
        }
    }
    throw $failure
} finally {
    if($stageCreated -and -not $keepStage -and (Test-Path -LiteralPath $stage)){Remove-Item -LiteralPath $stage -Recurse -Force}
}
