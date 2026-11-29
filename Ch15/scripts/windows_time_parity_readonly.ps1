[CmdletBinding()]
param([switch]$LibraryOnly,[string]$SourcePin,[string]$SourceSha256,
      [ValidateRange(60,600)][int]$Seconds=60,
      [string]$OutputRoot=(Join-Path $HOME 'ch15-windows-parity-evidence'))
$ErrorActionPreference='Stop'
$script:utf8=New-Object System.Text.UTF8Encoding($false)
$script:root=$null
function Qpc {return [double][Diagnostics.Stopwatch]::GetTimestamp()/[Diagnostics.Stopwatch]::Frequency}
function Save([string]$Name,$Value){
    [IO.File]::WriteAllText((Join-Path $script:root $Name),(ConvertTo-Json -InputObject $Value -Depth 16),$script:utf8)
}
function Probe([string]$Name,[scriptblock]$Body){
    $start=Qpc
    try{
        $data=@(& $Body)
        $state=if($data.Count){'OK'}else{'NO_MATCH'}
        $r=[ordered]@{probe=$Name;state=$state;count=$data.Count;data=$data;error=$null;start_qpc_s=$start;end_qpc_s=(Qpc)}
    }catch{
        $state=if($_.FullyQualifiedErrorId -match 'NoMatchingEventsFound|CmdletizationQuery_NotFound'){'NO_MATCH'}else{'ERROR'}
        $r=[ordered]@{probe=$Name;state=$state;count=0;data=@();error=$_.Exception.Message;error_id=$_.FullyQualifiedErrorId;start_qpc_s=$start;end_qpc_s=(Qpc)}
    }
    Save ($Name+'.json') $r
    return $r
}
function Native-Read([string]$Name,[string]$Exe,[string[]]$ArgsList,[int]$Timeout=20){
    $start=Qpc
    $r=[ordered]@{probe=$Name;exe=$Exe;args=$ArgsList;state='ERROR';exit=$null;stdout='';stderr='';start_qpc_s=$start;end_qpc_s=$null}
    $p=New-Object Diagnostics.Process
    try{
        $psi=New-Object Diagnostics.ProcessStartInfo
        $psi.FileName=Join-Path $env:SystemRoot ('System32\'+$Exe)
        $psi.Arguments=$ArgsList -join ' '
        $psi.UseShellExecute=$false;$psi.RedirectStandardOutput=$true;$psi.RedirectStandardError=$true;$psi.CreateNoWindow=$true
        $p.StartInfo=$psi
        if(-not $p.Start()){throw 'PROCESS_START_FAILED'}
        $o=$p.StandardOutput.ReadToEndAsync();$e=$p.StandardError.ReadToEndAsync()
        if(-not $p.WaitForExit($Timeout*1000)){
            $p.Kill();[void]$p.WaitForExit(5000);$r.state='TIMEOUT'
        }else{
            $r.exit=$p.ExitCode;$r.stdout=$o.GetAwaiter().GetResult();$r.stderr=$e.GetAwaiter().GetResult()
            $r.state=if($r.exit -eq 0){'OK'}else{'NATIVE_NONZERO'}
        }
    }catch{$r.error=$_.Exception.Message}
    finally{$p.Dispose();$r.end_qpc_s=Qpc;Save ($Name+'.json') $r}
    return $r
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
function Classify([string]$Trigger,[string]$State,[string]$Sync){
    if($State -eq 'Stopped' -and $Trigger -eq 'NETWORK_ON_OFF'){return 'NETWORK_ALREADY_CONFIGURED_SERVICE_STOPPED'}
    if($State -eq 'Stopped' -and $Trigger -eq 'DOMAIN_TRIGGER'){return 'DOMAIN_TRIGGER_SERVICE_STOPPED'}
    if($State -eq 'Stopped'){return 'SERVICE_STOPPED_OTHER_TRIGGER'}
    if($State -eq 'Running' -and $Sync -eq 'HEALTHY'){return 'RUNNING_SYNC_HEALTHY_OBSERVED'}
    if($State -eq 'Running' -and $Sync -eq 'HEALTHY_OTHER_SOURCE'){return 'RUNNING_SYNC_HEALTHY_OTHER_SOURCE'}
    if($State -eq 'Running' -and $Sync -eq 'UNHEALTHY'){return 'RUNNING_SYNC_UNHEALTHY'}
    return 'STATE_OR_SYNC_UNCONFIRMED'
}
function Registry-Rows{
    $base='HKLM:\SYSTEM\CurrentControlSet\Services\W32Time'
    foreach($section in @('Config','Parameters','TimeProviders','TriggerInfo')){
        $path=Join-Path $base $section
        if(-not (Test-Path -LiteralPath $path)){[ordered]@{section=$section;missing=$true};continue}
        $keys=@(Get-Item -LiteralPath $path)+@(Get-ChildItem -LiteralPath $path -Recurse)
        foreach($key in ($keys|Sort-Object Name)){
            foreach($name in ($key.GetValueNames()|Sort-Object)){
                [ordered]@{key=$key.Name;name=$name;kind=$key.GetValueKind($name).ToString();value=$key.GetValue($name,$null,[Microsoft.Win32.RegistryValueOptions]::DoNotExpandEnvironmentNames)}
            }
        }
    }
}
function Service-State{
    $svc=Get-CimInstance Win32_Service -Filter "Name='W32Time'"
    if(-not $svc){throw 'W32TIME_NOT_FOUND'}
    $base='HKLM:\SYSTEM\CurrentControlSet\Services\W32Time'
    $cfg=Get-ItemProperty -LiteralPath $base
    $par=Get-ItemProperty -LiteralPath ($base+'\Parameters')
    [ordered]@{state=$svc.State;start_mode=$svc.StartMode;start=[int]$cfg.Start;process_id=$svc.ProcessId;exit_code=$svc.ExitCode;service_exit_code=$svc.ServiceSpecificExitCode;type=$par.Type;peer=$par.NtpServer;ntp_enabled=(Get-ItemProperty -LiteralPath ($base+'\TimeProviders\NtpClient')).Enabled}
}
function IP-State{
    # Only local address state, no network adapters changed.
    Get-NetIPAddress | Select-Object InterfaceIndex,InterfaceAlias,AddressFamily,IPAddress,AddressState,PrefixOrigin,SkipAsSource
}
function UDP-State{
    # Socket ownership only; no new bind to UDP123 and no packet capture.
    foreach($e in @(Get-NetUDPEndpoint | Where-Object LocalPort -eq 123)){
        $p=Get-Process -Id $e.OwningProcess -ErrorAction SilentlyContinue
        $services=@(Get-CimInstance Win32_Service -Filter ("ProcessId="+$e.OwningProcess) | Select-Object -ExpandProperty Name)
        [ordered]@{local_address=$e.LocalAddress;local_port=$e.LocalPort;pid=$e.OwningProcess;process=$p.ProcessName;services=$services}
    }
}
function Event-Probe([string]$Name,[string]$Channel,[string]$Provider,[int[]]$Ids,[string]$Match){
    $log=Probe ($Name+'-channel') {Get-WinEvent -ListLog $Channel | Select-Object LogName,IsEnabled,RecordCount,OldestRecordNumber}
    if($log.state -ne 'OK' -or -not $log.data[0].IsEnabled){
        Save ($Name+'.json') @{probe=$Name;state='CHANNEL_UNAVAILABLE_OR_DISABLED';count=0;data=@();channel_state=$log.state}
        return
    }
    $filter=@{LogName=$Channel;StartTime=(Get-Date).AddHours(-48)}
    if($Provider){$filter.ProviderName=$Provider}
    if($Ids.Count){$filter.Id=$Ids}
    $r=Probe $Name {
        $events=@(Get-WinEvent -FilterHashtable $filter -MaxEvents 2000 -ErrorAction Stop)
        $matchedEvents=@()
        foreach($e in $events){
            $xml=$e.ToXml()
            if(-not $Match -or $xml -match $Match){
                $matchedEvents+= [ordered]@{record_id=$e.RecordId;id=$e.Id;time=$e.TimeCreated;provider=$e.ProviderName;xml=$xml}
            }
        }
        # Include search coverage even when no matched events exist.
        [ordered]@{scanned=$events.Count;limit=2000;truncation_possible=($events.Count -ge 2000);matched=$matchedEvents.Count;events=$matchedEvents;match_result=$(if($matchedEvents.Count){'MATCH'}else{'NO_MATCH'})}
    }
}
function Task-Snapshot([string]$Phase){
    Probe ($Phase+'-tasks') {
        $tasks=@(Get-ScheduledTask -TaskPath '\Microsoft\Windows\Time Synchronization\' -ErrorAction Stop | Sort-Object TaskName)
        foreach($t in $tasks){
            $i=Get-ScheduledTaskInfo -TaskName $t.TaskName -TaskPath $t.TaskPath
            $xml=[string](Export-ScheduledTask -TaskName $t.TaskName -TaskPath $t.TaskPath)
            [ordered]@{name=$t.TaskName;enabled=$t.Settings.Enabled;state=$t.State;last_run=$i.LastRunTime;next_run=$i.NextRunTime;last_result=$i.LastTaskResult;missed=$i.NumberOfMissedRuns;xml=$xml}
        }
    }
}
function Snapshot([string]$Phase){
    $s=Probe ($Phase+'-service') {Service-State}
    $t=Probe ($Phase+'-typed-trigger') {Initialize-TriggerApi;[Ch15TriggerNative]::Read('W32Time')}
    $reg=Probe ($Phase+'-registry') {Registry-Rows}
    $tasks=Task-Snapshot $Phase
    $qc=Native-Read ($Phase+'-sc-qc') 'sc.exe' @('qc','W32Time')
    $tr=Native-Read ($Phase+'-sc-trigger') 'sc.exe' @('qtriggerinfo','W32Time')
    $q=Native-Read ($Phase+'-status') 'w32tm.exe' @('/query','/status','/verbose')
    $source=Native-Read ($Phase+'-source') 'w32tm.exe' @('/query','/source')
    [void](Native-Read ($Phase+'-configuration') 'w32tm.exe' @('/query','/configuration'))
    [void](Native-Read ($Phase+'-peers') 'w32tm.exe' @('/query','/peers'))
    $sync=Parse-SyncStatus $q.stdout
    $numeric=($null -ne $sync.leap -and $null -ne $sync.stratum -and $null -ne $sync.last_error -and $null -ne $sync.reference_id -and $null -ne $sync.age_s)
    $sourceMatch=$false
    if($s.state -eq 'OK' -and $source.state -eq 'OK'){
        $hosts=@($s.data[0].peer -split '\s+' | ForEach-Object {($_ -split ',')[0]})
        $sourceMatch=(($source.stdout.Trim() -split ',')[0] -in $hosts)
    }
    $syncClass=if($q.state -ne 'OK' -or -not $numeric){'UNAVAILABLE'}elseif($sync.healthy -and $sourceMatch){'HEALTHY'}elseif($sync.healthy){'HEALTHY_OTHER_SOURCE'}else{'UNHEALTHY'}
    $triggerClass=if($t.state -eq 'ERROR'){'UNAVAILABLE'}else{Trigger-Class $t.data}
    $service=if($s.state -eq 'OK'){$s.data[0].state}else{'UNKNOWN'}
    $decision=[ordered]@{service=$service;trigger_class=$triggerClass;sync=$syncClass;numeric_sync=$sync;source_match=$sourceMatch;source_text=$source.stdout.Trim();classification=(Classify $triggerClass $service $syncClass);core_collected=($s.state -eq 'OK' -and $t.state -in @('OK','NO_MATCH') -and $reg.state -eq 'OK' -and $tasks.state -eq 'OK' -and $qc.state -eq 'OK' -and $tr.state -eq 'OK')}
    Save ($Phase+'-decision.json') $decision
    return $decision
}
function References([string]$Phase){
    foreach($server in @('time.windows.com','time.cloudflare.com')){
        [void](Probe ($Phase+'-dns-'+$server) {Resolve-DnsName -Name $server -ErrorAction Stop | Select-Object Name,Type,IPAddress})
        $r=Native-Read ($Phase+'-stripchart-'+$server) 'w32tm.exe' @('/stripchart',"/computer:$server",'/dataonly','/samples:5','/period:1') 35
        $values=@()
        foreach($line in ($r.stdout -split '\r?\n')){
            if($line -match '(?i)([+-]\d+(?:[.,]\d+)?)\s*s\s*$'){$values+=[double]::Parse($Matches[1].Replace(',','.'),[Globalization.CultureInfo]::InvariantCulture)}
        }
        [ordered]@{server=$server;native_state=$r.state;count=$values.Count;offsets_s=$values;transport='STRIPCHART_EPHEMERAL_SOURCE_PORT_NOT_SERVICE_PATH'}
    }
}
function Pack-Parity {
    $manifest=@(Get-ChildItem -LiteralPath $script:root -File -Recurse | Sort-Object FullName | ForEach-Object {
        (Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash.ToLowerInvariant()+'  '+$_.FullName.Substring($script:root.Length+1).Replace('\','/')
    })
    [IO.File]::WriteAllLines((Join-Path $script:root 'manifest.sha256'),[string[]]$manifest,$script:utf8)
    $zip=$script:root+'.zip'
    Compress-Archive -Path (Join-Path $script:root '*') -DestinationPath $zip
    [IO.File]::WriteAllText($zip+'.sha256',((Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash.ToLowerInvariant()+'  '+(Split-Path $zip -Leaf)+[Environment]::NewLine),$script:utf8)
    Write-Host "EVIDENCE=$zip";Write-Host "SHA256=$zip.sha256"
}
if($LibraryOnly){return}
if($SourcePin -notmatch '^[0-9a-f]{40}$' -or $SourceSha256 -notmatch '^[0-9a-f]{64}$' -or (Get-FileHash -LiteralPath $PSCommandPath -Algorithm SHA256).Hash.ToLowerInvariant() -ne $SourceSha256){throw 'SOURCE_HASH_INVALID'}
$principal=New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
$admin=$principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
$script:root=Join-Path $OutputRoot ([Guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $script:root -Force|Out-Null
$status=[ordered]@{schema='ch15.windows.parity.v1';execution_status='INCOMPLETE';acceptance_status='NOT_EVALUATED';owner_environment_acceptance=$false;mutations_attempted=0;requested_observation_s=$Seconds;source_pin=$SourcePin;source_sha256=$SourceSha256}
try{
    Copy-Item -LiteralPath $PSCommandPath -Destination (Join-Path $script:root 'executed-source.ps1')
    Save 'source-receipt.json' @{pin=$SourcePin;sha256=$SourceSha256;read_only=$true}
    Save 'environment.json' @{
        hostname=$env:COMPUTERNAME;ci=[bool]($env:GITHUB_ACTIONS -eq 'true');ps_version=$PSVersionTable.PSVersion.ToString();ps_edition=$PSVersionTable.PSEdition;process_bits=[IntPtr]::Size*8;admin=$admin;culture=(Get-Culture).Name;ui_culture=(Get-UICulture).Name;console_encoding=[Console]::OutputEncoding.WebName;qpc_frequency=[Diagnostics.Stopwatch]::Frequency;utc_at_start=[DateTime]::UtcNow.ToString('o')
    }
    [void](Probe 'os' {Get-CimInstance Win32_OperatingSystem|Select-Object Caption,Version,BuildNumber,OSArchitecture,LastBootUpTime,InstallDate})
    [void](Probe 'host-management' {
        $c=Get-CimInstance Win32_ComputerSystem
        [ordered]@{part_of_domain=$c.PartOfDomain;hypervisor_present=$c.HypervisorPresent;w32time_policy=(Test-Path 'HKLM:\SOFTWARE\Policies\Microsoft\W32Time');mdm_policy=(Test-Path 'HKLM:\SOFTWARE\Microsoft\PolicyManager\current\device\ADMX_W32Time')}
    })
    [void](Native-Read 'wsl-version' 'wsl.exe' @('--version'))
    [void](Native-Read 'wsl-inventory' 'wsl.exe' @('--list','--verbose'))
    [void](Probe 'network-adapters' {Get-NetAdapter | Select-Object Name,InterfaceDescription,Status,ifIndex,LinkSpeed})
    [void](Probe 'network-profiles' {Get-NetConnectionProfile|Select-Object InterfaceIndex,InterfaceAlias,NetworkCategory,IPv4Connectivity,IPv6Connectivity})
    [void](Probe 'firewall-profiles' {Get-NetFirewallProfile | Select-Object Name,Enabled,DefaultInboundAction,DefaultOutboundAction})
    Write-Host 'PARITY_BASELINE_READ_ONLY'
    $before=Snapshot 'before'
    Save 'before-references.json' @(References 'before')
    $start=Qpc;$timeline=@()
    do{
        $i=$timeline.Count+1
        $t=Qpc
        $s=Probe ("sample-$i-service") {Service-State}
        $ip=Probe ("sample-$i-ip") {IP-State}
        $udp=Probe ("sample-$i-udp123") {UDP-State}
        $timeline+= [ordered]@{index=$i;qpc_s=$t;elapsed_s=($t-$start);end_qpc_s=(Qpc);service=$(if($s.state -eq 'OK'){$s.data[0].state}else{'UNKNOWN'});service_probe=$s.state;ip_probe=$ip.state;udp_probe=$udp.state;udp_count=$udp.count}
        Save 'timeline.json' $timeline
        if((Qpc)-$start -lt $Seconds){Start-Sleep -Seconds 10}
    }while(($timeline[-1].elapsed_s -lt $Seconds) -and $timeline.Count -lt ([Math]::Ceiling($Seconds/10)+3))
    $after=Snapshot 'after'
    Save 'after-references.json' @(References 'after')
    Event-Probe 'scm' 'System' 'Service Control Manager' @(7000,7001,7023,7024,7031,7034,7035,7036,7040) 'W32Time|Windows Time'
    Event-Probe 'boot' 'System' 'Microsoft-Windows-Kernel-General' @(12,13) ''
    Event-Probe 'time-service' 'System' 'Microsoft-Windows-Time-Service' @() ''
    Event-Probe 'time-operational' 'Microsoft-Windows-Time-Service/Operational' '' @() ''
    Event-Probe 'task-operational' 'Microsoft-Windows-TaskScheduler/Operational' '' @() 'Time Synchronization|W32Time'
    Event-Probe 'network-operational' 'Microsoft-Windows-NetworkProfile/Operational' '' @() ''
    $status.before_class=$before.classification;$status.after_class=$after.classification
    $status.observed_s=$timeline[-1].elapsed_s;$status.samples=$timeline.Count
    $status.coverage_complete=($admin -and $before.core_collected -and $after.core_collected -and $status.observed_s -ge $Seconds -and @($timeline|Where-Object {$_.service_probe -ne 'OK' -or $_.ip_probe -eq 'ERROR' -or $_.udp_probe -eq 'ERROR'}).Count -eq 0)
    $status.execution_status=if($status.coverage_complete){'COMPLETE'}else{'PARTIAL'}
    $status.note='No remediation or synchronization requested; external stripchart is not service UDP123 proof; no reboot/network transition tested.'
}catch{$status.error=$_.Exception.Message;$status.error_id=$_.FullyQualifiedErrorId;$status.error_location=$_.ScriptStackTrace;Write-Host ('DIAGNOSTIC_ERROR='+$status.error);Write-Host ('DIAGNOSTIC_LOCATION='+$status.error_location)}
finally{Save 'status.json' $status;Pack-Parity}
Write-Host ("EXECUTION_STATUS="+$status.execution_status)
Write-Host ("BEFORE_CLASS="+$status.before_class)
Write-Host ("AFTER_CLASS="+$status.after_class)
Write-Host 'ACCEPTANCE_STATUS=NOT_EVALUATED; NO_AUTOMATIC_RETRY'
if($status.execution_status -eq 'INCOMPLETE'){throw 'DIAGNOSTIC_INCOMPLETE_REVIEW_EVIDENCE'}
