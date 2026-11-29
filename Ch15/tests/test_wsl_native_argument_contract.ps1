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
