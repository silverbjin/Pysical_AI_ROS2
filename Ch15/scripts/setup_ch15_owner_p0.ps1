# Ch15 G09: owner-operated, bounded P0 setup. No clock mutation at installation.
# Windows PowerShell 5.1, same logged-in user as the existing Limited SentinelX task.
[CmdletBinding()]
param([switch]$Apply,[switch]$Rollback)
$ErrorActionPreference='Stop'
if($Apply -and $Rollback){throw 'SELECT_ONE_MODE'}
$pin='f2aae0eeb4e81cbaa6d9e9c4aef19258c46c100e'
$sha='9b03a09dafb8873b1d2ab8802037120de330625d7a2ed3e768c42fec2172f82f'
$names=@('Ch15OwnerP0ReadOnly','Ch15OwnerP2AdaptiveOnce')
$added=@(
 'w32tm /query /peers',
 'w32tm /stripchart /computer:time.windows.com /samples:5 /dataonly',
 'w32tm /stripchart /computer:time.cloudflare.com /samples:5 /dataonly',
 'wsl.exe -d Ubuntu-24.04 -u root --exec /usr/bin/id',
 'wsl.exe -d Ubuntu-24.04 --exec /usr/bin/sleep 65',
 'schtasks.exe /run /tn Ch15OwnerP0ReadOnly',
 'schtasks.exe /query /tn Ch15OwnerP0ReadOnly /fo LIST /v',
 'schtasks.exe /run /tn Ch15OwnerP2AdaptiveOnce',
 'schtasks.exe /query /tn Ch15OwnerP2AdaptiveOnce /fo LIST /v'
)
if(-not ($Apply -or $Rollback)){
 Write-Output 'CH15_P0_PLAN_ONLY; no changes; use -Apply or -Rollback explicitly'
 $added
 Write-Output "P2_SOURCE_PIN=$pin; P2_SOURCE_SHA256=$sha"
 return
}
$id=[Security.Principal.WindowsIdentity]::GetCurrent()
$sid=$id.User.Value
$principal=[Security.Principal.WindowsPrincipal]::new($id)
if(-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)){throw 'ELEVATED_SAME_OWNER_POWERSHELL_REQUIRED'}
$root=Join-Path $env:ProgramData 'Ch15OwnerP0'
$agent=Join-Path $env:LOCALAPPDATA 'SentinelX'
$cfgPath=Join-Path $agent 'config.yaml'
$evidence=Join-Path $root 'evidence'
$backup=Join-Path $root 'config.before'
$receipt=Join-Path $root 'install-receipt.json'
$psExe=Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'
$utf8=[Text.UTF8Encoding]::new($false)
$ba=[Security.Principal.SecurityIdentifier]::new('S-1-5-32-544')
$sy=[Security.Principal.SecurityIdentifier]::new('S-1-5-18')
function Hash($p){(Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.ToLowerInvariant()}
function Save-Json($p,$x){[IO.File]::WriteAllText($p,($x|ConvertTo-Json -Depth 100),$utf8)}
function Assert-Plain($p){
 $full=[IO.Path]::GetFullPath($p)
 while($full){
  $i=Get-Item -LiteralPath $full -Force
  if($i.Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'REPARSE_POINT_NO_CHANGE'}
  $parent=[IO.Directory]::GetParent($full)
  if(-not $parent){break}
  $full=$parent.FullName
 }
}
function Resolve-Sid($name){
 if($name -match '^S-1-'){return $name}
 return ([Security.Principal.NTAccount]::new($name)).Translate([Security.Principal.SecurityIdentifier]).Value
}
function Get-AgentTask {
 $t=Get-ScheduledTask -TaskPath '\' -TaskName SentinelX
 if((Resolve-Sid $t.Principal.UserId) -ne $sid -or $t.Principal.RunLevel.ToString() -ne 'Limited' -or $t.Principal.LogonType.ToString() -ne 'Interactive'){throw 'AGENT_IDENTITY_OR_PRIVILEGE_MISMATCH'}
 if(@($t.Actions).Count -ne 1){throw 'AGENT_ACTION_MISMATCH'}
 $exe=[IO.Path]::GetFullPath([Environment]::ExpandEnvironmentVariables($t.Actions[0].Execute))
 if(-not $exe.StartsWith($agent+'\',[StringComparison]::OrdinalIgnoreCase)){throw 'AGENT_ACTION_OUTSIDE_INSTALL'}
 return $t
}
function Restart-Agent {
 $t=Get-AgentTask
 if($t.State.ToString() -eq 'Running'){
  Stop-ScheduledTask -InputObject $t
  $deadline=[Diagnostics.Stopwatch]::StartNew()
  do{Start-Sleep -Milliseconds 250;$t=Get-AgentTask}while($t.State.ToString() -eq 'Running' -and $deadline.Elapsed.TotalSeconds -lt 15)
  if($t.State.ToString() -eq 'Running'){throw 'AGENT_STOP_NOT_VERIFIED'}
 }
 if($t.State.ToString() -ne 'Ready'){throw 'AGENT_NOT_READY_FOR_RELOAD'}
 Start-ScheduledTask -InputObject $t
 Start-Sleep -Seconds 2
 if((Get-AgentTask).State.ToString() -ne 'Running'){throw 'AGENT_RESTART_NOT_VERIFIED'}
}
function Replace-Config($bytes,$expected){
 if((Hash $cfgPath) -ne $expected){throw 'CONFIG_DRIFT_NO_OVERWRITE'}
 $token=[guid]::NewGuid().ToString('N')
 $tmp=Join-Path $agent ('ch15-config-'+$token+'.tmp')
 $swapBackup=Join-Path $agent ('ch15-config-'+$token+'.swap-backup')
 $replaced=$false
 try{
  [IO.File]::WriteAllBytes($tmp,$bytes)
  if((Hash $cfgPath) -ne $expected){throw 'CONFIG_DRIFT_NO_OVERWRITE'}
  # Explicit backup path: Windows PowerShell 5.1 coerces null to an illegal path.
  [IO.File]::Replace($tmp,$cfgPath,$swapBackup)
  $replaced=$true
 }finally{
  if(Test-Path -LiteralPath $tmp){Remove-Item -LiteralPath $tmp -Force -ErrorAction SilentlyContinue}
  # Preserve a swap backup on any failed replacement. The protected original backup
  # remains separately retained. Neither temporary path is inside remote rw scope.
  if($replaced -and (Test-Path -LiteralPath $swapBackup)){Remove-Item -LiteralPath $swapBackup -Force -ErrorAction SilentlyContinue}
 }
}
function Protect-Root {
 $acl=[Security.AccessControl.DirectorySecurity]::new()
 $acl.SetAccessRuleProtection($true,$false);$acl.SetOwner($ba)
 foreach($s in @($ba,$sy,$id.User)){
  $rights=if($s.Value -eq $sid){'ReadAndExecute'}else{'FullControl'}
  $acl.AddAccessRule([Security.AccessControl.FileSystemAccessRule]::new($s,$rights,'ContainerInherit,ObjectInherit','None','Allow'))
 }
 Set-Acl -LiteralPath $root -AclObject $acl
}
function Assert-ProtectedRoot {
 Assert-Plain $root
 $acl=Get-Acl -LiteralPath $root
 if(-not $acl.AreAccessRulesProtected -or (Resolve-Sid $acl.Owner) -ne $ba.Value){throw 'ROOT_ACL_OWNER'}
 $rules=@($acl.GetAccessRules($true,$true,[Security.Principal.SecurityIdentifier]))
 if($rules.Count -ne 3){throw 'ROOT_ACL_COUNT'}
 foreach($s in @($ba,$sy,$id.User)){
  $r=@($rules|Where-Object {$_.IdentityReference.Value -eq $s.Value})
  $want=if($s.Value -eq $sid){[Security.AccessControl.FileSystemRights]::ReadAndExecute -bor [Security.AccessControl.FileSystemRights]::Synchronize}else{[Security.AccessControl.FileSystemRights]::FullControl}
  if($r.Count -ne 1 -or $r[0].AccessControlType.ToString() -ne 'Allow' -or $r[0].FileSystemRights -ne $want){throw 'ROOT_ACL_RIGHTS'}
 }
}
function Get-TaskArgs($name){
 $file=if($name -eq $names[0]){'admin-readonly.ps1'}elseif($name -eq $names[1]){'p2-once.ps1'}else{throw 'TASK_NAME'}
 return ('-NoLogo -NoProfile -NonInteractive -ExecutionPolicy Bypass -File "'+(Join-Path $root $file)+'"')
}
function Assert-Task($name){
 $t=$folder.GetTask($name)
 $d=$t.Definition
 if($d.Triggers.Count -ne 0 -or $d.Actions.Count -ne 1 -or $d.Principal.RunLevel -ne 1 -or $d.Principal.LogonType -ne 3 -or (Resolve-Sid $d.Principal.UserId) -ne $sid -or -not $d.Settings.AllowDemandStart -or $d.Settings.MultipleInstances -ne 2){throw 'TASK_FIXED_PRINCIPAL_OR_TRIGGER'}
 $a=$d.Actions.Item(1)
 if($a.Path -cne $psExe -or $a.Arguments -cne (Get-TaskArgs $name) -or $a.WorkingDirectory -cne $root){throw 'TASK_FIXED_ACTION'}
 $sd=[Security.AccessControl.RawSecurityDescriptor]::new($t.GetSecurityDescriptor(7))
 if($sd.Owner.Value -ne $ba.Value -or -not ($sd.ControlFlags -band [Security.AccessControl.ControlFlags]::DiscretionaryAclProtected)){throw 'TASK_DACL_OWNER'}
 $aces=@($sd.DiscretionaryAcl)
 if($aces.Count -ne 3){throw 'TASK_DACL_COUNT'}
 foreach($ace in $aces){
  if($ace.AceType.ToString() -ne 'AccessAllowed' -or $ace.SecurityIdentifier.Value -notin @($ba.Value,$sy.Value,$sid)){throw 'TASK_DACL_UNEXPECTED'}
 }
 $mine=@($aces|Where-Object {$_.SecurityIdentifier.Value -eq $sid})
 if($mine.Count -ne 1 -or ($mine[0].AccessMask -band 0x500D0116) -ne 0){throw 'TASK_USER_WRITE_OR_DELETE_RIGHTS'}
 if(-not (($mine[0].AccessMask -band 0x20000000) -or ($mine[0].AccessMask -band 0x20))){throw 'TASK_USER_EXECUTE_MISSING'}
 foreach($s in @($ba,$sy)){
  $a=@($aces|Where-Object {$_.SecurityIdentifier.Value -eq $s.Value})
  if($a.Count -ne 1 -or -not (($a[0].AccessMask -band 0x10000000) -or (($a[0].AccessMask -band 0x1f01ff) -eq 0x1f01ff))){throw 'TASK_ADMIN_SYSTEM_FULL_CONTROL_REQUIRED'}
 }
}
function Register-Fixed($name){
 $d=$scheduler.NewTask(0)
 $d.RegistrationInfo.Description='Ch15 G09 fixed owner-approved action; on demand only.'
 $d.Principal.UserId=$sid;$d.Principal.LogonType=3;$d.Principal.RunLevel=1
 $d.Settings.AllowDemandStart=$true;$d.Settings.Enabled=$true;$d.Settings.MultipleInstances=2
 $d.Settings.DisallowStartIfOnBatteries=$false;$d.Settings.StopIfGoingOnBatteries=$false
 # Existing recovery runner has bounded stages; do not terminate it during rollback.
 $d.Settings.ExecutionTimeLimit='PT0S'
 $a=$d.Actions.Create(0);$a.Path=$psExe;$a.Arguments=Get-TaskArgs $name;$a.WorkingDirectory=$root
 $sddl='O:BAG:BAD:P(A;;GA;;;SY)(A;;GA;;;BA)(A;;GRGX;;;'+$sid+')'
 # TASK_CREATE | TASK_DONT_ADD_PRINCIPAL_ACE; never update another task.
 [void]$folder.RegisterTaskDefinition($name,$d,18,$sid,$null,3,$sddl)
}
Assert-Plain $agent;Assert-Plain $cfgPath;Assert-Plain $psExe
$agentTask=Get-AgentTask
if($Apply -and $agentTask.State.ToString() -ne 'Running'){throw 'EXISTING_AGENT_TASK_NOT_RUNNING_NO_CHANGE'}
$scheduler=New-Object -ComObject 'Schedule.Service'
$scheduler.Connect()
$folder=$scheduler.GetFolder('\')
if($Rollback){
 Assert-ProtectedRoot
 $r=Get-Content -LiteralPath $receipt -Raw|ConvertFrom-Json
 if($r.status -ne 'CONFIGURED_AWAIT_REMOTE_SMOKE' -or $r.sid -ne $sid -or (Hash $backup) -ne $r.before_sha -or (Hash $cfgPath) -ne $r.after_sha){throw 'ROLLBACK_RECEIPT_OR_CONFIG_DRIFT'}
 foreach($n in $names){Assert-Task $n;if($folder.GetTask($n).State -in @(2,4)){throw 'OWNED_TASK_RUNNING_NO_ROLLBACK'}}
 Replace-Config ([IO.File]::ReadAllBytes($backup)) $r.after_sha
 foreach($n in $names){$folder.DeleteTask($n,0)}
 Restart-Agent
 Save-Json (Join-Path $root 'rollback-receipt.json') @{status='CONFIG_RESTORED_TASKS_REMOVED';config_sha=(Hash $cfgPath);evidence_retained=$true}
 Write-Output 'CH15_P0_ROLLBACK_COMPLETE; evidence retained; permission rollback only, no clock-state rollback'
 return
}
if(Test-Path -LiteralPath $root){throw 'P0_ROOT_ALREADY_EXISTS_NO_OVERWRITE'}
foreach($n in $names){
 if(Get-ScheduledTask -TaskPath '\' -TaskName $n -ErrorAction SilentlyContinue){throw 'P0_TASK_ALREADY_EXISTS_NO_OVERWRITE'}
}
# Exact known policy from live capabilities. Reject any unreviewed drift.
$baseline=@(
 'whoami','hostname','Get-Date','Get-Culture','Get-Host','wsl.exe --version','wsl.exe --list --verbose',
 'Get-CimInstance Win32_OperatingSystem','Get-Command pwsh','w32tm /query /status','w32tm /query /source','w32tm /query /configuration',
 'wsl.exe -d Ubuntu-24.04 --exec /usr/bin/id',
 'wsl.exe -d Ubuntu-24.04 --exec /usr/bin/uname -r',
 'wsl.exe -d Ubuntu-24.04 --exec /usr/bin/ps -p 1 -o comm=',
 'wsl.exe -d Ubuntu-24.04 --exec /usr/bin/lsb_release -ds',
 'wsl.exe -d Ubuntu-24.04 --exec /usr/bin/systemctl show systemd-timesyncd.service',
 'wsl.exe -d Ubuntu-24.04 --exec /usr/bin/dpkg-query -W systemd-timesyncd wsl-setup',
 'wsl.exe -d Ubuntu-24.04 --exec /usr/bin/docker version',
 'wsl.exe -d Ubuntu-24.04 --exec /usr/bin/docker ps -q',
 'wsl.exe -d Ubuntu-24.04 --exec /usr/bin/timedatectl status'
)
# Prior installed runner validates config.yaml as JSON. Do not guess YAML layout.
$beforeHash=Hash $cfgPath
$cfg=Get-Content -LiteralPath $cfgPath -Raw|ConvertFrom-Json
if($cfg.exec_mode -ne 'allowlist' -or 'script_run' -notin @($cfg.disabled_ops)){throw 'AGENT_POLICY_MISMATCH'}
if(@($cfg.allowed_commands).Count -ne $baseline.Count -or @(Compare-Object $baseline @($cfg.allowed_commands) -CaseSensitive).Count){throw 'COMMAND_BASELINE_DRIFT'}
$paths=@($cfg.file_ops.paths)
if($paths.Count -ne 2){throw 'FILE_SCOPE_DRIFT'}
foreach($p in @((Join-Path $agent 'workspace'),(Join-Path $agent 'uploads'))){
 Assert-Plain $p
 if(@($paths|Where-Object {$_.access -eq 'rw' -and [IO.Path]::GetFullPath($_.path) -eq $p}).Count -ne 1){throw 'FILE_SCOPE_DRIFT'}
}
$created=@();$changed=$false;$afterHash=$null
try{
 New-Item -ItemType Directory -Path $root|Out-Null
 Protect-Root;Assert-ProtectedRoot
 New-Item -ItemType Directory -Path $evidence|Out-Null
 Copy-Item -LiteralPath $cfgPath -Destination $backup
 if((Hash $backup) -ne $beforeHash){throw 'BACKUP_HASH_MISMATCH'}
 $source=Join-Path $root 'clock_diag_windows_recovery.ps1'
 $url='https://raw.githubusercontent.com/silverbjin/Pysical_AI_ROS2/'+$pin+'/Ch15/scripts/clock_diag_windows_recovery.ps1'
 Invoke-WebRequest -UseBasicParsing -Uri $url -OutFile $source
 if((Hash $source) -cne $sha){throw 'P2_SOURCE_HASH_MISMATCH'}
 $header=@'
$ErrorActionPreference='Stop'
$env:PSModulePath=(Join-Path $PSHOME 'Modules')+';'+(Join-Path $env:ProgramFiles 'WindowsPowerShell\Modules')
$env:Path=(Join-Path $env:SystemRoot 'System32')+';'+$env:SystemRoot
Set-Location -LiteralPath $PSScriptRoot
$p=[Security.Principal.WindowsPrincipal]::new([Security.Principal.WindowsIdentity]::GetCurrent())
if(-not $p.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)){throw 'ADMIN_TOKEN_REQUIRED'}
$e=Join-Path $PSScriptRoot 'evidence'
$utf=[Text.UTF8Encoding]::new($false)
function Save($name,$value){[IO.File]::WriteAllText((Join-Path $e $name),($value|ConvertTo-Json -Depth 12),$utf)}
'@
 $smoke=@'
$native=Join-Path $env:SystemRoot 'System32\w32tm.exe'
$run=Join-Path $e ('admin-readonly-'+[guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $run|Out-Null
$codes=@{}
foreach($q in @('configuration','peers','status')){
 & $native /query ('/'+$q) 2>&1|Out-File -LiteralPath (Join-Path $run ($q+'.txt')) -Encoding utf8
 $codes[$q]=$LASTEXITCODE
}
$ok=($codes.configuration -eq 0 -and $codes.peers -eq 0 -and $codes.status -eq 0)
Save 'admin-readonly-latest.json' @{elevated=$true;read_only=$true;exit_codes=$codes;pass=$ok;directory=(Split-Path $run -Leaf)}
if(-not $ok){exit 1}
'@
 $p2=@'
$pin='f2aae0eeb4e81cbaa6d9e9c4aef19258c46c100e'
$sha='9b03a09dafb8873b1d2ab8802037120de330625d7a2ed3e768c42fec2172f82f'
$source=Join-Path $PSScriptRoot 'clock_diag_windows_recovery.ps1'
$marker=Join-Path $PSScriptRoot 'P2-attempted.json'
if(Test-Path -LiteralPath $marker){Save 'p2-dispatch.json' @{status='ALREADY_ATTEMPTED_NO_REPEAT'};exit 1}
$smoke=Get-Content -LiteralPath (Join-Path $e 'admin-readonly-latest.json') -Raw|ConvertFrom-Json
if($smoke.pass -ne $true){throw 'ADMIN_READONLY_SMOKE_REQUIRED'}
if((Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash.ToLowerInvariant() -cne $sha){throw 'P2_SOURCE_DRIFT'}
# Fail closed: no unrelated workloads are stopped; no WSL distro is started.
$running=(& (Join-Path $env:SystemRoot 'System32\wsl.exe') --list --running --quiet|Out-String).Replace([string][char]0,'').Trim()
$rc=$LASTEXITCODE
$native=@(Get-Process -Name @('gz','gazebo','gzserver','gzclient','rviz2','ros2','com.docker.backend') -ErrorAction SilentlyContinue)
if($rc -ne 0 -or $running -or $native.Count){
 Save 'p2-dispatch.json' @{status='WORKLOAD_CENSUS_HOLD';wsl_exit=$rc;running_wsl=([bool]$running);native_count=$native.Count}
 exit 1
}
[IO.File]::WriteAllText($marker,('{"source_pin":"'+$pin+'","single_attempt":true}'),$utf)
Save 'p2-dispatch.json' @{status='RUNNING';source_pin=$pin;source_sha256=$sha;owner_acceptance=$false}
$out=Join-Path $e 'p2'
New-Item -ItemType Directory -Path $out|Out-Null
try{
 & $source -OwnerRecoveryApproved -ObserveAdaptivePoll -SourcePin $pin -SourceSha256 $sha -OutputRoot $out *>&1|Out-File -LiteralPath (Join-Path $e 'p2-console.txt') -Encoding utf8
 Save 'p2-dispatch.json' @{status='RUNNER_RETURNED_REVIEW_REQUIRED';source_pin=$pin;owner_acceptance=$false}
}catch{
 Save 'p2-dispatch.json' @{status='RUNNER_ERROR_REVIEW_REQUIRED';source_pin=$pin;error=$_.Exception.Message;owner_acceptance=$false}
 exit 1
}
'@
 [IO.File]::WriteAllText((Join-Path $root 'admin-readonly.ps1'),($header+[Environment]::NewLine+$smoke),$utf8)
 [IO.File]::WriteAllText((Join-Path $root 'p2-once.ps1'),($header+[Environment]::NewLine+$p2),$utf8)
 foreach($f in @($source,(Join-Path $root 'admin-readonly.ps1'),(Join-Path $root 'p2-once.ps1'))){
  Assert-Plain $f
  $tokens=$null;$errors=$null
  [Management.Automation.Language.Parser]::ParseFile($f,[ref]$tokens,[ref]$errors)|Out-Null
  if($errors.Count){throw 'FIXED_SCRIPT_PARSE_FAIL'}
 }
 foreach($n in $names){Register-Fixed $n;$created+=@($n);Assert-Task $n}
 # Exercise only the read-only admin task; the P2 task is never launched by setup.
 [void]$folder.GetTask($names[0]).Run($null)
 $watch=[Diagnostics.Stopwatch]::StartNew()
 $adminReceipt=Join-Path $evidence 'admin-readonly-latest.json'
 while(-not (Test-Path -LiteralPath $adminReceipt) -and $watch.Elapsed.TotalSeconds -lt 30){Start-Sleep -Milliseconds 250}
 if(-not (Test-Path -LiteralPath $adminReceipt)){throw 'ADMIN_READONLY_TASK_NO_RECEIPT'}
 $smokeResult=Get-Content -LiteralPath $adminReceipt -Raw|ConvertFrom-Json
 if($smokeResult.pass -ne $true){throw 'ADMIN_READONLY_TASK_FAILED'}
 while($folder.GetTask($names[0]).State -in @(2,4) -and $watch.Elapsed.TotalSeconds -lt 35){Start-Sleep -Milliseconds 250}
 if($folder.GetTask($names[0]).State -in @(2,4) -or $folder.GetTask($names[0]).LastTaskResult -ne 0){throw 'ADMIN_READONLY_TASK_EXIT_NOT_VERIFIED'}
 $cfg.allowed_commands=@($cfg.allowed_commands)+$added
 $cfg.file_ops.paths=@($paths)+@([pscustomobject]@{path=$evidence;access='r'})
 $next=$utf8.GetBytes(($cfg|ConvertTo-Json -Depth 100))
 Replace-Config $next $beforeHash
 $changed=$true;$afterHash=Hash $cfgPath
 Save-Json $receipt @{status='CONFIGURED_AWAIT_REMOTE_SMOKE';sid=$sid;before_sha=$beforeHash;after_sha=$afterHash;p2_source_pin=$pin;p2_source_sha256=$sha}
 Save-Json (Join-Path $evidence 'setup-status.json') @{status='CONFIGURED_AWAIT_REMOTE_SMOKE';added_count=$added.Count;read_only_admin_local_smoke=$true;p2_not_run=$true;owner_acceptance=$false}
 Restart-Agent
 Write-Output 'CH15_P0_SETUP_COMPLETE; no clock/service settings changed; P2 not run'
 Write-Output 'NEXT=REMOTE_CAPABILITIES_AND_DIRECT_SMOKE'
}catch{
 $failure=$_.Exception.Message
 $undo=@()
 if($changed){
  try{Replace-Config ([IO.File]::ReadAllBytes($backup)) $afterHash;Restart-Agent}catch{$undo+=@('CONFIG_OR_RELOAD:'+ $_.Exception.Message)}
 }
 foreach($n in $created){
  try{if($folder.GetTask($n).State -in @(2,4)){throw 'TASK_STILL_RUNNING'};$folder.DeleteTask($n,0)}catch{$undo+=@('TASK:'+ $n)}
 }
 Write-Output "CH15_P0_SETUP_FAILED=$failure"
 if($undo.Count){Write-Output ('ROLLBACK_UNVERIFIED='+($undo -join ';'))}else{Write-Output 'OWNED_CHANGES_ROLLBACK_COMPLETE'}
 throw 'P0_SETUP_HOLD; protected evidence retained'
}
