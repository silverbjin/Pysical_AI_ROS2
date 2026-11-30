# G09 RQA Cycle 47 — Windows QPC/precise UTC and fixed read-only Guest clock anchors

## 판정
RQA_NATIVE_CLOCK_CAPTURE_BOUNDARY_PASS. Windows actual precise UTC/QPC and hosted Linux actual clock-anchor sample PASS. Short native evidence is not 600s valid qualification. No real WSL RPC/clock accuracy conclusion, no owner acceptance, no main merge.

## 변경
- remote_qa_windows_capture.py uses QueryPerformanceCounter-backed perf_counter_ns and Windows GetSystemTimePreciseAsFileTime; bounded owned non-daemon 50ms sampling thread, exclusive files, flush/fsync, monotonic ordering, bracket/gap counts, explicit guard and stop. Capture begins before five before RPC anchors and finishes after five after anchors; RTT ≤500ms required for selected anchors. All receipts bind request and exact guest boot instance.
- fixed_anchor uses normalized drive-local WSL path, exact target distro/root/isolated Python path and fixed pin/manifest/rid only. remote_qa_clock_anchor.py samples the unchanged pinned clock_diag.py (SHA256 c6ee266b655763f20a39fce748df75ab2433d0668e7ddd281ea524164a74fc89) and verifies boot instance around the sample. Protected manifest includes both files.
- Sample duration and anchor elapsed lower bound must each be ≥600s, zero sampling gaps/wide brackets for coverage candidate. This is only a capture receipt; full independent rate/step/guard/timex analyzer remains mandatory. Failure does not produce completion marker. Actual full 620s/real WSL cross-layer capture NOT_RUN.
- Tests native actual Windows short 24 samples with precise UTC vs time.time_ns sanity, Linux actual realtime/raw/boottime, fixed argv/receipt checks, guard loss stops thread; guest RPC uses fixture in Windows test.

## 증거
- capture 86d242e5aa2e5d61a932de9b3e716db437df74b3, shared WSL path db1e835dc14ea0e16cabeca9605b4cfdd1749488, anchor 629b4eeb0af44e87dc3896542c9705722b7cd9b7, manifest 59576739a62b01dda2bef140fe2973cd1cac79aa, fixed transport a2ca76715ca3493da049e2819d9b4eb1e661be76, tests 909672d94ab7eb7264d79a6adb42da249622922e.
- 기능 PIN a00af9cd0b98ef2678cafd686b4b71ecd90cb947. Runner46333693199 Ubuntu job141569061156 PASS (4/4), Windows job141569060867 PASS (3/3 + Linux-only skip).
- RQA_ACTUAL_WINDOWS_PRECISE_CLOCK_PASS samples=24 short_not_qualified=true owner=false; RQA_ACTUAL_LINUX_CLOCK_ANCHOR_PASS actual_clocks=true read_only=true owner=false.
- Artifact15338563464 Windows host-profile only 1306 bytes API sha256:bba5befdf20156f0816b2bc340bd89df16582096d8a87b88b1fea2e40a9083f6; raw ZIP independent hash unverified. Cycle46 Installer46333254643 both PASS; Cycle47 Installer46333693189 follow-up.
- Next Cycle48 fixed idle collector with old pinned guard/timex + protected normal user directory, host capture and raw evidence transfer; exact-ID Docker concurrent collection and independent recovery still required. No actual QG07~10, F06/F01, lab or owner acceptance. 
