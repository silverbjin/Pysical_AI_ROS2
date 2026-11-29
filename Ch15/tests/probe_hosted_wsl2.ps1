param([string]$Out,[switch]$InstallPinnedWsl)
$ErrorActionPreference='Stop'
if($env:RUNNER_ENVIRONMENT -ne 'github-hosted'){throw 'HOSTED_DISPOSABLE_ONLY'}
New-Item -ItemType Directory -Force -Path $Out|Out-Null
$wsl=Join-Path $env:SystemRoot 'System32\wsl.exe'
$name='Ch15-QA-'+[Guid]::NewGuid().ToString('N')
$dir=Join-Path $env:RUNNER_TEMP $name
$tar=Join-Path $env:RUNNER_TEMP ($name+'.tar.gz')
$expected='2a790896740b14d637dbdc583cce1ba081ac53b9e9cdb46dc09a2f73abbd9934'
$msi=Join-Path $env:RUNNER_TEMP ($name+'.msi')
$receipt=@{scope='DISPOSABLE_HOSTED_ONLY';capability='NOT_RUN';image_sha256=$expected;registered=$false;cleanup='NOT_NEEDED';stage='INIT'}
function Invoke-Probe([string]$Label,[string[]]$Args,[int]$Timeout=120){
    $psi=New-Object Diagnostics.ProcessStartInfo
    $psi.FileName=$wsl
    $psi.Arguments=(@($Args|ForEach-Object{if($_ -match '["\r\n]'){throw 'BAD_ARGUMENT'};if($_ -match '\s'){'"'+$_+'"'}else{$_}})-join ' ')
    $psi.UseShellExecute=$false;$psi.RedirectStandardOutput=$true;$psi.RedirectStandardError=$true
    $p=New-Object Diagnostics.Process;$p.StartInfo=$psi
    try{
        [void]$p.Start();$o=$p.StandardOutput.ReadToEndAsync();$e=$p.StandardError.ReadToEndAsync()
        if(-not $p.WaitForExit($Timeout*1000)){try{$p.Kill()}catch{};throw "TIMEOUT $Label"}
        $r=@{exit=$p.ExitCode;stdout=$o.Result;stderr=$e.Result}
        $r|ConvertTo-Json -Depth 8|Set-Content -Encoding utf8 (Join-Path $Out ($Label+'.json'))
        return $r
    }finally{$p.Dispose()}
}
try{
    $receipt.stage='VERSION'
    [void](Invoke-Probe 'version' @('--version') 30)
    $list=Invoke-Probe 'list-before' @('--list','--quiet') 30
    $decoded=$list.stdout.Replace([string][char]0,'').Trim()
    $empty=($list.exit -eq 0 -and -not $decoded) -or ($list.exit -eq -1 -and $decoded -match '^Windows Subsystem for Linux has no installed distributions\.')
    if(-not $empty){throw 'RUNNER_NOT_EMPTY_OR_UNRECOGNIZED_NO_PROVISION'}
    if($InstallPinnedWsl){
        $receipt.stage='HOST_FEATURES'
        $features=@(Get-WindowsOptionalFeature -Online -ErrorAction Stop|Where-Object FeatureName -in @('Microsoft-Windows-Subsystem-Linux','VirtualMachinePlatform','Microsoft-Hyper-V-All')|Select-Object FeatureName,State)
        $features|ConvertTo-Json -Depth 5|Set-Content -Encoding utf8 (Join-Path $Out 'windows-features.json')
        $hostInfo=@{os=(Get-CimInstance Win32_OperatingSystem|Select-Object Caption,BuildNumber);computer=(Get-CimInstance Win32_ComputerSystem|Select-Object HypervisorPresent);cpu=@(Get-CimInstance Win32_Processor|Select-Object VirtualizationFirmwareEnabled,SecondLevelAddressTranslationExtensions);wsl_file=(Get-Item $wsl).VersionInfo.FileVersion}
        $hostInfo|ConvertTo-Json -Depth 6|Set-Content -Encoding utf8 (Join-Path $Out 'host-profile.json')
        $receipt.stage='PINNED_WSL_MSI'
        & curl.exe --fail --location --silent --show-error --max-time 240 --output $msi 'https://github.com/microsoft/WSL/releases/download/3.0.1/wsl.3.0.1.0.x64.msi'
        if($LASTEXITCODE -ne 0){throw 'WSL_MSI_DOWNLOAD_FAIL'}
        $expectedMsi='28b1a0d013640a2ac95898ea705fa186e5b4ff767a1c1b49257161bc106599c6'
        if((Get-FileHash -LiteralPath $msi -Algorithm SHA256).Hash.ToLowerInvariant() -cne $expectedMsi){throw 'WSL_MSI_SHA_MISMATCH'}
        $sig=Get-AuthenticodeSignature -LiteralPath $msi
        $receipt.msi_sha256=$expectedMsi;$receipt.msi_signature=[string]$sig.Status
        if($sig.Status -ne 'Valid' -or $sig.SignerCertificate.Subject -notmatch 'Microsoft Corporation'){throw 'WSL_MSI_SIGNATURE_INVALID'}
        # Disposable GitHub-hosted runner only. No reboot or feature changes.
        $installer=Start-Process -FilePath (Join-Path $env:SystemRoot 'System32\msiexec.exe') -ArgumentList @('/i',('"'+$msi+'"'),'/qn','/norestart','/L*v',('"'+(Join-Path $Out 'msi.log')+'"')) -PassThru
        if(-not $installer.WaitForExit(180000)){try{$installer.Kill()}catch{};throw 'WSL_MSI_TIMEOUT'}
        $receipt.msi_exit=$installer.ExitCode
        if($installer.ExitCode -eq 3010){throw 'WSL_MSI_REBOOT_REQUIRED'}
        if($installer.ExitCode -ne 0){throw 'WSL_MSI_INSTALL_FAILED'}
        $receipt.stage='VERSION_AFTER_MSI'
        $ver=Invoke-Probe 'version-after-msi' @('--version') 30
        if($ver.exit -ne 0 -or $ver.stdout.Replace([string][char]0,'') -notmatch '3\.0\.1\.0'){throw 'PINNED_WSL_VERSION_UNCONFIRMED'}
    }
    $receipt.stage='IMAGE_DOWNLOAD'
    & curl.exe --fail --location --silent --show-error --max-time 240 --output $tar 'https://cloud-images.ubuntu.com/wsl/releases/noble/current/ubuntu-noble-wsl-amd64-24.04lts.rootfs.tar.gz'
    if($LASTEXITCODE -ne 0){throw 'IMAGE_DOWNLOAD_FAIL'}
    if((Get-FileHash -LiteralPath $tar -Algorithm SHA256).Hash.ToLowerInvariant() -cne $expected){throw 'IMAGE_SHA_MISMATCH'}
    $receipt.stage='IMPORT'
    New-Item -ItemType Directory -Path $dir|Out-Null
    $receipt.registered=$true
    $r=Invoke-Probe 'import' @('--import',$name,$dir,$tar,'--version','2') 180
    if($r.exit -ne 0){throw 'WSL_IMPORT_FAILED'}
    $receipt.stage='BOOT'
    $r=Invoke-Probe 'kernel' @('--distribution',$name,'--user','root','--exec','uname','-r') 60
    if($r.exit -ne 0 -or $r.stdout -notmatch 'microsoft-standard-WSL2'){throw 'WSL2_BOOT_UNCONFIRMED'}
    $receipt.capability='ACTUAL_WSL2_BOOT_PASS'
    $receipt.stage='PACKAGE_PROFILE'
    [void](Invoke-Probe 'os-release' @('--distribution',$name,'--user','root','--exec','cat','/etc/os-release') 30)
    [void](Invoke-Probe 'dropin' @('--distribution',$name,'--user','root','--exec','cat','/usr/lib/systemd/system/systemd-timesyncd.service.d/wsl.conf') 30)
    [void](Invoke-Probe 'pid1' @('--distribution',$name,'--user','root','--exec','cat','/proc/1/comm') 30)
    [void](Invoke-Probe 'package' @('--distribution',$name,'--user','root','--exec','dpkg-query','-W','wsl-setup') 30)
}catch{$receipt.error=$_.Exception.Message;if($receipt.capability -eq 'NOT_RUN'){$receipt.capability='BLOCKED'}}
finally{
    if($receipt.registered){
        try{
            $r=Invoke-Probe 'unregister-owned' @('--unregister',$name) 120
            $after=Invoke-Probe 'list-after' @('--list','--quiet') 30
            $decodedAfter=$after.stdout.Replace([string][char]0,'').Trim()
            $emptyAfter=($after.exit -eq 0 -and -not $decodedAfter) -or ($after.exit -eq -1 -and $decodedAfter -match '^Windows Subsystem for Linux has no installed distributions\.')
            $receipt.cleanup=if($emptyAfter){'VERIFIED'}else{'FAILED_OR_UNVERIFIED'}
        }catch{$receipt.cleanup='FAILED_OR_UNVERIFIED';$receipt.cleanup_error=$_.Exception.Message}
    }
    if(Test-Path -LiteralPath $tar){Remove-Item -LiteralPath $tar -Force}
    if(Test-Path -LiteralPath $msi){Remove-Item -LiteralPath $msi -Force}
    $receipt|ConvertTo-Json -Depth 8|Set-Content -Encoding utf8 (Join-Path $Out 'capability.json')
    Write-Host ($receipt|ConvertTo-Json -Compress)
}
if($receipt.capability -ne 'ACTUAL_WSL2_BOOT_PASS' -or $receipt.cleanup -ne 'VERIFIED'){throw 'WSL2_CAPABILITY_GATE_BLOCKED'}
