[CmdletBinding()]
param([switch]$LibraryOnly,[switch]$PeerExperimentApproved,[string]$SourcePin,[string]$SourceSha256,
[string]$OutputRoot=(Join-Path $HOME 'ch15-windows-peer-experiment-evidence'))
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

# Decode the byte stream, never the caller's console-decoded StreamReader.
function Decode-NativeBytes([byte[]]$Bytes,[int[]]$FallbackPages=@()){
    if($Bytes.Length -eq 0){return @{text='';encoding='EMPTY';valid=$true}}
    $candidates=@()
    if($Bytes.Length -ge 2 -and $Bytes[0] -eq 255 -and $Bytes[1] -eq 254){
        try{$t=(New-Object Text.UnicodeEncoding($false,$true,$true)).GetString($Bytes,2,$Bytes.Length-2);return @{text=$t;encoding='UTF16LE_BOM';valid=$true}}catch{return @{text='';encoding='INVALID_UTF16';valid=$false}}
    }
    if($Bytes.Length -ge 2 -and $Bytes[0] -eq 254 -and $Bytes[1] -eq 255){
        try{$t=(New-Object Text.UnicodeEncoding($true,$true,$true)).GetString($Bytes,2,$Bytes.Length-2);return @{text=$t;encoding='UTF16BE_BOM';valid=$true}}catch{return @{text='';encoding='INVALID_UTF16';valid=$false}}
    }
    try{
        $t=(New-Object Text.UTF8Encoding($false,$true)).GetString($Bytes).TrimStart([char]0xfeff)
        if($t.IndexOf([char]0) -lt 0){return @{text=$t;encoding='UTF8_STRICT';valid=$true}}
    }catch{}
    foreach($cp in @($FallbackPages|Select-Object -Unique)){
        if($cp -le 0 -or $cp -in @(65001,1200,1201)){continue}
        try{
            $enc=[Text.Encoding]::GetEncoding($cp,[Text.EncoderFallback]::ExceptionFallback,[Text.DecoderFallback]::ExceptionFallback)
            $t=$enc.GetString($Bytes)
            if($t.IndexOf([char]0) -lt 0 -and $t.IndexOf([char]0xfffd) -lt 0 -and [Convert]::ToBase64String($enc.GetBytes($t)) -ceq [Convert]::ToBase64String($Bytes)){$candidates+=@{text=$t;encoding="CP$cp"}}
        }catch{}
    }
    if($candidates.Count -gt 0){
        $same=$true;foreach($x in $candidates){if($x.text -cne $candidates[0].text){$same=$false}}
        if($same){return @{text=$candidates[0].text;encoding=$candidates[0].encoding;valid=$true}}
    }
    return @{text='';encoding='UNKNOWN_OR_AMBIGUOUS';valid=$false}
}
function Raw-Native([string]$Exe,[string[]]$ArgList,[int]$Seconds,[string]$Name,[int[]]$FallbackPages=@()){
    $psi=New-Object Diagnostics.ProcessStartInfo
    $psi.FileName=Join-Path $env:SystemRoot ('System32\'+$Exe)
    $psi.Arguments=$ArgList -join ' '
    $psi.UseShellExecute=$false;$psi.RedirectStandardOutput=$true;$psi.RedirectStandardError=$true;$psi.CreateNoWindow=$true
    $p=New-Object Diagnostics.Process;$p.StartInfo=$psi
    $om=New-Object IO.MemoryStream;$em=New-Object IO.MemoryStream
    try{
        if(-not $p.Start()){throw 'NATIVE_START_FAILED'}
        $ot=$p.StandardOutput.BaseStream.CopyToAsync($om);$et=$p.StandardError.BaseStream.CopyToAsync($em)
        $timedOut=-not $p.WaitForExit($Seconds*1000)
        if($timedOut){$p.Kill();[void]$p.WaitForExit(5000)}
        if(-not [Threading.Tasks.Task]::WaitAll([Threading.Tasks.Task[]]@($ot,$et),5000)){throw 'NATIVE_RAW_PIPE_TIMEOUT'}
        [byte[]]$ob=$om.ToArray();[byte[]]$eb=$em.ToArray()
        $o=Decode-NativeBytes $ob $FallbackPages;$e=Decode-NativeBytes $eb $FallbackPages
        $r=@{exit=$(if($timedOut){-1}else{$p.ExitCode});stdout=$o.text;stderr=$e.text;stdout_encoding=$o.encoding;stderr_encoding=$e.encoding;stdout_valid=$o.valid;stderr_valid=$e.valid;stdout_base64=[Convert]::ToBase64String($ob);stderr_base64=[Convert]::ToBase64String($eb);timed_out=$timedOut}
        Save-Json ($Name+'.json') $r
        return $r
    }finally{$p.Dispose();$om.Dispose();$em.Dispose()}
}

function Native([string]$Exe,[string[]]$ArgList,[int]$Seconds,[string]$Name) {
    if($Exe -eq 'pktmon.exe'){
        $ui=(Get-UICulture).TextInfo
        $pages=@($ui.ANSICodePage,$ui.OEMCodePage,[Console]::OutputEncoding.CodePage)
        return (Raw-Native $Exe $ArgList $Seconds $Name $pages)
    }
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
        $rows+=@{host=$server;count=$v.Count;values_s=$v;median_s=$med;max_abs_s=$max;exit=$r.exit;reachable=($r.exit -eq 0 -and $v.Count -ge 4)}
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
function Compare-RegistryState([string]$Before,[string]$After,[string]$Peer){
    # Only these exact existing key/name/kind pairs may change, with validated value shape.
    # Preserve key presence, type and all other values; unknown changes fail closed.
    $root='HKEY_LOCAL_MACHINE\SYSTEM\CurrentControlSet\Services\W32Time'
    $qkey=$root+'\Config|LastKnownGoodTime'
    $skey=$root+'\Config\Status|LastGoodSampleInfo'
    $result=@{static_equal=$false;runtime_changes=@();static_changes=@();valid=$false}
    try{
        $aa=ConvertFrom-Json -InputObject $Before -ErrorAction Stop
        $bb=ConvertFrom-Json -InputObject $After -ErrorAction Stop
        $aa=@($aa);$bb=@($bb)
        $result.before_count=$aa.Count;$result.after_count=$bb.Count
        if(-not $aa.Count -or -not $bb.Count){throw 'REGISTRY_SNAPSHOT_EMPTY'}
        $am=@{};$bm=@{}
        foreach($r in $aa){
            if($r.key -isnot [string] -or $r.kind -isnot [string] -or $r.name -isnot [string] -or $r.value_json -isnot [string] -or -not $r.key -or -not $r.kind){throw 'REGISTRY_ROW_INVALID'}
            $k=$r.key+'|'+$r.name
            if($am.ContainsKey($k)){throw 'REGISTRY_DUPLICATE_KEY'}
            $am[$k]=$r
        }
        foreach($r in $bb){
            if($r.key -isnot [string] -or $r.kind -isnot [string] -or $r.name -isnot [string] -or $r.value_json -isnot [string] -or -not $r.key -or -not $r.kind){throw 'REGISTRY_ROW_INVALID'}
            $k=$r.key+'|'+$r.name
            if($bm.ContainsKey($k)){throw 'REGISTRY_DUPLICATE_KEY'}
            $bm[$k]=$r
        }
        foreach($k in @(@($am.Keys)+@($bm.Keys)|Sort-Object -Unique)){
            $x=$am[$k];$y=$bm[$k]
            if($null -eq $x -or $null -eq $y -or $x.kind -cne $y.kind -or $x.key -cne $y.key -or $x.name -cne $y.name){
                $result.static_changes+=@{id=$k;reason='KEY_OR_KIND_CHANGE'};continue
            }
            if($x.value_json -ceq $y.value_json){continue}
            $allowed=$false
            if($k -ceq $qkey -and $x.kind -ceq 'QWord'){
                $v1=0L;$v2=0L
                $allowed=([long]::TryParse([string]$x.value_json,[ref]$v1) -and [long]::TryParse([string]$y.value_json,[ref]$v2) -and $v1 -gt 0 -and $v2 -gt 0)
            }elseif($k -ceq $skey -and $x.kind -ceq 'String'){
                $v1=ConvertFrom-Json -InputObject $x.value_json -ErrorAction Stop
                $v2=ConvertFrom-Json -InputObject $y.value_json -ErrorAction Stop
                $rx='^[0-9]{1,19};'+[regex]::Escape($Peer)+'$'
                $allowed=($v1 -is [string] -and $v2 -is [string] -and $v1 -cmatch $rx -and $v2 -cmatch $rx)
            }
            if($allowed){$result.runtime_changes+=@{id=$k;kind=$x.kind;before=$x.value_json;after=$y.value_json}}
            else{$result.static_changes+=@{id=$k;reason='VALUE_CHANGE_NOT_ALLOWLISTED'}}
        }
        $result.valid=$true;$result.static_equal=($result.static_changes.Count -eq 0)
    }catch{$result.error=$_.Exception.Message}
    return $result
}
function Same-Static($A,$B){
    $r=Compare-RegistryState $A.registry_json $B.registry_json $A.state.peers
    return ($r.valid -and $r.static_equal -and (Same-Config $A.state $B.state) -and (@($A.triggers) -join '|') -ceq (@($B.triggers) -join '|') -and $A.qc -ceq $B.qc -and $A.tasks_json -ceq $B.tasks_json)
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
            Save-Json 'restore-registry-diff.json' (Compare-RegistryState $Original.registry_json $pre.registry_json $Original.state.peers)
            if(-not (Same-Static $Original $pre)){throw 'EXTERNAL_CONFIG_CHANGE_NO_AUTOMATIC_STOP'}
            Check-Preflight $pre.state (Get-Management)
            if($script:status.start_exit -ne 0 -or $script:status.pre_restore_start_events -ne 1 -or $script:status.pre_restore_stop_events -ne 0 -or $script:status.pre_restore_events_error -or -not $script:status.owned_service_pid){throw 'SERVICE_OWNERSHIP_UNCONFIRMED_NO_STOP'}
            $owner=Observe-Service
            if($owner.state -ne 'Running' -or $owner.pid -ne $script:status.owned_service_pid){throw 'SERVICE_PID_CHANGED_NO_STOP'}
            if($pre.state.state -ne 'Stopped'){
                Require-Ok (Invoke-OneStop) 'RESTORE_STOP_FAILED'
                $deadline=(Now-Qpc)+20
                while((Get-State).state -ne 'Stopped' -and (Now-Qpc) -lt $deadline){Wait-Qpc 1}
            }
        }
        $after=Read-Snapshot 'restore-after'
        Save-Json 'restored-registry-diff.json' (Compare-RegistryState $Original.registry_json $after.registry_json $Original.state.peers)
        if($after.state.state -ne 'Stopped' -or -not (Same-Static $Original $after)){throw 'RESTORE_STATE_OR_CONFIG_MISMATCH'}
        $script:status.rollback='VERIFIED';Note 'ORIGINAL_STOPPED_STATE_RESTORED'
    }catch{$script:status.rollback_error=$_.Exception.Message;Note ('ROLLBACK_UNVERIFIED '+$_.Exception.Message)}
}
function Set-Hold([string]$Reason){$script:status.reason=$Reason;$script:status.result='NTP_TRACE_PREFLIGHT_HOLD';Note ('PREFLIGHT_HOLD='+$Reason)}
function Safe-Refs($Rows){return ((Check-Offsets $Rows -ReachableOnly) -and [Math]::Abs($Rows[0].median_s-$Rows[1].median_s) -le .2 -and $Rows[0].max_abs_s -le 30 -and $Rows[1].max_abs_s -le 30)}

function Pkt([string]$Name,[string[]]$ArgList,[int]$Timeout=20){
    return (Native 'pktmon.exe' $ArgList $Timeout $Name)
}
function Idle-Text([string]$Text) {
    return ($Text.Trim() -match '^(?i:Packet Monitor is not running\.?|Packet monitor is not active\.?|\ud328\ud0b7 \ubaa8\ub2c8\ud130\uac00 \uc2e4\ud589\ud558\uace0 \uc788\uc9c0 \uc54a\uc2b5\ub2c8\ub2e4\.?|\ud328\ud0b7 \ubaa8\ub2c8\ud130\uac00 \uc2e4\ud589\ub418\uace0 \uc788\uc9c0 \uc54a\uc2b5\ub2c8\ub2e4\.?|\ud328\ud0b7 \ubaa8\ub2c8\ud130\uac00 \uc2e4\ud589 \uc911\uc774 \uc544\ub2d9\ub2c8\ub2e4\.?|\ud328\ud0b7 \ubaa8\ub2c8\ud130\uac00 \uc2e4\ud589 \uc911\uc774 \uc544\ub2d9\ub2c8\ub2e4\.?|\ud328\ud0b7 \ubaa8\ub2c8\ud130\ub294 \uc2e4\ud589 \uc911\uc774 \uc544\ub2d9\ub2c8\ub2e4\.?)$')
}
function Empty-FilterText([string]$Text) {
    return ($Text.Trim() -match '^(?i:There are no packet filters\.?|No packet filters\.?|Packet Filters:[ \t]*\r?\n[ \t]*None|\ud328\ud0b7 \ud544\ud130:[ \t]*\r?\n[ \t]*\uc5c6\uc74c|\ud328\ud0b7 \ud544\ud130\uac00 \uc5c6\uc2b5\ub2c8\ub2e4\.?|\ud328\ud0b7 \ud544\ud130\ub294 \uc5c6\uc2b5\ub2c8\ub2e4\.?)$')
}
function Pkt-Idle([string]$Phase) {
    $s=Pkt ($Phase+'-pkt-status') @('status')
    $f=Pkt ($Phase+'-pkt-filters') @('filter','list')
    return ($s.exit -eq 0 -and $f.exit -eq 0 -and (Idle-Text $s.stdout) -and (Empty-FilterText $f.stdout))
}
function Own-Filter([string]$Text,[string]$Name) {
    # Require exact single UDP/123 row and known column layout. Never clear an unknown set.
    $lines=@($Text -split '\r?\n'|ForEach-Object {$_.Trim()}|Where-Object {$_})
    if($lines.Count -ne 4){return $false}
    return ($lines[0] -match '^(?i:Packet Filters|\ud328\ud0b7 \ud544\ud130):$' -and
      $lines[1] -match '^(?i:(?:#|\ubc88\ud638)\s+(Name|\uc774\ub984|\ud544\ud130 \uc774\ub984)\s+(Protocol|\ud504\ub85c\ud1a0\ucf5c)\s+(Port|\ud3ec\ud2b8))$' -and
      $lines[2] -match '^[-\s]+$' -and
      $lines[3] -match ('^1\s+'+[regex]::Escape($Name)+'\s+(?i:UDP)\s+123$'))
}
function Own-Session([string]$Text) {
    # Match a complete path value, not a substring of a different filename.
    $rx='(?im)^[^\r\n:]+:[ \t]*'+[regex]::Escape($script:etl)+'[ \t]*$'
    return (@(($Text -split '\r?\n')|Where-Object {$_ -match $rx}).Count -eq 1)
}
function Confirm-Capture([string]$Phase) {
    $s=Pkt ($Phase+'-active') @('status')
    $f=Pkt ($Phase+'-filters') @('filter','list')
    if($s.exit -ne 0 -or (Idle-Text $s.stdout) -or -not (Own-Session $s.stdout) -or
       $f.exit -ne 0 -or -not (Own-Filter $f.stdout $script:filterName) -or $f.stdout.Trim() -cne $script:filterSnapshot){
        throw 'CAPTURE_OR_FILTER_OWNERSHIP_UNCONFIRMED'
    }
}
function Begin-Capture {
    if(-not (Pkt-Idle 'immediate')){throw 'PKTMON_NOT_PROVABLY_IDLE_EMPTY'}
    $script:filterName='Ch15Ntp'+[Guid]::NewGuid().ToString('N').Substring(0,8)
    $script:etl=Join-Path $script:root 'ntp.etl'
    $script:pcap=Join-Path $script:root 'ntp.pcapng'
    Save-Json 'capture-plan.json' @{filter=$script:filterName;etl=$script:etl;protocol='UDP';port=123;packet_bytes=128;max_mb=64;mode='circular';component='all'}
    $script:filterAttempted=$true
    Require-Ok (Pkt 'filter-add' @('filter','add',$script:filterName,'-t','UDP','-p','123')) 'FILTER_ADD_FAILED'
    $f=Pkt 'filter-added-readback' @('filter','list')
    if($f.exit -ne 0 -or -not (Own-Filter $f.stdout $script:filterName)){throw 'FILTER_READBACK_UNCONFIRMED'}
    $script:filterSnapshot=$f.stdout.Trim()
    $s=Pkt 'pre-capture-status' @('status')
    if($s.exit -ne 0 -or -not (Idle-Text $s.stdout)){throw 'CAPTURE_CONCURRENT_SESSION'}
    $script:captureAttempted=$true
    $r=Pkt 'capture-start' @('start','--capture','--comp','all','--pkt-size','128','--file-name',('"'+$script:etl+'"'),'--file-size','64','--log-mode','circular') 30
    Require-Ok $r 'CAPTURE_START_FAILED'
    $script:captureOwned=$true
    Confirm-Capture 'capture-started'
    $script:status.capture_started=$true
    $script:status.capture_start_qpc_s=Now-Qpc
}
function End-Capture {
    $script:status.capture_cleanup='FAILED_OR_UNVERIFIED'
    try{
        if($script:captureAttempted){
            $s=Pkt 'capture-before-stop' @('status')
            Require-Ok $s 'CAPTURE_STATUS_FAILED'
            if(-not (Idle-Text $s.stdout)){
                if(-not (Own-Session $s.stdout)){throw 'FOREIGN_CAPTURE_NO_STOP'}
                # If our exact session is still active, stop it even after filter drift.
                # Leaving our capture running could collect packets outside the approved scope.
                # Foreign/unknown filter sets remain untouched.
                $script:status.capture_stop_owned_path_verified=$true
                [void](Pkt 'capture-counters' @('counters'))
                $stop=Pkt 'capture-stop' @('stop') 30
                Require-Ok $stop 'CAPTURE_STOP_FAILED'
                $script:status.capture_stopped_by_runner=$true
                $script:status.capture_loss_report=$stop.stdout
                $script:status.capture_no_events_lost_explicit=($stop.stdout -match '(?i)\(No events lost\)|\(\uc190\uc2e4\ub41c \uc774\ubca4\ud2b8 \uc5c6\uc74c\)')
            }
            $s=Pkt 'capture-after-stop' @('status')
            if($s.exit -ne 0 -or -not (Idle-Text $s.stdout)){throw 'CAPTURE_STOP_UNVERIFIED'}
            $script:status.capture_stop_qpc_s=Now-Qpc
        }
        if($script:filterAttempted){
            $idle=Pkt 'filter-cleanup-status' @('status')
            if($idle.exit -ne 0 -or -not (Idle-Text $idle.stdout)){throw 'ACTIVE_SESSION_NO_FILTER_REMOVE'}
            $f=Pkt 'filter-before-remove' @('filter','list')
            Require-Ok $f 'FILTER_LIST_FAILED'
            if(-not (Empty-FilterText $f.stdout)){
                if(-not (Own-Filter $f.stdout $script:filterName) -or ($script:filterSnapshot -and $f.stdout.Trim() -cne $script:filterSnapshot)){throw 'FOREIGN_OR_UNKNOWN_FILTER_NO_REMOVE'}
                # This Windows command removes all filters; only use with exact sole owned filter.
                Require-Ok (Pkt 'filter-remove-owned' @('filter','remove')) 'FILTER_REMOVE_FAILED'
            }
        }
        if(-not (Pkt-Idle 'restored')){throw 'PKTMON_RESTORE_UNVERIFIED'}
        $script:status.capture_cleanup='VERIFIED'
    }catch{$script:status.capture_cleanup_error=$_.Exception.Message;Note ('CAPTURE_CLEANUP_UNVERIFIED '+$_.Exception.Message)}
}
function Read-PcapBlocks([string]$Path){
    $size=(Get-Item -LiteralPath $Path).Length
    if($size -gt 67108864 -or $size -lt 28){throw 'PCAP_SIZE_INVALID'}
    $bytes=[IO.File]::ReadAllBytes($Path)
    $at=0;$sections=0;$interfaces=0;$epb=0;$otherPackets=0;$little=$true
    function U32([int]$p,[bool]$le){
        if($le){return [BitConverter]::ToUInt32($bytes,$p)}
        [byte[]]$v=$bytes[$p..($p+3)];[Array]::Reverse($v);return [BitConverter]::ToUInt32($v,0)
    }
    while($at -lt $bytes.Length){
        if($bytes.Length-$at -lt 12){throw 'PCAP_BLOCK_TRUNCATED'}
        if([BitConverter]::ToUInt32($bytes,$at) -eq 0x0a0d0d0a){
            $bom=[BitConverter]::ToUInt32($bytes,$at+8)
            if($bom -eq 0x1a2b3c4d){$little=$true}elseif($bom -eq 0x4d3c2b1a){$little=$false}else{throw 'PCAP_BOM_INVALID'}
        }elseif(-not $sections){throw 'PCAP_SECTION_MISSING'}
        $t=U32 $at $little;$n=U32 ($at+4) $little
        if($n -lt 12 -or $n%4 -ne 0 -or $n -gt $bytes.Length-$at -or (U32 ($at+$n-4) $little) -ne $n){throw 'PCAP_BLOCK_LENGTH_INVALID'}
        if($t -eq 0x0a0d0d0a){if($n -lt 28){throw 'PCAP_SECTION_INVALID'};$sections++;$interfaces=0}
        elseif($t -eq 1){if($n -lt 20){throw 'PCAP_INTERFACE_INVALID'};$interfaces++}
        elseif($t -eq 6){
            if($n -lt 32){throw 'PCAP_EPB_INVALID'}
            $idx=U32 ($at+8) $little;$cap=U32 ($at+20) $little;$orig=U32 ($at+24) $little
            if($idx -ge $interfaces -or $cap -gt $orig -or [Math]::Ceiling($cap/4.0)*4+32 -gt $n){throw 'PCAP_EPB_INVALID'}
            $epb++
        }elseif($t -in @(2,3)){$otherPackets++}
        $at+=[int]$n
    }
    return @{sections=$sections;epb=$epb;unsupported_packet_blocks=$otherPackets;bytes=$size}
}
function Read-PacketCounters([string]$Text){
    $rx=0L;$tx=0L;$rows=0
    foreach($line in ($Text -split '\r?\n')){
        if($line -match '(?i)\bRx\s+([0-9]+)\s+[0-9]+\s*\|\s*Tx\s+([0-9]+)\s+[0-9]+'){
            $rx += [long]$Matches[1];$tx += [long]$Matches[2];$rows++
        }elseif($line -match '(?i)\bTx\s+([0-9]+)\s+[0-9]+\s*\|\s*Rx\s+([0-9]+)\s+[0-9]+'){
            $tx += [long]$Matches[1];$rx += [long]$Matches[2];$rows++
        }
    }
    return @{rx=$rx;tx=$tx;rows=$rows;known=($rows -gt 0)}
}
function Classify-PacketEvidence($Counts,$Blocks){
    if($Blocks.epb -eq 0){
        if($Counts.known -and ($Counts.rx+$Counts.tx) -gt 0){return 'COUNTERS_NONZERO_PCAP_EMPTY_FAIL'}
        return 'NO_PACKET_EVIDENCE_UNCONFIRMED'
    }
    if($Blocks.unsupported_packet_blocks -gt 0 -or -not $Counts.known){return 'PACKET_COVERAGE_UNCONFIRMED'}
    return 'PACKET_BLOCKS_PRESENT_OFFLINE_REVIEW_REQUIRED'
}
function Convert-Capture {
    if(-not $script:status.capture_started){return}
    if(-not (Test-Path -LiteralPath $script:etl)){throw 'ETL_MISSING'}
    $script:status.etl_bytes=(Get-Item -LiteralPath $script:etl).Length
    Require-Ok (Pkt 'capture-convert' @('etl2pcap',('"'+$script:etl+'"'),'--out',('"'+$script:pcap+'"')) 40) 'PCAP_CONVERT_FAILED'
    if(-not (Test-Path -LiteralPath $script:pcap)){throw 'PCAP_MISSING'}
    $blocks=Read-PcapBlocks $script:pcap
    $script:status.pcap_bytes=$blocks.bytes
    $counts=@{known=$false;rx=0;tx=0;rows=0}
    $f=Join-Path $script:root 'capture-counters.json'
    if(Test-Path -LiteralPath $f){
        $c=Get-Content -Raw -LiteralPath $f|ConvertFrom-Json
        if($c.exit -eq 0){$counts=Read-PacketCounters $c.stdout}
    }
    $decision=Classify-PacketEvidence $counts $blocks
    Save-Json 'packet-evidence.json' @{counters=$counts;blocks=$blocks;decision=$decision}
    $script:status.packet_analysis=$decision
    if($decision -ne 'PACKET_BLOCKS_PRESENT_OFFLINE_REVIEW_REQUIRED' -and $script:status.result -eq 'NTP_TRACE_OBSERVED_REVIEW_REQUIRED'){$script:status.result='NTP_TRACE_OBSERVATION_HOLD'}
}
function System-Head([string]$Phase){
    $log=Get-WinEvent -LogName System -MaxEvents 1 -ErrorAction Stop
    $r=@{record_id=[long]$log.RecordId;qpc_s=(Now-Qpc)}
    Save-Json ($Phase+'-system-head.json') $r
    return $r
}
function System-New([string]$Phase,$Base){
    $end=System-Head $Phase
    if($end.record_id -lt $Base.record_id){throw 'SYSTEM_LOG_RESET'}
    $rows=@()
    $query="*[System[Provider[@Name='Microsoft-Windows-Time-Service'] and EventRecordID > $($Base.record_id) and EventRecordID <= $($end.record_id)]]"
    try{
        $ev=@(Get-WinEvent -LogName System -FilterXPath $query -MaxEvents 501 -ErrorAction Stop | Sort-Object RecordId)
        if($ev.Count -gt 500){throw 'SYSTEM_EVENT_LIMIT'}
        foreach($e in $ev){$rows+=@{record=$e.RecordId;id=$e.Id;xml=$e.ToXml()}}
    }catch{if($_.FullyQualifiedErrorId -notmatch 'NoMatchingEventsFound'){throw}}
    Save-Json ($Phase+'-system-events.json') @{baseline=$Base.record_id;end=$end.record_id;count=$rows.Count;events=$rows}
}
function Get-TraceSample([string]$Phase,$Original){
    $o=Observe-Service
    $r=@{qpc_s=(Now-Qpc);observation=$o}
    if($o.state -eq 'Running'){
        $r.sync=Read-Sync $Phase
        $r.healthy=Check-Sync $r.sync $Original.state
        [void](Native 'w32tm.exe' @('/query','/peers') 5 ($Phase+'-peers'))
    }
    return $r
}
function Run-NtpTrace($Original,$Base,$SysBase) {
    Begin-Capture
    if((Get-State).state -ne 'Stopped'){Set-Hold 'CONCURRENT_SERVICE_START_NO_OWNERSHIP';return}
    $script:status.start_attempts=1;$script:attempted=$true;$script:status.clock_correction_possible=$true
    $script:status.start_qpc_s=Now-Qpc
    $r=Invoke-OneStart;$script:status.start_exit=$r.exit
    if($r.exit -eq 1056){$script:attempted=$false;Set-Hold 'CONCURRENT_START_NO_OWNERSHIP';return}
    Require-Ok $r 'ORDINARY_START_FAILED'
    $deadline=(Now-Qpc)+20
    while((Get-State).state -eq 'StartPending' -and (Now-Qpc) -lt $deadline){Wait-Qpc 1}
    if((Get-State).state -ne 'Running'){Set-Hold 'SERVICE_NOT_RUNNING_NO_RESYNC';return}
    $before=Get-TraceSample 'before-resync' $Original
    if($before.observation.state -eq 'Running' -and $before.observation.pid -gt 0){$script:status.owned_service_pid=$before.observation.pid}
    Save-Json 'before-resync.json' $before
    if($before.observation.state -ne 'Running'){Set-Hold 'SERVICE_STOPPED_NO_RESYNC';return}
    Confirm-Capture 'before-resync'
    if((Get-State).state -ne 'Running'){Set-Hold 'SERVICE_STOPPED_NO_RESYNC';return}
    $script:status.resync_attempts=1
    $script:status.resync_start_qpc_s=Now-Qpc
    Note 'SINGLE_RESYNC_REDISCOVER'
    $res=Native 'w32tm.exe' @('/resync','/rediscover') 45 'resync'
    $script:status.resync_exit=$res.exit
    $script:status.resync_end_qpc_s=Now-Qpc
    $t0=Now-Qpc;$samples=@();$seenStopped=$false;$nextCheck=0
    do{
        $o=Observe-Service
        if($o.state -eq 'Running' -and $o.pid -ne $script:status.owned_service_pid){$script:status.concurrent_restart_detected=$true}
        if($o.state -eq 'Stopped'){$seenStopped=$true}
        elseif($seenStopped -and $o.state -eq 'Running'){$script:status.concurrent_restart_detected=$true}
        $sample=@{qpc_s=(Now-Qpc);elapsed_s=((Now-Qpc)-$t0);observation=$o}
        $samples+=$sample;Save-Json 'timeline.json' $samples
        if($sample.elapsed_s -ge $nextCheck){Confirm-Capture ('observe-'+$samples.Count);$nextCheck=$sample.elapsed_s+15}
        if($sample.elapsed_s -ge 60){break}
        if($samples.Count -ge 40){throw 'OBSERVATION_LIMIT'}
        Wait-Qpc 2
    }while($true)
    $after=Get-TraceSample 'after-resync' $Original
    Save-Json 'after-resync.json' $after
    $script:status.observed_s=$samples[-1].elapsed_s;$script:status.samples=$samples.Count
    $script:status.max_sample_gap_s=0
    for($i=1;$i -lt $samples.Count;$i++){$script:status.max_sample_gap_s=[Math]::Max($script:status.max_sample_gap_s,($samples[$i].qpc_s-$samples[$i-1].qpc_s))}
    $script:status.coverage_complete=($samples[0].elapsed_s -le 12 -and $samples[-1].elapsed_s -ge 60 -and $script:status.max_sample_gap_s -le 12)
    $script:status.internal_sync_healthy=($after.healthy -eq $true)
    $script:status.fresh_sync_candidate=($after.healthy -eq $true -and $null -ne $after.sync.sync.last_sync_text -and $after.sync.sync.last_sync_text -cne $before.sync.sync.last_sync_text -and $null -ne $after.sync.sync.age_s -and $after.sync.sync.age_s -le ((Now-Qpc)-$script:status.resync_start_qpc_s+2))
    $events=Read-NewEvents 'observed' $Base
    $script:status.new_start_events=@($events.events|Where-Object id -eq 257).Count
    if($script:status.new_start_events -gt 1){$script:status.concurrent_restart_detected=$true}
    System-New 'observed' $SysBase
    $final=Read-Snapshot 'observed-final'
    $script:status.config_unchanged=Same-Static $Original $final
    Save-Json 'observed-registry-diff.json' (Compare-RegistryState $Original.registry_json $final.registry_json $Original.state.peers)
    $script:status.result='NTP_TRACE_OBSERVED_REVIEW_REQUIRED'
    if(-not $script:status.config_unchanged -or -not $script:status.coverage_complete){$script:status.result='NTP_TRACE_OBSERVATION_HOLD'}
}
function Run-TraceExperiment {
    $original=$null;$base=$null;$sys=$null
    $script:attempted=$false;$script:filterAttempted=$false;$script:captureAttempted=$false;$script:captureOwned=$false;$script:filterSnapshot=$null
    $script:status=@{schema='ch15.ntp-trace.v1';result='NTP_TRACE_INCOMPLETE';execution_status='INCOMPLETE';acceptance_status='HOLD';rollback='NOT_NEEDED';capture_cleanup='NOT_NEEDED';start_attempts=0;resync_attempts=0;owner_environment_acceptance=$false;source_pin=$SourcePin;source_sha256=$SourceSha256}
    try{
        $s=Get-State;Write-Backup $s
        $original=Read-Snapshot 'original'
        $m=Get-Management;Save-Json 'management.json' $m
        try{Check-Preflight $original.state $m}catch{Set-Hold $_.Exception.Message;return}
        if(-not (Is-Expected $original) -or $s.state -ne 'Stopped' -or -not (Same-Config $s $original.state)){Set-Hold 'EXPECTED_NETWORK_STOPPED_0X9_NOT_PRESENT';return}
        Save-Json 'runtime-fingerprint.json' @{ps_version=$PSVersionTable.PSVersion.ToString();ui_culture=(Get-UICulture).Name;os_build=[Environment]::OSVersion.Version.Build;pktmon_version=(Get-Item (Join-Path $env:SystemRoot (Join-Path 'System32' 'pktmon.exe'))).VersionInfo.FileVersion}
        if(-not (Pkt-Idle 'before')){Set-Hold 'PKTMON_BUSY_OR_UNKNOWN_FORMAT';return}
        $refs=@(Measure-Refs 'before')
        if(-not (Safe-Refs $refs)){Set-Hold 'EXTERNAL_REFERENCE_UNSAFE_OR_UNAVAILABLE';return}
        $dns=@(Resolve-DnsName -Name time.windows.com -ErrorAction Stop|Where-Object IPAddress|Select-Object Name,Type,IPAddress)
        if(-not $dns.Count){Set-Hold 'NTP_DNS_UNAVAILABLE';return}
        Save-Json 'peer-dns.json' $dns
        $local=@(Get-NetIPAddress|Select-Object IPAddress,InterfaceIndex,AddressFamily)
        Save-Json 'local-addresses.json' $local
        $base=Event-Head 'pre-start';$sys=System-Head 'pre-start'
        $pre=Read-Snapshot 'pre-start'
        if(-not (Is-Expected $pre) -or -not (Same-Static $original $pre) -or $original.registry_json -cne $pre.registry_json){Set-Hold 'STATE_OR_CONFIG_CHANGED_NO_START';return}
        try{Check-Preflight $pre.state (Get-Management)}catch{Set-Hold $_.Exception.Message;return}
        [IO.File]::AppendAllText((Join-Path $script:root 'manual-rollback.txt'),([Environment]::NewLine+'# Pktmon: inspect status/filter list and capture-plan.json. Only stop an exact owned ETL session; remove filters ONLY if the sole exact owned filter remains. Never stop/delete another capture.'+[Environment]::NewLine),$script:utf8)
        Run-NtpTrace $original $base $sys
    }catch{$script:status.error=$_.Exception.Message;$script:status.error_location=$_.ScriptStackTrace;Note ('NTP_TRACE_ERROR '+$_.Exception.Message)}
    finally{
        if($script:filterAttempted -or $script:captureAttempted){End-Capture}
        if($script:attempted){
            try{$ev=Read-NewEvents 'before-restore' $base;$script:status.pre_restore_start_events=@($ev.events|Where-Object id -eq 257).Count;$script:status.pre_restore_stop_events=@($ev.events|Where-Object id -eq 258).Count;if($script:status.pre_restore_start_events -gt 1){$script:status.concurrent_restart_detected=$true}}catch{$script:status.pre_restore_events_error=$_.Exception.Message}
            try{Restore-Start $original}catch{$script:status.rollback='FAILED_OR_UNVERIFIED';$script:status.rollback_error=$_.Exception.Message}
            try{[void](Read-NewEvents 'post-restore' $base);System-New 'post-restore' $sys}catch{$script:status.post_restore_events_error=$_.Exception.Message}
        }
        if($script:status.capture_cleanup -eq 'VERIFIED'){
            try{Convert-Capture}catch{$script:status.error=$_.Exception.Message}
        }
        if($script:status.resync_attempts -eq 1 -and $script:status.capture_cleanup -eq 'VERIFIED'){
            try{$refs=@(Measure-Refs 'after');$script:status.external_offsets_pass=Check-Offsets $refs;$script:status.external_reference_coverage=Check-Offsets $refs -ReachableOnly}catch{$script:status.error=$_.Exception.Message}
        }
        if($script:attempted -and $script:status.rollback -eq 'VERIFIED'){
            try{$last=Read-Snapshot 'final-after-reference';if($last.state.state -ne 'Stopped' -or -not (Same-Static $original $last)){$script:status.rollback='FAILED_OR_UNVERIFIED';$script:status.rollback_error='FINAL_STATE_CHANGED_AFTER_RESTORE'}}catch{$script:status.rollback='FAILED_OR_UNVERIFIED';$script:status.rollback_error=$_.Exception.Message}
        }
        $complete=($script:status.result -in @('NTP_TRACE_PREFLIGHT_HOLD','NTP_TRACE_OBSERVED_REVIEW_REQUIRED','NTP_TRACE_OBSERVATION_HOLD') -and -not $script:status.error -and $script:status.capture_cleanup -in @('VERIFIED','NOT_NEEDED') -and $script:status.rollback -in @('VERIFIED','NOT_NEEDED'))
        $script:status.execution_status=if($complete){'COMPLETE'}else{'INCOMPLETE'}
        if(-not $complete){$script:status.result='NTP_TRACE_INCOMPLETE'}
        try{Pack}catch{$script:status.execution_status='INCOMPLETE';$script:status.result='NTP_TRACE_INCOMPLETE';$script:status.archive_error=$_.Exception.Message;try{Save-Json 'status.json' $script:status}catch{};throw 'NTP_TRACE_PACK_FAILED'}
        Write-Host "EXECUTION_STATUS=$($script:status.execution_status)"
        Write-Host 'ACCEPTANCE_STATUS=HOLD'
        Write-Host $script:status.result
        Write-Host "ROLLBACK=$($script:status.rollback)"
        Write-Host "CAPTURE_CLEANUP=$($script:status.capture_cleanup)"
        Write-Host 'NEXT_ACTION=UPLOAD_EVIDENCE_FOR_OFFLINE_ANALYSIS; NO_AUTOMATIC_RETRY'
        if(-not $complete){throw 'NTP_TRACE_EXECUTION_INCOMPLETE'}
    }
}

# Experimental transaction: exactly one peer hostname, always restore; no service start/stop.
$script:oldPeer='time.windows.com,0x9'
$script:newPeer='time.cloudflare.com,0x9'
function Peer-Profile {
    $os=Get-CimInstance Win32_OperatingSystem -OperationTimeoutSec 5
    $version=(Get-Item -LiteralPath (Join-Path $env:SystemRoot 'System32\pktmon.exe')).VersionInfo.FileVersion
    $m=[regex]::Match($version,'^\s*([0-9]+\.[0-9]+\.[0-9]+\.[0-9]+)(?: \(WinBuild\.[0-9]+\.[0-9]+\))?\s*$')
    $fp=@{build=[string]$os.BuildNumber;product_type=[int]$os.ProductType;ps_version=$PSVersionTable.PSVersion.ToString();ui_culture=(Get-UICulture).Name;pktmon_raw=$version;pktmon_normalized=$(if($m.Success){$m.Groups[1].Value}else{$null})}
    Save-Json 'runtime-fingerprint.json' $fp
    return ($fp.build -eq '19045' -and $fp.product_type -eq 1 -and $fp.ps_version -eq '7.7.0' -and $fp.ui_culture -eq 'ko-KR' -and $fp.pktmon_normalized -eq '10.0.19041.4522')
}
function Peer-Expected($S){
    return ($S.state.state -eq 'Running' -and $S.state.start -eq 3 -and $S.state.peers -ceq $script:oldPeer -and $S.state.type -ceq 'NTP' -and $S.state.ntp_enabled -eq 1 -and (Trigger-Class $S.triggers) -eq 'NETWORK_ON_OFF')
}
function Normalize-PeerRegistry([string]$Json,[string]$ExpectedPeer){
    $rows=ConvertFrom-Json -InputObject $Json -ErrorAction Stop
    $rows=@($rows);$peerCount=0;$pollCount=0
    foreach($r in $rows){
        if($r.key -ceq 'HKEY_LOCAL_MACHINE\SYSTEM\CurrentControlSet\Services\W32Time\Parameters' -and $r.name -ceq 'NtpServer'){
            if($r.kind -cne 'String' -or (ConvertFrom-Json -InputObject $r.value_json) -cne $ExpectedPeer){throw 'PEER_REGISTRY_VALUE_OR_KIND_MISMATCH'}
            $r.value_json=ConvertTo-Json -InputObject $script:oldPeer -Compress;$peerCount++
        }
        # Microsoft documents SpecialPollTimeRemaining as W32Time-maintained.
        # Admit only the known MultiString path with bounded old/new-host hex entries.
        if($r.key -ceq 'HKEY_LOCAL_MACHINE\SYSTEM\CurrentControlSet\Services\W32Time\TimeProviders\NtpClient' -and $r.name -ceq 'SpecialPollTimeRemaining'){
            if($r.kind -cne 'MultiString' -or -not $r.value_json.TrimStart().StartsWith('[')){throw 'POLL_RUNTIME_KIND_INVALID'}
            $v=ConvertFrom-Json -InputObject $r.value_json;$v=@($v)
            if($v.Count -lt 1 -or $v.Count -gt 16){throw 'POLL_RUNTIME_COUNT_INVALID'}
            $seen=@{}
            foreach($entry in $v){
                if($entry -isnot [string]){throw 'POLL_RUNTIME_VALUE_INVALID'}
                if($entry -ceq ''){continue}
                if($entry -cnotmatch '^(time\.windows\.com|time\.cloudflare\.com),[0-9a-fA-F]{1,16}$'){throw 'POLL_RUNTIME_VALUE_INVALID'}
                $h=($entry -split ',')[0]
                if($seen.ContainsKey($h)){throw 'POLL_RUNTIME_DUPLICATE_PEER'}
                $seen[$h]=$true
            }
            $r.value_json='["time.windows.com,0"]';$pollCount++
        }
        if($r.key -ceq 'HKEY_LOCAL_MACHINE\SYSTEM\CurrentControlSet\Services\W32Time\Config\Status' -and $r.name -ceq 'LastGoodSampleInfo' -and $r.kind -ceq 'String'){
            $v=ConvertFrom-Json -InputObject $r.value_json
            $rx='^([0-9]{1,19});(?:'+[regex]::Escape($script:oldPeer)+'|'+[regex]::Escape($script:newPeer)+')$'
            if($v -isnot [string] -or $v -cnotmatch $rx){throw 'UNKNOWN_RUNTIME_SAMPLE_FORMAT'}
            $r.value_json=ConvertTo-Json -InputObject ($Matches[1]+';'+$script:oldPeer) -Compress
        }
    }
    if($peerCount -ne 1 -or $pollCount -ne 1){throw 'PEER_OR_POLL_ROW_COUNT_INVALID'}
    return (ConvertTo-Json -InputObject $rows -Compress -Depth 16)
}
function Peer-Compare($Original,$Current,[string]$ExpectedPeer){
    $r=@{equal=$false;expected_peer=$ExpectedPeer}
    try{
        $a=Normalize-PeerRegistry $Original.registry_json $script:oldPeer
        $b=Normalize-PeerRegistry $Current.registry_json $ExpectedPeer
        $r.registry=Compare-RegistryState $a $b $script:oldPeer
        $c=@{};foreach($k in $Current.state.Keys){$c[$k]=$Current.state[$k]}
        $c.peers=$script:oldPeer
        $r.equal=($Current.state.peers -ceq $ExpectedPeer -and $r.registry.valid -and $r.registry.static_equal -and (Same-Config $Original.state $c) -and (@($Original.triggers)-join '|') -ceq (@($Current.triggers)-join '|') -and $Original.qc -ceq $Current.qc -and $Original.tasks_json -ceq $Current.tasks_json)
    }catch{$r.error=$_.Exception.Message}
    return $r
}
function Peer-EffectiveText([string]$Text,[string]$Expected){
    $all=[regex]::Matches($Text,'(?im)^[ \t]*NtpServer[ \t]*:[^\r\n]*')
    if($all.Count -ne 1){return $false}
    $rx='(?i)^[ \t]*NtpServer[ \t]*:[ \t]*'+[regex]::Escape($Expected)+'[ \t]*\((?:Local|\ub85c\uceec)\)[ \t]*$'
    return ($all[0].Value -match $rx)
}
function Peer-Effective([string]$Phase,[string]$Expected){
    $r=Native 'w32tm.exe' @('/query','/configuration') 10 ($Phase+'-effective-config')
    return ($r.exit -eq 0 -and (Peer-EffectiveText $r.stdout $Expected))
}
function Peer-Update([string]$Peer,[string]$Phase){
    if($Peer -cnotin @($script:oldPeer,$script:newPeer)){throw 'UNAPPROVED_PEER'}
    # Type is already NTP. Omit /syncfromflags to avoid modifying another variable.
    return (Native 'w32tm.exe' @('/config',('/manualpeerlist:'+$Peer),'/update') 30 $Phase)
}
function Peer-Guard($Original,$PidExpected,[string]$Expected,[string]$Phase){
    $s=Read-Snapshot $Phase
    Check-Preflight $s.state (Get-Management)
    $d=Peer-Compare $Original $s $Expected
    Save-Json ($Phase+'-diff.json') $d
    $o=Observe-Service
    if(-not $d.equal -or $s.state.state -ne 'Running' -or $o.state -ne 'Running' -or $o.pid -ne $PidExpected -or $o.pid_socket_count -lt 1){throw 'PEER_STATIC_OR_SERVICE_DRIFT'}
    if(-not (Peer-Effective $Phase $Expected)){throw 'EFFECTIVE_PEER_UNCONFIRMED'}
    return $s
}
function Peer-RefBaseline {
    $all=@((Measure-Refs 'baseline-a')+(Measure-Refs 'baseline-b'))
    $rows=@()
    foreach($hostName in @('time.windows.com','time.cloudflare.com')){
        $rr=@($all|Where-Object host -eq $hostName)
        $v=@($rr|ForEach-Object {$_.values_s}|Sort-Object)
        $med=$null;$max=$null
        if($v.Count){$mid=[int][Math]::Floor($v.Count/2);$med=if($v.Count%2){$v[$mid]}else{($v[$mid-1]+$v[$mid])/2};$max=($v|ForEach-Object{[Math]::Abs($_)}|Measure-Object -Maximum).Maximum}
        $rows+=@{host=$hostName;count=$v.Count;median_s=$med;max_abs_s=$max;reachable=($rr.Count -eq 2 -and @($rr|Where-Object {$_.exit -eq 0}).Count -eq 2 -and $v.Count -ge 8 -and $v.Count -le 10)}
    }
    Save-Json 'baseline-combined.json' $rows
    return $rows
}
function Peer-Healthy($Q,$Before,[double]$Elapsed){
    $state=@{peers=$script:newPeer}
    return ((Check-Sync $Q $state) -and $Q.sync.last_sync_text -and $Q.sync.last_sync_text -cne $Before.sync.last_sync_text -and $null -ne $Q.sync.age_s -and $Q.sync.age_s -le ($Elapsed+2))
}
function Restore-Peer($Original,$PidExpected){
    $script:status.rollback='FAILED_OR_UNVERIFIED'
    try{
        $s=Get-State
        Check-Preflight $s (Get-Management)
        if($s.peers -ceq $script:newPeer){
            # Only revert our exact peer. Never overwrite an unrelated third-party peer.
            $script:status.restore_attempts=1
            Require-Ok (Peer-Update $script:oldPeer 'peer-restore') 'PEER_RESTORE_COMMAND_FAILED'
        }elseif($s.peers -cne $script:oldPeer){throw 'FOREIGN_PEER_NO_OVERWRITE'}
        $after=Read-Snapshot 'restored'
        $d=Peer-Compare $Original $after $script:oldPeer
        Save-Json 'restored-diff.json' $d
        $o=Observe-Service
        $script:status.original_peer_persisted=($after.state.peers -ceq $script:oldPeer)
        $script:status.lifecycle_preserved=($after.state.state -eq 'Running' -and $o.state -eq 'Running' -and $o.pid -eq $PidExpected)
        if(-not $d.equal -or -not $script:status.lifecycle_preserved -or -not (Peer-Effective 'restored' $script:oldPeer)){throw 'RESTORED_STATIC_OR_EFFECTIVE_STATE_UNVERIFIED'}
        $script:status.rollback='VERIFIED'
    }catch{$script:status.rollback_error=$_.Exception.Message}
}
function Peer-Hold([string]$Reason){$script:status.result='PEER_PREFLIGHT_HOLD';$script:status.reason=$Reason}
function Run-PeerExperiment {
    $original=$null;$pidExpected=0;$base=$null;$sys=$null;$attempt=$false
    $script:filterAttempted=$false;$script:captureAttempted=$false;$script:captureOwned=$false;$script:filterSnapshot=$null
    $script:status=@{schema='ch15.peer-experiment.v1';source_pin=$SourcePin;source_sha256=$SourceSha256;execution_status='INCOMPLETE';acceptance_status='HOLD';result='PEER_INCOMPLETE';rollback='NOT_NEEDED';capture_cleanup='NOT_NEEDED';peer_update_attempts=0;restore_attempts=0;resync_attempts=0;start_attempts=0;stop_attempts=0;owner_environment_acceptance=$false;permanent_change_authorized=$false}
    try{
        if(-not (Peer-Profile)){Peer-Hold 'CLIENT_PROFILE_MISMATCH';return}
        $s=Get-State;Write-Backup $s
        $original=Read-Snapshot 'original'
        $m=Get-Management;Save-Json 'management.json' $m
        try{Check-Preflight $original.state $m}catch{Peer-Hold $_.Exception.Message;return}
        if(-not (Peer-Expected $original) -or -not (Same-Config $s $original.state)){Peer-Hold 'EXPECTED_RUNNING_NETWORK_0X9_NOT_PRESENT';return}
        $o=Observe-Service
        if($o.state -ne 'Running' -or $o.pid -le 0 -or $o.pid_socket_count -lt 1){Peer-Hold 'RUNNING_SERVICE_OR_SOCKET_UNCONFIRMED';return}
        $pidExpected=$o.pid
        if(-not (Pkt-Idle 'before')){Peer-Hold 'PKTMON_BUSY_OR_UNKNOWN';return}
        if(-not (Peer-Effective 'before' $script:oldPeer)){Peer-Hold 'ORIGINAL_EFFECTIVE_PEER_UNCONFIRMED';return}
        $refs=@(Peer-RefBaseline)
        if(-not (Safe-Refs $refs)){Peer-Hold 'BASELINE_REFERENCE_UNSAFE_OR_INSUFFICIENT';return}
        $dns=@(Resolve-DnsName -Name time.cloudflare.com -ErrorAction Stop|Where-Object IPAddress|Select-Object Name,Type,IPAddress)
        if(-not $dns.Count){Peer-Hold 'CANDIDATE_DNS_UNAVAILABLE';return}
        Save-Json 'peer-dns.json' $dns
        Save-Json 'local-addresses.json' @(Get-NetIPAddress|Select-Object IPAddress,InterfaceIndex,AddressFamily)
        $base=Event-Head 'before';$sys=System-Head 'before'
        $before=Read-Sync 'before'
        [void](Peer-Guard $original $pidExpected $script:oldPeer 'pre-mutation')
        # Replace generic service-start rollback advice with exact peer-only instructions.
        [IO.File]::WriteAllLines((Join-Path $script:root 'manual-rollback.txt'),[string[]]@('# Do not start/stop/restart W32Time or rewind the clock.','# Only if current peer is exactly time.cloudflare.com,0x9 and management/static configuration permits:', 'w32tm /config /manualpeerlist:time.windows.com,0x9 /update','w32tm /query /configuration','Get-Service W32Time','# No additional resync. Review evidence before running manual rollback.'),$script:utf8)
        Begin-Capture
        [void](Peer-Guard $original $pidExpected $script:oldPeer 'immediate-pre-mutation')
        Confirm-Capture 'pre-update'
        $attempt=$true;$script:status.peer_update_attempts=1
        Require-Ok (Peer-Update $script:newPeer 'peer-update') 'PEER_UPDATE_FAILED'
        [void](Peer-Guard $original $pidExpected $script:newPeer 'candidate')
        Confirm-Capture 'pre-resync'
        $script:status.resync_attempts=1;$script:status.resync_start_qpc_s=Now-Qpc
        $res=Native 'w32tm.exe' @('/resync','/rediscover') 45 'resync'
        $script:status.resync_exit=$res.exit
        $t0=Now-Qpc;$samples=@();$last=0;$healthy=$true
        do{
            $elapsed=(Now-Qpc)-$t0;$phase='sample-'+$samples.Count
            Confirm-Capture $phase
            $o=Observe-Service
            if($o.state -ne 'Running' -or $o.pid -ne $pidExpected -or $o.pid_socket_count -lt 1 -or (Get-State).peers -cne $script:newPeer){throw 'SERVICE_OR_PEER_DRIFT_DURING_OBSERVATION'}
            $q=Read-Sync $phase
            $at=Now-Qpc
            $ok=Peer-Healthy $q $before ($at-$script:status.resync_start_qpc_s)
            if(-not $ok){$healthy=$false}
            if($samples.Count -gt 0 -and ($at-$last) -gt 35){$healthy=$false}
            if($samples.Count -eq 0 -and ($at-$t0) -gt 35){$healthy=$false}
            $last=$at
            $samples+=@{qpc_s=$at;utc_ticks=[DateTime]::UtcNow.Ticks;elapsed_s=($at-$t0);observation=$o;sync=$q;healthy_fresh=$ok}
            Save-Json 'timeline.json' $samples
            if(($at-$t0) -ge 180){break}
            if($samples.Count -ge 20){throw 'OBSERVATION_LIMIT'}
            Wait-Qpc 15
        }while($true)
        $script:status.observed_s=$samples[-1].elapsed_s;$script:status.samples=$samples.Count
        $script:status.continuous_internal_candidate=($healthy -and $samples.Count -ge 6 -and $script:status.observed_s -ge 180)
        End-Capture
        if($script:status.capture_cleanup -ne 'VERIFIED'){throw 'CAPTURE_CLEANUP_UNVERIFIED'}
        Convert-Capture
        Require-Ok (Pkt 'etl-text' @('etl2txt',('"'+$script:etl+'"'),'--out',('"'+(Join-Path $script:root 'ntp.txt')+'"')) 40) 'ETL_TEXT_FAILED'
        $script:status.capture_text_saved=Test-Path -LiteralPath (Join-Path $script:root 'ntp.txt')
        $r1=@(Measure-Refs 'candidate-a')
        Wait-Qpc 30
        $r2=@(Measure-Refs 'candidate-b')
        $script:status.external_offsets_pass=((Check-Offsets $r1) -and (Check-Offsets $r2))
        $finalSync=Read-Sync 'candidate-final'
        $script:status.final_internal_candidate=Peer-Healthy $finalSync $before ((Now-Qpc)-$script:status.resync_start_qpc_s)
        [void](Peer-Guard $original $pidExpected $script:newPeer 'candidate-final')
        $ev=Read-NewEvents 'candidate' $base;System-New 'candidate' $sys
        $script:status.lifecycle_events_clear=(@($ev.events|Where-Object id -in @(257,258)).Count -eq 0)
        $script:status.result='PEER_OBSERVATION_HOLD'
        if($script:status.resync_exit -eq 0 -and $script:status.continuous_internal_candidate -and $script:status.final_internal_candidate -and $script:status.external_offsets_pass -and $script:status.lifecycle_events_clear -and $script:status.packet_analysis -eq 'PACKET_BLOCKS_PRESENT_OFFLINE_REVIEW_REQUIRED' -and $script:status.capture_no_events_lost_explicit -and $script:status.capture_text_saved){$script:status.result='PEER_CANDIDATE_OFFLINE_REVIEW_REQUIRED'}
    }catch{$script:status.error=$_.Exception.Message;$script:status.error_location=$_.ScriptStackTrace}
    finally{
        # Restore configuration even when capture or measurement fails; never change service lifecycle.
        if(($script:filterAttempted -or $script:captureAttempted) -and $script:status.capture_cleanup -ne 'VERIFIED'){End-Capture}
        if($attempt){Restore-Peer $original $pidExpected}
        if($attempt -and $base){
            try{
                $post=Read-NewEvents 'post-restore' $base;System-New 'post-restore' $sys
                $script:status.full_lifecycle_events_clear=(@($post.events|Where-Object id -in @(257,258)).Count -eq 0)
                if(-not $script:status.full_lifecycle_events_clear){$script:status.rollback='FAILED_OR_UNVERIFIED';$script:status.rollback_error='SERVICE_LIFECYCLE_CHANGED'}
            }catch{$script:status.post_restore_events_error=$_.Exception.Message;$script:status.rollback='FAILED_OR_UNVERIFIED'}
        }
        if($script:status.capture_cleanup -eq 'VERIFIED' -and $script:status.capture_started -and -not $script:status.packet_analysis){try{Convert-Capture}catch{$script:status.packet_error=$_.Exception.Message}}
        $complete=($script:status.result -in @('PEER_PREFLIGHT_HOLD','PEER_OBSERVATION_HOLD','PEER_CANDIDATE_OFFLINE_REVIEW_REQUIRED') -and -not $script:status.error -and $script:status.rollback -in @('NOT_NEEDED','VERIFIED') -and $script:status.capture_cleanup -in @('NOT_NEEDED','VERIFIED'))
        $script:status.execution_status=if($complete){'COMPLETE'}else{'INCOMPLETE'}
        if(-not $complete){$script:status.result='PEER_INCOMPLETE'}
        try{Pack}catch{
            $script:status.execution_status='INCOMPLETE';$script:status.result='PEER_INCOMPLETE';$script:status.archive_error=$_.Exception.Message
            try{Save-Json 'status.json' $script:status}catch{}
            throw 'PEER_PACK_FAILED'
        }
        Write-Host "EXECUTION_STATUS=$($script:status.execution_status)"
        Write-Host "RESULT=$($script:status.result)"
        Write-Host "ROLLBACK=$($script:status.rollback)"
        Write-Host "CAPTURE_CLEANUP=$($script:status.capture_cleanup)"
        Write-Host 'ACCEPTANCE_STATUS=HOLD; NO_AUTOMATIC_RETRY'
        if(-not $complete){throw 'PEER_EXPERIMENT_INCOMPLETE'}
    }
}
if($LibraryOnly){return}
if(-not $PeerExperimentApproved -or $SourcePin -notmatch '^[0-9a-f]{40}$' -or $SourceSha256 -notmatch '^[0-9a-f]{64}$' -or (Get-FileHash -LiteralPath $PSCommandPath -Algorithm SHA256).Hash.ToLowerInvariant() -ne $SourceSha256){throw 'APPROVAL_OR_SOURCE_HASH_INVALID'}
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
    Save-Json 'source-receipt.json' @{pin=$SourcePin;sha256=$SourceSha256;peer_experiment_approved=$true}
    Run-PeerExperiment
}finally{if($owned){$mutex.ReleaseMutex()};$mutex.Dispose()}
