# One-time LOCAL read-only readiness, not a Runner upgrade.
# Use the existing SentinelX Windows account, no elevation required.
[CmdletBinding()]
param()
$ErrorActionPreference='Stop'
$pin='77641ad59542912a4f1af008c262d385c6506e40'
$root=Join-Path $env:ProgramData 'Ch15RemoteQA'
$agent=Join-Path $env:LOCALAPPDATA 'SentinelX'
$private=Join-Path $env:LOCALAPPDATA 'Ch15RemoteQA'
$work=Join-Path $private 'qualification-readiness'
$python=Join-Path $agent '.venv/Scripts/python.exe'
$specs=@(
    @{name='remote_qa_wsl_backend.py';sha='bdb014a81d69ead9a5478584e945cb13455597048ce73ee1ed064c1b413a6571'}
    @{name='remote_qa_readiness_local.py';sha='9097a6ba72ab781d54d839a13c18edee33c39317edd6dc7e852f106d3b883838'}
    @{name='remote_qa_recovery_journal.py';sha='bf3d0738e43d0a1ff5ceef2367f8070b65da770badfce9fe7019109d94b810d9'}
    @{name='remote_qa_watchdog.py';sha='592de393e341f87d080d26da4894ae42f45e95d6b08199ef7ded593e6dc7d879'}
    @{name='remote_qa_restore_adapter.py';sha='262f3725c743f5b3705718e413542c56b3b8202129b26e403653ddee7970e303'}
)
function Assert-Plain([string]$p){
    $p=[IO.Path]::GetFullPath($p)
    while($p){
        $item=Get-Item -LiteralPath $p -Force
        if($item.Attributes -band [IO.FileAttributes]::ReparsePoint){throw "RQA_REPARSE $p"}
        $parent=[IO.Directory]::GetParent($p)
        if(-not $parent){break}
        $p=$parent.FullName
    }
}
function Sid([string]$name){
    if($name -match '^S-1-'){return $name}
    return ([Security.Principal.NTAccount]::new($name)).Translate([Security.Principal.SecurityIdentifier]).Value
}
foreach($p in @($root,$agent,$private,$python,(Join-Path $agent 'workspace'),(Join-Path $agent 'uploads'),(Join-Path $agent 'config.yaml'))){Assert-Plain $p}
$me=[Security.Principal.WindowsIdentity]::GetCurrent()
$task=Get-ScheduledTask -TaskName SentinelX
if((Sid $task.Principal.UserId) -ne $me.User.Value -or $task.Principal.RunLevel.ToString() -ne 'Limited'){throw 'RQA_AGENT_IDENTITY'}
$cfg=Get-Content -LiteralPath (Join-Path $agent 'config.yaml') -Raw | ConvertFrom-Json
$expected=@((Join-Path $agent 'workspace'),(Join-Path $agent 'uploads'))
if($cfg.exec_mode -ne 'allowlist' -or 'script_run' -notin @($cfg.disabled_ops)){throw 'RQA_AGENT_POLICY'}
$paths=@($cfg.file_ops.paths)
if($paths.Count -ne 2 -or @($paths | ForEach-Object {[IO.Path]::GetFullPath($_.path)} | Select-Object -Unique).Count -ne 2){throw 'RQA_AGENT_SCOPE'}
foreach($p in $paths){if($p.access -ne 'rw' -or [IO.Path]::GetFullPath($p.path) -notin $expected){throw 'RQA_AGENT_SCOPE'}}
$acl=Get-Acl -LiteralPath $root
if(-not $acl.AreAccessRulesProtected -or (Sid $acl.Owner) -ne 'S-1-5-32-544'){throw 'RQA_INSTALL_ROOT_ACL'}
$rules=@($acl.GetAccessRules($true,$true,[Security.Principal.SecurityIdentifier]))
if($rules.Count -ne 3){throw 'RQA_INSTALL_ROOT_ACL'}
foreach($sid in @('S-1-5-32-544','S-1-5-18',$me.User.Value)){
    $r=@($rules|Where-Object {$_.IdentityReference.Value -eq $sid})
    $rights=if($sid -eq $me.User.Value){[Security.AccessControl.FileSystemRights]::ReadAndExecute -bor [Security.AccessControl.FileSystemRights]::Synchronize}else{[Security.AccessControl.FileSystemRights]::FullControl}
    if($r.Count -ne 1 -or $r[0].AccessControlType.ToString() -ne 'Allow' -or $r[0].FileSystemRights -ne $rights){throw 'RQA_INSTALL_ROOT_ACL'}
}
$runner=Join-Path $root 'remote_qa_runner.py'
Assert-Plain $runner
if((Get-FileHash -LiteralPath $runner -Algorithm SHA256).Hash.ToLowerInvariant() -ne '638660f8f525d4bda907089d3fc52862f9da11afe87953eab09613157a112d55'){throw 'RQA_RUNNER_HASH'}
if((Get-ScheduledTask -TaskName Ch15RemoteQA).State.ToString() -ne 'Ready'){throw 'RQA_TASK_NOT_IDLE'}
foreach($f in @(Get-ChildItem -LiteralPath (Join-Path $agent 'uploads/ch15-rqa-inbox') -File -Filter '*.json')){
    if($f.BaseName -notmatch '^[0-9a-f]{32}$'){throw 'RQA_UNKNOWN_REQUEST'}
    $done=Join-Path $private ('state/'+$f.BaseName+'.done.json')
    Assert-Plain $done
    $receipt=Get-Content -LiteralPath $done -Raw | ConvertFrom-Json
    if($receipt.request_id -ne $f.BaseName -or $receipt.status -notin @('COMPLETE','FAILED','REJECTED')){throw 'RQA_PENDING_REQUEST'}
}
if(-not(Test-Path -LiteralPath $work)){New-Item -ItemType Directory -Path $work | Out-Null}
Assert-Plain $work
$stage=Join-Path $private ('readiness-code-'+[guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $stage | Out-Null
try{
    foreach($s in $specs){
        $dst=Join-Path $stage $s.name
        Invoke-WebRequest -UseBasicParsing -Uri "https://raw.githubusercontent.com/silverbjin/Pysical_AI_ROS2/$pin/Ch15/python/$($s.name)" -OutFile $dst
        Assert-Plain $dst
        if((Get-FileHash -LiteralPath $dst -Algorithm SHA256).Hash.ToLowerInvariant() -ne $s.sha){throw 'RQA_READINESS_SOURCE_HASH'}
    }
    & $python -I -B (Join-Path $stage 'remote_qa_readiness_local.py')
    if($LASTEXITCODE -ne 0){throw "RQA_READINESS_EXIT=$LASTEXITCODE"}
}finally{
    # This GUID directory belongs only to this local invocation.
    Remove-Item -LiteralPath $stage -Recurse -Force
}
