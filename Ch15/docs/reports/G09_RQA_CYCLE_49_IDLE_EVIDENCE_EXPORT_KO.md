# G09 RQA Cycle 49 — root-sealed idle evidence and fixed chunk transfer

## 판정
RQA_IDLE_EVIDENCE_EXPORT_NATIVE_AND_HOSTED_FIXTURE_PASS. Native Linux/Windows 2/2 and actual hosted Linux root seal/host verification PASS. Short fixture must not qualify production. Actual WSL transport, 620s collection and owner acceptance remain HOLD.

## 변경
- remote_qa_phase_export.py enumerates exactly nine idle output members. Root reads normal-user output only after exact systemd terminal receipt, checks owner/mode, regular single-link files, nofollow dirfd path, file identity before/after, size and exact file set. Creates exclusive root-only archive and canonical manifest; binds request, production PIN, manifest, arm SHA, terminal SHA, archive size/SHA and member manifest SHA. Production requires 620s/600s coverage and qualification guard mode; short fixture is explicitly separate and rejected by production path.
- Fixed guest control seal-idle/idle-chunk operations added; seal only after terminal, each chunk rechecks terminal identity, offset/size/hash and exact protected archive. Host fixed transport restricts stage, argument hashes, aligned offsets and bounded JSON output. No generic file retrieval or Broker extension.
- remote_qa_idle_transfer.py independently reconstructs the archive in exact offset order, verifies all chunk/ZIP/member hashes, sizes, exact names and manifest; refuses traversal/extra/duplicate members. Writes only enumerated private raw files, never overwrites existing output. Exclusive seal/transfer receipts preserve uncertainty. 
- Actual hosted Linux 3s clock/timex fixture output, nonroot ownership, actual root seal and host extraction of all 9 exact files; symlink/extra/hardlink and short-production rejection. Fixture transport not WSL RPC; no owner system mutation.
- Host idle capture + transfer still not orchestrated in production stage path; next integration must require Windows and Guest coverage and evidence before stage done. Existing independent full rate/step analyzer remains mandatory.

## 증거
- exporter ec68ee2854ab21d60d0aff42f45a39dd733d7ddf, manifest 20238b8c26b516e90d33adfcb3fea703ab3c4719, guest control a491599853f79e8c6257e1939cf9488894c085cb, host transport fa17d51ee5e4f0823980b12016b3804c7b14444d, transfer 388085dfc7c7db6c6fca0e7361bd1bc46e732a28, tests 59f7dc1fc8449478e708cc0575eb010e2360124e.
- 기능 PIN cea455d7196bbd59294efec8160f8bee304450ce, Runner46334538104 Ubuntu job141571730228 PASS, Windows job141571729899 PASS.
- RQA_ACTUAL_IDLE_EXPORT_PASS files=9 root_sealed=true hashes_verified=true short_not_qualified=true owner=false. This actual private fixture ZIP and nine raw member bytes independently verified in test.
- Book46334538043 PASS, Installer46334538050 follow-up. CI Artifact15339072927 Windows host-profile only 1303 bytes API sha256:efcbf43ff071d96afebfe07a9f7e23d3a450f8a3397d06c6687d504764bb9942; separate CI profile raw ZIP independent verification not done.
- Next Cycle50: integrate fixed idle launch with WindowsPhaseCapture, root-sealed transfer and mandatory durable host evidence. Then exact-ID Docker concurrent load/anchors, protected deployment/native restore migration, independent recovery task and real owner/isolated lab acceptance. No merge or service mutation.
