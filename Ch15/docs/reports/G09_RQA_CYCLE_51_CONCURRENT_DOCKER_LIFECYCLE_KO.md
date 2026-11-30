# G09 RQA Cycle 51 — concurrent exact-ID Docker load lifecycle

## 판정
RQA_CONCURRENT_DOCKER_LIFECYCLE_HOSTED_PASS. Actual hosted Linux Docker two simultaneous active containers, natural exit0 and residual-zero PASS; initial native Linux/Windows Runner PASS. Additional no-retry native regression is still running at this handoff; do not declare its PASS until CI completes. No real ROS image, 620s load evidence, actual WSL transport or owner mutation. Main remains HOLD.

## 구현
- Added exact-ID detached start to existing container contract (preserved attached start for prior fixtures).
- remote_qa_concurrent_load.py binds existing approved spec, host durable journal, prior consume receipt and independent guard before fixed daemon command. Creates both with write-ahead claims and exact full-ID inspect receipts before starting either. Detached starts each bind start claim and inspect timestamp. Stable daemon census and exact running state for both prove concurrent start, not elapsed coverage.
- After collection, observes natural exit0 and immutable start identity for each before removing exact IDs, verifies fresh census and seals lifecycle. No force removal, name/label discovery, retries, or recovery dispatch on uncertain mutation. Independent recovery remains mandatory.
- Actual hosted test creates a small local no-pull fixture image and two non-root containers blocked on separate output release files, verifies both active simultaneously, releases each, confirms exit0 and original census. Actual ROS and clock sampling not tested. Force removal only in isolated CI test finally for own exact fixture IDs.
- Added native failure fixtures: lost create/start response, unrelated container and guard failure prevent further dispatch. Final regression pending.

## Evidence
- Cycle50 final installer 46335099631 both PASS.
- detached start e309d30a15197dafb22b823a6e754f894dd136d9, coordinator 95d4d14ccf03a15289d62ec5ded4c8d32a77b1ad, actual fixture f8c528c101357c507307b95b1816db9500a094e5.
- Initial functional PIN a3f22ecf86b9aaa688ce9e9abfe8611aec7dba91 Runner46336323900 Linux141577381063 PASS / Windows141577381465 PASS. Actual log RQA_ACTUAL_CONCURRENT_LOAD_PASS concurrent=2 exit0=true residual_zero=true ros=false owner=false.
- Artifact15340047605 host-profile only 1306 bytes API digest sha256:2d8faa2fce5bf7d464a56b863ac35fbb9f3a26127a30cf412b7acf1c508f2a2b; independent raw profile ZIP not verified.
- Native failure tests 1c60174f1aa0f7cc78687ceb3679dd8004ab2f7f; latest functional PIN 633b605ded8cf52db6761f9bb4e226b8bc898d7a. Runner46336424834 and Installer46336424808 pending at handoff; check actual final results, fix any failures, update report. Initial Installer46336323911 Windows pending.

## Exact next action
Verify latest CI then implement fixed Guest exact-ID read-only container anchors with measured guest monotonic brackets, request-owned concurrent 620s load collector, Windows companion and sealed raw evidence bound to stage. Integrate immutable native deployment/baseline migration and independent recovery before actual owner dispatch. No owner PC change or merge. Existing scheduled resume must avoid concurrent writes; report the verified actual outcome, not a projected PASS.
