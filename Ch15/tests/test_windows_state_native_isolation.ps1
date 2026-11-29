param([string]$RunnerPath,[string]$FixturePath,[string]$OutputRoot)
$ErrorActionPreference='Stop'
# Only a uniquely named throwaway SCM service and its HKLM:\SOFTWARE subtree are writable.
$rootPath=$OutputRoot
. $RunnerPath -LibraryOnly -OutputRoot $rootPath
$script:root=$rootPath
New-Item -ItemType Directory -Path $script:root|Out-Null
$script:qaRoot=$script:root
$script:qaName='Ch15StateQa'+[Guid]::NewGuid().ToString('N').Substring(0,12)
$script:qaReg='SOFTWARE\'+$script:qaName
$script:qaFixture=Get-Content -LiteralPath $FixturePath -Raw|ConvertFrom-Json
$script:qaPrefix='HKEY_LOCAL_MACHINE\SYSTEM\CurrentControlSet\Services\W32Time\'
$script:qaCreated=$false;$script:qaKeyCreated=$false
$receipt=@{scope='ISOLATED_REAL_SCM_AND_REGISTRY_WITH_ADAPTERS';actual_w32time_mutation=$false;cleanup='NOT_RUN';runtime_restore='NOT_RUN';external_config_block='NOT_RUN';owner_acceptance=$false}
function TestKey($Logical){
    if(-not $Logical.StartsWith($script:qaPrefix,[StringComparison]::Ordinal)){throw 'UNEXPECTED_LOGICAL_KEY'}
    return $script:qaReg+'\'+$Logical.Substring($script:qaPrefix.Length)
}
function PutFixture {
    foreach($r in $script:qaFixture.before){
        $k=[Microsoft.Win32.Registry]::LocalMachine.CreateSubKey((TestKey $r.key))
        try{
            $v=ConvertFrom-Json -InputObject $r.value_json
            switch($r.kind){
                'DWord' {$v=[int]$v}
                'QWord' {$v=[long]$v}
                'MultiString' {$v=[string[]]@($v)}
                default {$v=[string]$v}
            }
            $k.SetValue($r.name,$v,[Microsoft.Win32.RegistryValueKind]$r.kind)
        }finally{$k.Dispose()}
    }
}
function Get-State {
    $svc=Get-Service -Name $script:qaName -ErrorAction Stop
    $cfg=Get-ItemProperty -LiteralPath ('HKLM:\SYSTEM\CurrentControlSet\Services\'+$script:qaName)
    $p=Get-ItemProperty -LiteralPath ('HKLM:\'+$script:qaReg+'\Parameters')
    $n=Get-ItemProperty -LiteralPath ('HKLM:\'+$script:qaReg+'\TimeProviders\NtpClient')
    return @{state=$svc.Status.ToString();start=[int]$cfg.Start;delayed=$null;peers=[string]$p.NtpServer;type=[string]$p.Type;ntp_enabled=[int]$n.Enabled}
}
function Read-Snapshot($Phase){
    $rows=@()
    $rroot='HKLM:\'+$script:qaReg
    foreach($item in @(Get-ChildItem -LiteralPath $rroot -Recurse | Sort-Object Name)){
        $suffix=$item.Name.Substring(('HKEY_LOCAL_MACHINE\'+$script:qaReg+'\').Length)
        foreach($name in ($item.GetValueNames()|Sort-Object)){
            $rows+=@{key=$script:qaPrefix+$suffix;name=$name;kind=$item.GetValueKind($name).ToString();value_json=(ConvertTo-Json -InputObject ($item.GetValue($name,$null,[Microsoft.Win32.RegistryValueOptions]::DoNotExpandEnvironmentNames)) -Compress -Depth 10)}
        }
    }
    $s=@{state=(Get-State);triggers=@('isolated-fixture');qc='isolated-service';tasks_json='isolated-fixture';registry_json=(ConvertTo-Json -InputObject $rows -Compress -Depth 16)}
    Save-Json ($Phase+'-snapshot.json') $s
    return $s
}
function Get-Management{return @{domain=$false;policy=$false;mdm_policy=$false;mdm_url=$false;enrollment=$false;identity=@{AzureAdJoined='NO';EnterpriseJoined='NO';DomainJoined='NO';WorkplaceJoined='NO'}}}
function Observe-Service{
    $s=Get-CimInstance Win32_Service -Filter ("Name='"+$script:qaName+"'") -OperationTimeoutSec 5
    return @{state=$s.State;pid=$s.ProcessId}
}
function Invoke-OneStop{
    $script:stopCalls++
    return (Native 'sc.exe' @('stop',$script:qaName) 20 'actual-isolated-stop')
}
function Start-Isolated{
    Require-Ok (Native 'sc.exe' @('start',$script:qaName) 20 'actual-isolated-start') 'TEST_SERVICE_START_FAILED'
    (Get-Service -Name $script:qaName).WaitForStatus('Running',[TimeSpan]::FromSeconds(20))
    $o=Observe-Service
    if($o.state -ne 'Running' -or $o.pid -le 0){throw 'TEST_SERVICE_PID_MISSING'}
    # W32Time event and policy evidence are fixture adapters, not real W32Time events.
    $script:status=@{start_exit=0;owned_service_pid=$o.pid;pre_restore_start_events=1;pre_restore_stop_events=0}
}
try{
    if((Get-Service -Name $script:qaName -ErrorAction SilentlyContinue) -or (Test-Path ('HKLM:\'+$script:qaReg))){throw 'TEST_NAME_COLLISION'}
    $script:qaKeyCreated=$true
    PutFixture
    $src=Join-Path $script:qaRoot 'QaService.cs'
    $exe=Join-Path $script:qaRoot 'QaService.exe'
    $cs=@'
using System;
using System.ServiceProcess;
using Microsoft.Win32;
class QaService : ServiceBase {
    readonly string root;
    QaService(string name,string key){ServiceName=name;root=key;CanStop=true;}
    protected override void OnStart(string[] args) {
        using(var k=Registry.LocalMachine.OpenSubKey(root+"\\Config",true)){
            k.SetValue("LastKnownGoodTime",2000000L,RegistryValueKind.QWord);
        }
        using(var k=Registry.LocalMachine.OpenSubKey(root+"\\Config\\Status",true)){
            k.SetValue("LastGoodSampleInfo","2000001;time.windows.com,0x9",RegistryValueKind.String);
        }
    }
    public static void Main(string[] args){ServiceBase.Run(new QaService(args[0],args[1]));}
}
'@
    [IO.File]::WriteAllText($src,$cs,[Text.Encoding]::ASCII)
    $csc=Join-Path $env:SystemRoot 'Microsoft.NET\Framework64\v4.0.30319\csc.exe'
    & $csc /nologo /target:exe /r:System.ServiceProcess.dll ("/out:"+$exe) $src
    if($LASTEXITCODE -ne 0 -or -not (Test-Path $exe)){throw 'TEST_SERVICE_BUILD_FAILED'}
    New-Service -Name $script:qaName -BinaryPathName ('"'+$exe+'" '+$script:qaName+' '+$script:qaReg) -StartupType Manual|Out-Null
    $script:qaCreated=$true
    foreach($case in @('runtime','drift')){
        $script:root=Join-Path $script:qaRoot $case
        New-Item -ItemType Directory -Path $script:root|Out-Null
        PutFixture
        $orig=Read-Snapshot 'original'
        if($orig.state.state -ne 'Stopped'){throw 'TEST_ORIGINAL_STATE'}
        $script:stopCalls=0
        Start-Isolated
        $running=Read-Snapshot 'running'
        $diff=Compare-RegistryState $orig.registry_json $running.registry_json $orig.state.peers
        if($diff.before_count -ne 53 -or $diff.after_count -ne 53 -or -not $diff.static_equal -or $diff.runtime_changes.Count -ne 2){throw 'REAL_REGISTRY_TRANSITION_MISSING'}
        if($case -eq 'drift'){
            Set-ItemProperty -LiteralPath ('HKLM:\'+$script:qaReg+'\Parameters') -Name NtpServer -Value 'time.windows.com,0x8'
        }
        Restore-Start $orig
        Save-Json 'restore-status.json' $script:status
        if($case -eq 'runtime'){
            if($script:status.rollback -ne 'VERIFIED' -or $script:stopCalls -ne 1 -or (Get-State).state -ne 'Stopped'){throw 'REAL_SCM_RESTORE_FAIL'}
            $final=Read-Snapshot 'final'
            $d=Compare-RegistryState $orig.registry_json $final.registry_json $orig.state.peers
            if(-not $d.static_equal -or $d.runtime_changes.Count -ne 2){throw 'REAL_RUNTIME_VALUES_NOT_PRESERVED'}
            $receipt.runtime_restore='PASS'
            Write-Host 'REAL_ISOLATED_SCM_RUNTIME_RESTORE_PASS'
        }else{
            if($script:status.rollback_error -ne 'EXTERNAL_CONFIG_CHANGE_NO_AUTOMATIC_STOP' -or $script:stopCalls -ne 0 -or (Get-State).state -ne 'Running'){throw 'REAL_STATIC_DRIFT_NOT_BLOCKED'}
            $receipt.external_config_block='PASS'
            Write-Host 'REAL_ISOLATED_STATIC_DRIFT_BLOCK_PASS'
        }
    }
}catch{
    $receipt.error=$_.Exception.Message
    $receipt.error_location=$_.ScriptStackTrace
}finally{
    $script:root=$script:qaRoot
    try{
        if($script:qaCreated){
            if((Get-Service $script:qaName).Status -ne 'Stopped'){
                Stop-Service -Name $script:qaName -ErrorAction Stop
                (Get-Service $script:qaName).WaitForStatus('Stopped',[TimeSpan]::FromSeconds(20))
            }
            Require-Ok (Native 'sc.exe' @('delete',$script:qaName) 20 'actual-isolated-delete') 'TEST_SERVICE_DELETE_FAILED'
            $deadline=(Now-Qpc)+20
            while((Get-Service $script:qaName -ErrorAction SilentlyContinue) -and (Now-Qpc) -lt $deadline){Wait-Qpc 1}
            if(Get-Service $script:qaName -ErrorAction SilentlyContinue){throw 'TEST_SERVICE_RESIDUAL'}
        }
        if($script:qaKeyCreated -and (Test-Path ('HKLM:\'+$script:qaReg))){Remove-Item -LiteralPath ('HKLM:\'+$script:qaReg) -Recurse -Force}
        if(Test-Path ('HKLM:\'+$script:qaReg)){throw 'TEST_REGISTRY_RESIDUAL'}
        $receipt.cleanup='VERIFIED'
    }catch{$receipt.cleanup='FAILED_OR_UNVERIFIED';$receipt.cleanup_error=$_.Exception.Message}
    $script:status=$receipt
    Pack
}
if($receipt.runtime_restore -ne 'PASS' -or $receipt.external_config_block -ne 'PASS' -or $receipt.cleanup -ne 'VERIFIED'){throw ('REAL_ISOLATED_QA_FAIL '+($receipt|ConvertTo-Json -Compress))}
Write-Host 'REAL_ISOLATED_QA_PASS'
