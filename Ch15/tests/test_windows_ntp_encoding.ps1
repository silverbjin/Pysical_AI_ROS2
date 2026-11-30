param([string]$RunnerPath,[string]$FixtureRoot)
$ErrorActionPreference='Stop'
. $RunnerPath -LibraryOnly -OutputRoot $FixtureRoot
$script:root=$FixtureRoot;New-Item -ItemType Directory -Path $script:root|Out-Null
function From-Esc([string]$s){return [regex]::Unescape($s)}
$idle=From-Esc '\ud328\ud0b7 \ubaa8\ub2c8\ud130\uac00 \uc2e4\ud589\ub418\uace0 \uc788\uc9c0 \uc54a\uc2b5\ub2c8\ub2e4.'
$alt=From-Esc '\ud328\ud0b7 \ubaa8\ub2c8\ud130\uac00 \uc2e4\ud589\ud558\uace0 \uc788\uc9c0 \uc54a\uc2b5\ub2c8\ub2e4.'
$header=From-Esc '\ud328\ud0b7 \ud544\ud130:'
$none=From-Esc '\uc5c6\uc74c'
$broken=From-Esc '?\u2466\uada5 \uf9cf\u2464\ub572?\uaccc? ?\u317d\ubefe?\uc10d\ud02c ?\ub349? ?\ub506\ub4bf?\ub348\ub58e.'

$empty=$header+[Environment]::NewLine+'    '+$none
$u=New-Object Text.UTF8Encoding($false,$true)
$ko=[Text.Encoding]::GetEncoding(949,[Text.EncoderFallback]::ExceptionFallback,[Text.DecoderFallback]::ExceptionFallback)
foreach($text in @($idle,$alt,$empty)){
    foreach($enc in @($u,$ko)){
        $d=Decode-NativeBytes ($enc.GetBytes($text)) @(949)
        if(-not $d.valid -or $d.text -cne $text){throw 'LOSSLESS_DECODE_FAIL'}
        if($text -eq $empty){if(-not (Empty-FilterText $d.text)){throw 'KO_EMPTY_FAIL'}}
        elseif(-not (Idle-Text $d.text)){throw 'KO_IDLE_FAIL'}
    }
}
if(Idle-Text $broken){throw 'MOJIBAKE_ACCEPTED'}
if(Idle-Text ($idle+' extra')){throw 'EXTRA_TEXT_ACCEPTED'}
if(Empty-FilterText ($empty+[Environment]::NewLine+'1 foreign UDP 123')){throw 'EXTRA_FILTER_ACCEPTED'}
$d=Decode-NativeBytes ([byte[]](255,255,255)) @()
if($d.valid){throw 'INVALID_UTF8_BYTES_ACCEPTED'}
$d=Decode-NativeBytes ([byte[]](255,255,255)) @(949)
if((Idle-Text $d.text) -or (Empty-FilterText $d.text)){throw 'NON_STATE_BYTES_ACCEPTED'}
# Exercise actual redirected byte stream with child emitting exact bytes, not text.
foreach($enc in @($u,$ko)){
    $bytes=$enc.GetBytes($idle+[Environment]::NewLine)
    $b64=[Convert]::ToBase64String($bytes)
    $child='$b=[Convert]::FromBase64String('''+$b64+''');$o=[Console]::OpenStandardOutput();$o.Write($b,0,$b.Length);$o.Flush()'
    $arg=[Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($child))
    $r=Raw-Native 'WindowsPowerShell\v1.0\powershell.exe' @('-NoProfile','-NonInteractive','-EncodedCommand',$arg) 15 ('child-'+$enc.CodePage) @(949)
    if($r.exit -ne 0 -or $r.stdout_base64 -cne $b64 -or -not (Idle-Text $r.stdout)){throw 'REAL_RAW_PIPE_FAIL'}
}
$script:etl=Join-Path $script:root 'ntp.etl'
$columns=From-Esc '# \uc774\ub984 \ud504\ub85c\ud1a0\ucf5c \ud3ec\ud2b8'
$filter=@($header,$columns,'- ---- -------- ----','1 Ch15Ntp12345678 UDP 123') -join [Environment]::NewLine
if(-not (Own-Filter $filter 'Ch15Ntp12345678') -or (Own-Filter ($filter+[Environment]::NewLine+'2 foreign UDP 123') 'Ch15Ntp12345678')){throw 'KO_FILTER_OWNERSHIP_FAIL'}
$active=(From-Esc '\ub85c\uadf8 \ud30c\uc77c:')+' '+$script:etl
if(-not (Own-Session $active) -or (Own-Session ($active+'.other'))){throw 'KO_SESSION_OWNERSHIP_FAIL'}
Write-Host 'KO_ENCODING_FIXTURES_PASS'
