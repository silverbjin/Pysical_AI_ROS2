# G09 RQA Cycle 48 — fixed request-owned idle phase sampler

## 판정
RQA_IDLE_SAMPLER_NATIVE_AND_HOSTED_FIXTURE_PASS. Native Linux/Windows fixed argv and actual hosted Linux read-only clock/timex short fixture PASS. Real 620s WSL owner and actual timesyncd guard not exercised. Production host idle dispatch explicitly blocked until cross-layer capture/evidence transfer integration; no merge.

## 구현
- remote_qa_guest_idle.py uses exact legacy clock_diag.py, guest_stability_guard.py and clock_timex_read.c. Protected manifest pins all three raw hashes. Fixed production main accepts only source PIN/manifest/rid; normal user, native WSL storage, exact root-owned source. No Docker or service/clock writes. Main duration 620s; short guard fixture is internal CI only and cannot qualify.
- Dedicated request idle output, compile pinned C read-only modes0 timex, guard starts before host sampler, timex before and after the host window and every 5s, guard remains through terminal. Only owned child handles cleaned, all inherit systemd cgroup. Exclusive outputs, natural exit0, actual host/guard/timex window checks. Partial guard line tolerated only while writer is live; full final evidence required.
- Fixed launcher idle plan uses normal UID/GID setpriv, protected source and 800s bounded stage budget within the existing 3300s collection budget. Docker still blocked. Host run_stage explicitly refuses idle until host capture/export integrated. 
- Actual hosted Linux read-only clock sampler 3s (60 host rows), actual C compile/adjtimex modes0 (>=2), guard is explicitly fixture mode (not actual disabled systemd-timesyncd). Negative guard test blocks host launch and completion. Real owner 600s valid coverage/guard/timex rate not established.

## 증거
- sampler 41fb775dac9192bfecd31375f8d9fbf8e5c9b41e, live guard parse 92bbdc36d274a4c80684b28f1ac2ed8a68b4986f, fixed plan b7019fd528177e65d6ad9527f9340bcf8e946660, host block 66ea316ebbbdeb702489dedadda595e9cdd78569.
- tests d42570065f4bcc83c3bba70b1e2794d49eaec525, f362198d4eeaa1ee711ab8304ce3649093d5983e, 기능 PIN 6f89dcfff57d5253a9c0618d0618b85a40f1fcaa.
- Runner46334137066 Linux job141570452190 PASS / Windows job141570452457 PASS. Actual log RQA_ACTUAL_IDLE_CLOCK_TIMEX_PASS samples=60 modes0=true guard=fixture short_not_qualified=true owner=false. ActualIdle 2/2.
- Artifact15339820432 Windows host-profile only 1307 bytes API digest sha256:a65d15934238669330506f91d6ab1094c8a17f98a2bf302a94134299a78a63c8, raw ZIP independently unverified. Cycle47 Installer46333693189 both PASS.
- Next Cycle49 root-sealed exact file export/chunk transfer and host independent raw SHA verification; then host idle stage capture integration and Docker collection, independent recovery/installation. No actual Owner/isolated lab/QG07~10/F06/F01; existing approval boundaries and main HOLD maintained.
