param([string]$RunnerPath,[string]$OutputRoot)
$ErrorActionPreference='Stop'
$qaRoot=$OutputRoot
. $RunnerPath -LibraryOnly
$script:root=$qaRoot
New-Item -ItemType Directory -Force -Path $script:root|Out-Null
# Real native process reads its original Win32 command line, not just decoded argv.
# Simulates the observed WSL option boundary; NOT the WSL implementation.
$probe=Join-Path $script:root 'raw_probe.py'
@'
import ctypes,json,sys
ctypes.windll.kernel32.GetCommandLineW.restype=ctypes.c_wchar_p
raw=ctypes.windll.kernel32.GetCommandLineW()
print(json.dumps({"raw":raw,"args":sys.argv[1:]}),flush=True)
if '"-d"' in raw:
    print('/bin/bash: line 1: -d: command not found',file=sys.stderr)
    sys.exit(127)
'@ | Set-Content -LiteralPath $probe -Encoding ASCII
$python=(Get-Command python.exe -ErrorAction Stop).Source
$arguments=@('-d','Ubuntu-24.04','--exec','wslpath','-a','-u','C:\QA space\Korean\script.py')
$r=Invoke-Bounded $python (@($probe)+$arguments) 15 'owner-argv-regression'
$obj=$r.stdout|ConvertFrom-Json
if(($obj.args -join '|') -cne ($arguments -join '|')){throw 'ARGV_ROUNDTRIP_FAIL'}
if($r.exit -ne 0){throw "OWNER_WSL_OPTION_BOUNDARY_REGRESSION exit=$($r.exit) stderr=$($r.stderr)"}
if($obj.raw -match '"(?:-d|--exec|-a|-u)"'){throw 'WSL_OPTION_QUOTED'}
Write-Host 'OWNER_WSL_OPTION_BOUNDARY_PASS'

# Real raw and decoded argv for all WSL operation shapes; no WSL mutation.
$unicode=[string][char]0xd55c+[string][char]0xae00
$cases=@(
    ,@('--distribution','Ubuntu-24.04','--exec','wslpath','-a','-u',('C:\QA space\'+$unicode+'\script.py'))
    ,@('--distribution','Ubuntu-24.04','--user','root','--exec','python3','/mnt/c/QA space/guest.py','prepare','/mnt/c/QA space/out')
    ,@('--terminate','Ubuntu-24.04')
    ,@('--distribution','Ubuntu-24.04','--exec','python3','/mnt/c/QA space/verify.py','/mnt/c/QA space/','')
    ,@('--distribution','Ubuntu-24.04','--exec','wslpath','-a','-u','C:\QA space\')
)
$i=0
foreach($argv in $cases){
    $r=Invoke-Bounded $python (@($probe)+$argv) 15 ('argv-'+$i)
    $obj=$r.stdout|ConvertFrom-Json
    if($r.exit -ne 0 -or ($obj.args|ConvertTo-Json -Compress) -cne ($argv|ConvertTo-Json -Compress) -or $obj.raw -match '"(?:--distribution|--user|--exec|--terminate|-a|-u)"'){throw "RAW_ARGV_CASE_FAIL $i"}
    Write-Host "RAW_ARGV_CASE_PASS=$i";$i++
}
foreach($bad in @('bad"quote',('bad'+[char]0),('bad'+[char]10))){
    if($bad.Length -lt 4 -or $bad -notmatch '["\x00-\x1f]'){throw 'BAD_FIXTURE_CONSTRUCTION'}
    $denied=$false
    try{[void](Join-NativeArguments @($bad))}catch{if($_.Exception.Message -match 'UNSUPPORTED_NATIVE_ARGUMENT'){$denied=$true}else{throw}}
    if(-not $denied){throw 'BAD_ARG_ACCEPTED'}
}
$denied=$false
try{[void](Invoke-Wsl @('--terminate','OtherDistro') 2 'forbidden-target')}catch{if($_.Exception.Message -match 'WSL_TARGET_MISMATCH'){$denied=$true}else{throw}}
if(-not $denied){throw 'WRONG_DISTRO_ACCEPTED'}
# Native WSL CLI read-only witness, if installed. A hosted server with no
# registered Ubuntu-24.04 must never install or start another distro.
$wsl=Join-Path $env:SystemRoot 'System32\wsl.exe'
if(Test-Path -LiteralPath $wsl){
    $native=Invoke-Wsl @('--list','--quiet') 30 'native-wsl-list'
    $b=[Convert]::FromBase64String($native.stdout_base64)
    $listing=if($b -contains 0){[Text.Encoding]::Unicode.GetString($b)}else{[Text.Encoding]::UTF8.GetString($b)}
    $names=@($listing -split '\r?\n'|ForEach-Object{$_.Trim([char]0xfeff).Trim()})
    if($native.exit -eq 0 -and $names -ccontains $Distro){
        $script:src=Join-Path $script:root 'bundle'
        [void](Expand-VerifiedBundle $script:src)
        $dir=Join-Path $script:root 'guest output';New-Item -ItemType Directory -Path $dir|Out-Null
        $script:guestPath=WslPath (Join-Path $script:src 'scripts/guest_timesyncd_transaction.py')
        $script:guestOut=WslPath $dir
        Wsl-TransportProbe
        Write-Host 'ACTUAL_WSL_TRANSPORT=PASS'
    }else{Write-Host 'ACTUAL_WSL_TRANSPORT=NOT_RUN_NO_TARGET_DISTRO'}
}else{Write-Host 'ACTUAL_WSL_TRANSPORT=NOT_RUN_NO_WSL_EXE'}
Write-Host 'WSL_ARGUMENT_CONTRACT_PASS'
