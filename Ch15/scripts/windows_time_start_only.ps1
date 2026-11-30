[CmdletBinding()]
param([switch]$LibraryOnly,[switch]$StartOnlyApproved,[string]$SourcePin,[string]$SourceSha256,
[string]$OutputRoot=(Join-Path $HOME 'ch15-windows-start-only-evidence'))
$ErrorActionPreference='Stop'
$script:utf8=New-Object System.Text.UTF8Encoding($false)
$script:root=$null
$script:channel='Microsoft-Windows-Time-Service/Operational'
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

function Check-Source($Q,$S) {
    if($Q.source_exit -ne 0 -or $Q.status_exit -ne 0){return $false}
    return ((($Q.source -split ',')[0].Trim().ToLowerInvariant()) -in @(Get-Peers $S))
}

function Same-Config($A,$B) {
    return ($A.start -eq $B.start -and $A.delayed -eq $B.delayed -and $A.type -ceq $B.type -and $A.peers -ceq $B.peers -and $A.ntp_enabled -eq $B.ntp_enabled)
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
}
'@
}

function Trigger-Class($Rows){
    $x=@($Rows)
    $ds='3:1:1ce20aba-9851-4421-9430-1ddeb766e809:0'
    $de='3:2:ddaf516e-58c2-4866-9574-c3b615d42ea1:0'
    $ns='2:1:4f27f2de-14e2-430b-a549-7cd48cbc8245:0'
    $ne='2:2:cc4ba62a-162e-4648-847a-b6bdf993e335:0'
    if($x.Count -eq 2 -and $ns -cin $x -and $ne -cin $x){return 'NETWORK_ON_OFF'}
    if(($x.Count -eq 1 -and $ds -cin $x) -or ($x.Count -eq 2 -and $ds -cin $x -and $de -cin $x)){return 'DOMAIN_TRIGGER'}
    if($x.Count -eq 0){return 'NO_TRIGGER'}
    return 'OTHER_OR_UNSUPPORTED'
}

function Now-Qpc {return [double][Diagnostics.Stopwatch]::GetTimestamp()/[Diagnostics.Stopwatch]::Frequency}
function Wait-Qpc([double]$Seconds){if($Seconds -gt 0){Start-Sleep -Milliseconds ([int][Math]::Ceiling($Seconds*1000))}}
function Read-Snapshot([string]$Phase){
    $s=Get-State
    Initialize-TriggerApi
    $tr=@([Ch15TriggerNative]::Read('W32Time'))
    $qc=Native 'sc.exe' @('qc','W32Time') 15 ($Phase+'-qc');Require-Ok $qc 'SC_QC_FAILED'
    $registry=@(Read-PollRegistry)
    $tasks=@(Read-LifeTasks $Phase)
    if(-not $registry.Count -or -not $tasks.Count){throw 'CONFIG_BACKUP_UNAVAILABLE'}
    $snap=@{state=$s;triggers=$tr;qc=$qc.stdout;registry_json=(ConvertTo-Json -InputObject $registry -Compress -Depth 16);tasks_json=(ConvertTo-Json -InputObject $tasks -Compress -Depth 16)}
    Save-Json ($Phase+'-snapshot.json') $snap
    return $snap
}
function Same-Static($A,$B){
    return ((Same-Config $A.state $B.state) -and (@($A.triggers) -join '|') -ceq (@($B.triggers) -join '|') -and $A.qc -ceq $B.qc -and $A.registry_json -ceq $B.registry_json -and $A.tasks_json -ceq $B.tasks_json)
}
function Is-Expected($S){
    return ($S.state.state -eq 'Stopped' -and $S.state.start -eq 3 -and $S.state.peers -ceq 'time.windows.com,0x9' -and $S.state.type -eq 'NTP' -and $S.state.ntp_enabled -eq 1 -and (Trigger-Class $S.triggers) -eq 'NETWORK_ON_OFF')
}
function Event-Head([string]$Phase){
    $log=Get-WinEvent -ListLog $script:channel -ErrorAction Stop
    if(-not $log.IsEnabled){throw 'TIME_OPERATIONAL_DISABLED_NO_CHANGE'}
    $last=@()
    try{$last=@(Get-WinEvent -LogName $script:channel -MaxEvents 1 -ErrorAction Stop)}
    catch{if($_.FullyQualifiedErrorId -notmatch 'NoMatchingEventsFound'){throw}}
    $id=if($last.Count){[long]$last[0].RecordId}else{0L}
    $head=@{record_id=$id;record_count=$log.RecordCount;oldest_record=$log.OldestRecordNumber;qpc_s=(Now-Qpc);enabled=$true}
    Save-Json ($Phase+'-event-head.json') $head
    return $head
}
function Read-NewEvents([string]$Phase,$Base){
    $end=Event-Head $Phase
    if($end.record_id -lt $Base.record_id -or ($Base.record_id -gt 0 -and $end.oldest_record -gt ($Base.record_id+1))){throw 'EVENT_LOG_RESET_OR_GAP'}
    $rows=@()
    if($end.record_id -gt $Base.record_id){
        $query="*[System[EventRecordID > $($Base.record_id) and EventRecordID <= $($end.record_id)]]"
        $ev=@(Get-WinEvent -LogName $script:channel -FilterXPath $query -MaxEvents 2001 -ErrorAction Stop | Sort-Object RecordId)
        if($ev.Count -gt 2000){throw 'EVENT_COVERAGE_LIMIT'}
        foreach($e in $ev){$rows+=@{record=[long]$e.RecordId;id=[int]$e.Id;time=$e.TimeCreated;xml=$e.ToXml()}}
        if($rows.Count -ne ($end.record_id-$Base.record_id)){throw 'EVENT_RECORD_COVERAGE_GAP'}
    }
    $r=@{baseline_record=$Base.record_id;end_record=$end.record_id;count=$rows.Count;state=$(if($rows.Count){'OK'}else{'NO_MATCH'});events=$rows}
    Save-Json ($Phase+'-events.json') $r
    return $r
}
function Observe-Service {
    $svc=Get-CimInstance Win32_Service -Filter "Name='W32Time'" -OperationTimeoutSec 5
    if(-not $svc){throw 'SERVICE_QUERY_FAILED'}
    $udp=@(Get-NetUDPEndpoint -ErrorAction Stop|Where-Object LocalPort -eq 123|Select-Object LocalAddress,LocalPort,OwningProcess)
    $own=@($udp|Where-Object {$svc.ProcessId -gt 0 -and $_.OwningProcess -eq $svc.ProcessId})
    return @{state=$svc.State;pid=$svc.ProcessId;exit_code=$svc.ExitCode;service_exit_code=$svc.ServiceSpecificExitCode;udp123=$udp;pid_socket_count=$own.Count}
}
function Read-Sync([string]$Phase){
    $s=Native 'w32tm.exe' @('/query','/source') 5 ($Phase+'-source')
    $t=Native 'w32tm.exe' @('/query','/status','/verbose') 5 ($Phase+'-status')
    $q=@{source=$s.stdout.Trim();source_exit=$s.exit;status_exit=$t.exit;sync=(Parse-SyncStatus $t.stdout)}
    Save-Json ($Phase+'-sync.json') $q
    return $q
}
function Invoke-OneStart {return (Native 'sc.exe' @('start','W32Time') 20 'ordinary-start')}
function Invoke-OneStop {return (Native 'sc.exe' @('stop','W32Time') 20 'restore-stop')}
function Restore-Start($Original){
    $script:status.rollback='FAILED_OR_UNVERIFIED'
    try{
        $s=Get-State
        if($s.state -ne 'Stopped'){
            if($script:status.concurrent_restart_detected){throw 'EXTERNAL_RESTART_NO_AUTOMATIC_STOP'}
            $pre=Read-Snapshot 'restore-before'
            if(-not (Same-Static $Original $pre)){throw 'EXTERNAL_CONFIG_CHANGE_NO_AUTOMATIC_STOP'}
            if($pre.state.state -ne 'Stopped'){
                Require-Ok (Invoke-OneStop) 'RESTORE_STOP_FAILED'
                $deadline=(Now-Qpc)+20
                while((Get-State).state -ne 'Stopped' -and (Now-Qpc) -lt $deadline){Wait-Qpc 1}
            }
        }
        $after=Read-Snapshot 'restore-after'
        if($after.state.state -ne 'Stopped' -or -not (Same-Static $Original $after)){throw 'RESTORE_STATE_OR_CONFIG_MISMATCH'}
        $script:status.rollback='VERIFIED';Note 'ORIGINAL_STOPPED_STATE_RESTORED'
    }catch{$script:status.rollback_error=$_.Exception.Message;Note ('ROLLBACK_UNVERIFIED '+$_.Exception.Message)}
}
function Set-Hold([string]$Reason){$script:status.reason=$Reason;$script:status.result='START_ONLY_PREFLIGHT_HOLD';Note ('PREFLIGHT_HOLD='+$Reason)}
function Safe-Refs($Rows){return ((Check-Offsets $Rows -ReachableOnly) -and [Math]::Abs($Rows[0].median_s-$Rows[1].median_s) -le .2 -and $Rows[0].max_abs_s -le 30 -and $Rows[1].max_abs_s -le 30)}
function Run-Observation($Original,$Base){
    $t0=Now-Qpc;$script:status.start_qpc_s=$t0;$script:status.start_attempts=1
    $script:status.clock_correction_possible=$true;$script:attempted=$true
    Note 'ORDINARY_SERVICE_START_ONCE'
    $r=Invoke-OneStart;$script:status.start_exit=$r.exit
    if($r.exit -eq 1056){$script:attempted=$false;$script:status.concurrent_start_detected=$true;Set-Hold 'CONCURRENT_START_NO_OWNERSHIP';return}
    $timeline=@();$syncs=@();$nextSync=0.
    do{
        $t=Now-Qpc;$i=$timeline.Count+1;$o=Observe-Service
        $row=@{index=$i;qpc_s=$t;elapsed_s=($t-$t0);end_qpc_s=(Now-Qpc);observation=$o}
        if($timeline.Count -gt 0 -and $timeline[-1].observation.state -eq 'Stopped' -and $o.state -eq 'Running'){
            $script:status.concurrent_restart_detected=$true
        }
        $timeline+=$row
        Save-Json 'timeline.json' $timeline
        if($row.elapsed_s -ge $nextSync -and $o.state -eq 'Running'){
            $q=Read-Sync ("sample-$i")
            $syncs+=@{index=$i;qpc_s=(Now-Qpc);healthy=(Check-Sync $q $Original.state);sync=$q.sync;source=$q.source;source_exit=$q.source_exit;status_exit=$q.status_exit}
            Save-Json 'sync-observations.json' $syncs
            $nextSync=$row.elapsed_s+15
        }
        if($row.elapsed_s -ge 180){break}
        if($timeline.Count -ge 100){throw 'OBSERVATION_SAMPLE_LIMIT'}
        $next=[Math]::Min(180,$row.elapsed_s+2)
        Wait-Qpc ([Math]::Max(0,($t0+$next)-(Now-Qpc)))
    }while($true)
    $script:status.observed_s=$timeline[-1].elapsed_s;$script:status.samples=$timeline.Count
    $gaps=@();for($i=1;$i -lt $timeline.Count;$i++){$gaps+=($timeline[$i].qpc_s-$timeline[$i-1].qpc_s)}
    $maxGap=if($gaps.Count){($gaps|Measure-Object -Maximum).Maximum}else{0}
    $script:status.max_sample_gap_s=$maxGap;$script:status.first_sample_delay_s=$timeline[0].elapsed_s
    $script:status.coverage_complete=($timeline[-1].elapsed_s -ge 180 -and $timeline[0].elapsed_s -le 12 -and $maxGap -le 12)
    $refs=@(Measure-Refs 'after')
    $final=Read-Snapshot 'observed-final'
    $events=Read-NewEvents 'observed' $Base
    $script:status.config_unchanged=Same-Static $Original $final
    $script:status.external_offsets_pass=Check-Offsets $refs
    $script:status.external_reference_coverage=Check-Offsets $refs -ReachableOnly
    $script:status.new_event_count=$events.count
    $script:status.new_start_events=@($events.events|Where-Object id -eq 257).Count
    $script:status.new_stop_events=@($events.events|Where-Object id -eq 258).Count
    $script:status.new_source_events=@($events.events|Where-Object id -eq 265).Count
    $script:status.running_samples=@($timeline|Where-Object {$_.observation.state -eq 'Running'}).Count
    $script:status.stopped_samples=@($timeline|Where-Object {$_.observation.state -eq 'Stopped'}).Count
    $script:status.healthy_samples=@($syncs|Where-Object healthy -eq $true).Count
    $script:status.final_observed_state=$final.state.state
    $script:status.result='START_ONLY_OBSERVED_REVIEW_REQUIRED'
    if(-not $script:status.coverage_complete -or -not $script:status.config_unchanged -or -not $script:status.external_reference_coverage -or $r.exit -ne 0){$script:status.result='START_ONLY_OBSERVATION_HOLD'}
}
function Run-StartExperiment {
    $original=$null;$base=$null;$script:attempted=$false
    $script:status=@{schema='ch15.start-only.v1';result='START_ONLY_INCOMPLETE';execution_status='INCOMPLETE';acceptance_status='HOLD';rollback='NOT_NEEDED';start_attempts=0;clock_correction_possible=$false;owner_environment_acceptance=$false;requested_observation_s=180;source_pin=$SourcePin;source_sha256=$SourceSha256}
    try{
        $s=Get-State;Write-Backup $s
        $original=Read-Snapshot 'original'
        $m=Get-Management;Save-Json 'management.json' $m
        try{Check-Preflight $original.state $m}catch{Set-Hold $_.Exception.Message;return}
        if(-not (Is-Expected $original) -or $s.state -ne 'Stopped' -or -not (Same-Config $s $original.state)){Set-Hold 'EXPECTED_NETWORK_STOPPED_0X9_NOT_PRESENT';return}
        $refs=@(Measure-Refs 'before')
        if(-not (Safe-Refs $refs)){Set-Hold 'EXTERNAL_REFERENCE_UNSAFE_OR_UNAVAILABLE';return}
        $base=Event-Head 'before'
        $pre=Read-Snapshot 'pre-start'
        if(-not (Is-Expected $pre) -or -not (Same-Static $original $pre)){Set-Hold 'STATE_OR_CONFIG_CHANGED_NO_START';return}
        try{Check-Preflight $pre.state (Get-Management)}catch{Set-Hold $_.Exception.Message;return}
        $base=Event-Head 'pre-start'
        if((Get-State).state -ne 'Stopped'){Set-Hold 'SERVICE_ALREADY_STARTED_NO_CHANGE';return}
        Run-Observation $original $base
    }catch{$script:status.error=$_.Exception.Message;$script:status.error_location=$_.ScriptStackTrace;Note ('START_ONLY_ERROR '+$_.Exception.Message)}
    finally{
        if($script:attempted){
            try{Restore-Start $original}catch{$script:status.rollback='FAILED_OR_UNVERIFIED';$script:status.rollback_error=$_.Exception.Message}
            try{[void](Read-NewEvents 'post-restore' $base)}catch{$script:status.post_restore_events_error=$_.Exception.Message}
        }
        $complete=($script:status.result -in @('START_ONLY_PREFLIGHT_HOLD','START_ONLY_OBSERVED_REVIEW_REQUIRED','START_ONLY_OBSERVATION_HOLD') -and -not $script:status.error -and ((-not $script:attempted -and $script:status.rollback -eq 'NOT_NEEDED') -or ($script:attempted -and $script:status.rollback -eq 'VERIFIED')))
        $script:status.execution_status=if($complete){'COMPLETE'}else{'INCOMPLETE'}
        if(-not $complete){$script:status.result='START_ONLY_INCOMPLETE'}
        try{Pack}catch{
            $script:status.archive_error=$_.Exception.Message
            $script:status.result='START_ONLY_INCOMPLETE'
            $script:status.execution_status='INCOMPLETE'
            try{Save-Json 'status.json' $script:status}catch{}
            throw 'START_ONLY_EVIDENCE_PACK_FAILED'
        }
        Write-Host "EXECUTION_STATUS=$($script:status.execution_status)"
        Write-Host "ACCEPTANCE_STATUS=HOLD"
        Write-Host $script:status.result
        Write-Host "ROLLBACK=$($script:status.rollback)"
        Write-Host 'NEXT_ACTION=UPLOAD_EVIDENCE_FOR_REVIEW; NO_AUTOMATIC_RETRY'
        if(-not $complete){throw 'START_ONLY_EXECUTION_INCOMPLETE'}
    }
}
if($LibraryOnly){return}
if(-not $StartOnlyApproved -or $SourcePin -notmatch '^[0-9a-f]{40}$' -or $SourceSha256 -notmatch '^[0-9a-f]{64}$' -or (Get-FileHash -LiteralPath $PSCommandPath -Algorithm SHA256).Hash.ToLowerInvariant() -ne $SourceSha256){throw 'APPROVAL_OR_SOURCE_HASH_INVALID'}
$principal=New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
if(-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)){throw 'ELEVATED_POWERSHELL_REQUIRED'}
$mutex=New-Object Threading.Mutex($false,'Global\Ch15WindowsTimeRecovery')
$owned=$false
try{
    $owned=$mutex.WaitOne(0)
    if(-not $owned){throw 'ANOTHER_RECOVERY_RUNNING'}
    $script:root=Join-Path $OutputRoot ([Guid]::NewGuid().ToString('N'))
    New-Item -ItemType Directory -Path $script:root -Force|Out-Null
    Copy-Item -LiteralPath $PSCommandPath -Destination (Join-Path $script:root 'executed-source.ps1')
    Save-Json 'source-receipt.json' @{pin=$SourcePin;sha256=$SourceSha256;start_only_approved=$true}
    Run-StartExperiment
}finally{if($owned){$mutex.ReleaseMutex()};$mutex.Dispose()}
