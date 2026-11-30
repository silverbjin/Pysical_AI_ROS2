# G09 — 사용자 PC 감독형 Windows 시간 정상화 실행기 (2026-11-30)

## 승인 및 실제 현재 상태
사용자가 Windows/WSL2 시간 계통 복구, 필요한 NTP 변경 및 복원을 명시 승인. Owner PC experiment 계약 65985df44f61719cfd75d36dbac812becbde255b, ledger 93b72ee7a6082ee8fc90eb63f843c658d77718d5. SentinelX online, WSL all stopped (Ubuntu-24.04, Ubuntu-22.04, docker-desktop), W32Time status LI3/stratum0/RefID0/Local CMOS Clock. Config query previously 0x80070005; current allowlist read-only and script_run disabled. No remote privilege expansion, no clock/Guest/service mutation yet. Existing 0x8 candidate previously HOLD because service Stopped, not failed actual adaptive poll. Do not repeat Cloudflare peer experiment or blind resync.

## 최소 변경
New -OwnerRecoveryApproved mode in existing clock_diag_windows_recovery.ps1. Fresh exact service/peer/config, typed triggers and scheduled task backup and management preflight. Original peer expected time.windows.com,0x9 or 0x8; external refs reachable (two hosts, each >=4/5), disagreement <=200ms, max abs <=30s pre-mutation; existing final median<=100ms/max<=200ms unchanged. Start only if Stopped (one attempt, reject concurrent start ownership); normal current sync/refs skip peer change. If unsynced/offset bad and original 0x9, change flag to 0x8 keeping hostname, type, startup, trigger, tasks, and all unrelated static registry values; max one resync, require fresh last-successful-sync and QPC age reset and two post-reference windows. Narrow runtime registry fields validated/normalized, not written. On failure restore exact owned peer and original service state if owned PID and static state match; unknown config/identity -> manual review, never overwrite. No UTC rewind. Unexpected termination/power loss cannot guarantee automatic rollback; local supervised execution only. No Windows reboot, no WSL shutdown, no Guest changes at this stage. Separate WSL full candidate/restore after actual Windows evidence.

## RED/GREEN
Initial 0abfa17ca1dddf88f24fda790ff3a50c4a004337 and PR trigger 15919d2a45ee2a2fb74c64e2d4b4cbc40de8c8d7: Runner46344467015 RED parser due JS replacement string end-anchor injecting suffix; restored literal regex and one entrypoint. Run46344636380 RED Windows PowerShell 5.1 JSON array materialization in new Owner-Registry (ORIGINAL_REGISTRY_UNSUPPORTED); fixed conversion/array materialization, no acceptance relaxation. Final functional PIN 0d5ce85688f68746bc466124b760b66a8d55f51c, source raw bytes60607, Git blob9761b197b0466051ffc3c97cc4231f65834c29bb, SHA256 a64c829326e3b492bd83b53401a5fc0463b5f9b4ac80f7134613fb8f2d6d649a independently recomputed from exact GitHub base64 source and both CI shell Raw/Git object match. Runner46344781208 job141604441235 SUCCESS; Windows PowerShell5.1.26100.33822/pwsh7.6.10 both OWNER_RECOVERY_LIFECYCLE_QA_PASS 11 fixture transactions per shell (22 total), actual archive hashes and member verification, previous full regressions retained. Native Windows registry/service reads and disposable SCM fixture from existing tests; new actual W32Time mutation not done in hosted CI. Book46344781231 SUCCESS. Draft PR210 clock->mission opened only for review and CI, unmerged. No new Remote QA platform features.

## 승인된 실제 로컬 실행 (관리자 PowerShell)
All robot missions stopped; close WSL workloads, save unrelated work. No second approval required. Use immutable raw file, compare independent SHA before execution. Set OutputRoot to existing SentinelX allowed workspace for private evidence readback; never public raw upload. No execution policy change. On HOLD/INCOMPLETE do not retry. User actual result is pending because SentinelX does not have elevated mutation rights.

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $pin = '0d5ce85688f68746bc466124b760b66a8d55f51c'
    $sha = 'a64c829326e3b492bd83b53401a5fc0463b5f9b4ac80f7134613fb8f2d6d649a'
    $src = Join-Path $env:TEMP ("ch15-owner-clock-"+$pin+".ps1")
    Invoke-WebRequest -UseBasicParsing -Uri "https://raw.githubusercontent.com/silverbjin/Pysical_AI_ROS2/$pin/Ch15/scripts/clock_diag_windows_recovery.ps1" -OutFile $src
    if ((Get-FileHash -LiteralPath $src -Algorithm SHA256).Hash.ToLowerInvariant() -cne $sha) { throw 'SOURCE_SHA256_MISMATCH' }
    $out = Join-Path $env:LOCALAPPDATA 'SentinelX\workspace\ch15-owner-clock-recovery'
    & $src -OwnerRecoveryApproved -SourcePin $pin -SourceSha256 $sha -OutputRoot $out
}
```

Next: inspect exact ZIP and sidecar privately, independently validate every member, native sync and fresh status, external offset, restore if failed. Windows success is candidate only. Then actual WSL2 targeted supervised experiment using existing pinned collector/restore and full 620s each, QG07~10, F06/F01 and final owner acceptance. QG07 BLOCKED/QG08 NOT_RUN/QG10 HOLD; F06 FAIL/F01 NOT_RUN; main HOLD. No user PC mutation in this turn.
