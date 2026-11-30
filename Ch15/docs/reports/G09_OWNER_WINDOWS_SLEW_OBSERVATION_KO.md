# G09 — 실제 Windows 지속 동기화 재검수 및 점진 보정 관측 개선 (2026-11-30)

## Actual owner result
PIN 760be93692a081efdfb778ca40cc5a604cadd8da, source receipt SHA256 f77c2a238810bde8234d332a337052362bc29271f515acaa730703efec44bf73. Reported ZIP 88510 bytes SHA256 7700eec1fce9c1deb0a8ea25f740c3468cc68d86252d0edf64ed98eddf4f1f3e, 92 manifest members. Private extracted evidence read by SentinelX, four raw stripchart outputs independently parsed, full archive bytes/member hashes not independently verified. Result COMPLETE/HOLD, OWNER_POST_SYNC_GATE_FAILED, rollback VERIFIED, natural_sync NOT_RUN, coverage_rechecks0, start0/resync1 exit0. Original W32Time Running/Manual/NTP time.windows.com,0x9; apply0x8, restore0x9. Independently compared registry rows and static snapshots: apply changes only NtpServer and service-managed LastGoodSampleInfo; restore only LastKnownGoodTime/LastGoodSampleInfo differ from original, exact qc, triggers and task XML. Live basic query LI0/stratum5/source0x9 last success14:16:59 KST after restore; detailed latest error not available by remote policy. No new owner mutation by assistant.

| phase | source | valid | median ms | max ms |
|---|---|---:|---:|---:|
| before | Windows |5/5|139.8526|140.0737|
| before | Cloudflare |5/5|140.7258|141.2528|
| after1 | Windows |3/5|140.2107|140.2390|
| after1 | Cloudflare |5/5|140.9725|141.6174|

Before internal Last Sync Error2, age7392.2423484s, last good12:13:22. After fresh manual sync Last Sync Error0, new last good14:16:41; first final gate at age12.5841464s; phase offset0.1397556s, displayed poll1024s. Both external medians exceed unchanged100ms criterion; Windows also insufficient coverage. Count-only recheck correctly rejected because offset magnitude bad. No second window, no natural observation. Original config MaxAllowedPhaseOffset1s, PhaseCorrectRate1, UpdateInterval360000, MinPollInterval10. Microsoft documented <=MaxAllowedPhaseOffset gradual rate adjustment rather than immediate set (https://learn.microsoft.com/en-us/windows-server/networking/windows-time-service/windows-time-service-tools-and-settings). Thus premature final gate before planned correction settling is plausible and directly addressable; not proof of actual convergence or exclusive root cause. Do not force clock step or modify correction rate. Prior severe Guest step separate. Windows sustained health unqualified.

## Changed implementation / bounded experiment
Preserve existing backup, exact owner/static restoration, no privilege escalation, no Remote QA expansion. New explicit ObserveAdaptivePoll flag requires OwnerRecoveryApproved and allows adaptive peer flag change even when current instantaneous original 0x9 snapshot appears healthy, because repeated 0x9 persistence failure is documented. No NTP hostname change, no registry correction rate change, no additional resync, one manual resync maximum. New predeclared QPC observation minimum1200s, maximum1800s for natural sync (60s polling, not an acceptance threshold for robot); continuously check service identity/health/config. No final offset decision at manual resync+12s. Require a distinct new last-good-sync and age reset during observation, final static snapshot; then two unchanged external acceptance windows, each >=4/5 per host, abs median<=100ms/max<=200ms, fresh natural sync evidence in both, exact static config. Count-only one extra read-only measurement remains bounded; no retry of final offset failure. On failure existing verified restoration or explicit incomplete. If this fails, no identical retry: investigate alternate peer/network or declare Host blocker and revise actual lab strategy with user. This is one targeted corrective experiment, not indefinite polling. Natural sync observation NOT_RUN on actual host in this turn. Existing WSL full release HOLD, F06 FAIL/F01 NOT_RUN/main HOLD.

## CI
RED46359073269 scope baseline included latest evidence report. Scope base advanced to f1bcf54dccff877e96d881654b022c3151312ed4; no relaxation of scope for functional files. GREEN PIN f2aae0eeb4e81cbaa6d9e9c4aef19258c46c100e, raw SHA256 9b03a09dafb8873b1d2ab8802037120de330625d7a2ed3e768c42fec2172f82f both shell raw/Git blob matches. Run46359096450 job141649929341 PASS PS5.1 and pwsh7.6.10; OWNER_PREDECLARED_SLEW_OBSERVATION_QA_PASS fixture=true owner=false. 19 scenarios each (38 total), new adaptive-healthy case and post-stale reject, previous cases retained. Book46359096362 PASS. Draft PR210 unmerged. Current actual release command:
```powershell
& {
  $ErrorActionPreference='Stop'
  $pin='f2aae0eeb4e81cbaa6d9e9c4aef19258c46c100e'
  $sha='9b03a09dafb8873b1d2ab8802037120de330625d7a2ed3e768c42fec2172f82f'
  $src=Join-Path $env:TEMP "ch15-owner-clock-$pin.ps1"
  Invoke-WebRequest -UseBasicParsing -Uri "https://raw.githubusercontent.com/silverbjin/Pysical_AI_ROS2/$pin/Ch15/scripts/clock_diag_windows_recovery.ps1" -OutFile $src
  if((Get-FileHash -LiteralPath $src -Algorithm SHA256).Hash.ToLowerInvariant() -cne $sha){throw 'SOURCE_SHA256_MISMATCH'}
  $out=Join-Path $env:LOCALAPPDATA 'SentinelX\workspace\ch15-owner-clock-recovery'
  & $src -OwnerRecoveryApproved -ObserveAdaptivePoll -SourcePin $pin -SourceSha256 $sha -OutputRoot $out
}
```
Local elevated supervised run required, no concurrent robot workloads/clock commands, no forced termination. No claim that actual Windows/Guest is fixed. Next review raw evidence and decide on one Guest-specific long intervention only if Host gate passes. No hourly automation.
