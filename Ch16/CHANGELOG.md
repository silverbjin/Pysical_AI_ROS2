# Changelog
## [Unreleased]
### Added
- G00–G05: immutable baseline, actual DDS readiness/terminal tests, metric logger, typed MCAP, KPI/replay, independent Harmonic light/IMU, isolated scan relay and sequential adapter. [인수 원장](docs/CH16_ACCEPTANCE_LEDGER.md).
- G06: README, Mock/physical ICD, TF boundary, Mermaid and typed Docstring helper (scoped L0/L1 PASS, [receipt](evidence/g06_receipt.json)).
- G07: actual Gazebo passive overlay and independent synthetic DDS freshness, scoped L0/L1/L2 PASS ([receipt](evidence/g07_v2_receipt.json)).
### Fixed (2026-11-30 UTC)
- G01 test discovery: [RED](docs/reports/G01_V1_TEST_DISCOVERY_RED_KO.md).
- G02 CLI wrapper shutdown: [RED](docs/reports/G02_V1_LOGGER_SHUTDOWN_RED_KO.md).
- G05 relay observation mismatch (cause UNKNOWN, V2 specified matrix PASS): [RED](docs/reports/G05_V1_RELAY_RED_KO.md).
- G05 direct owned adapter and actual interrupt: [receipt](evidence/g05_v3_receipt.json).
### Inherited
- Ch14 scoped Owner 4/4, Ch15 scoped Owner 9/9, historical basic native and isolated joints. [Ch15 current ledger](../Ch15/docs/CH15_ACCEPTANCE_LEDGER.md).
### Known Issues
- Full physical manipulation and physical F01 BLOCKED; Ch16 Owner/GUI NOT_RUN; rights/publication HOLD. [Known issues](docs/KNOWN_ISSUES_KO.md).
- Package version 0.1.0 is development only. No release tag or final release date before Owner approval.

G07 V1 discovery/CDR observation RED retained: [report](docs/reports/G07_V1_DISCOVERY_AND_DIGEST_RED_KO.md).

- G08 portfolio and registered claims audit PASS: [receipt](evidence/g08_receipt.json).

- G09 V4 Linux CI separate entrypoint integration PASS; Owner L3 and release rights HOLD. Functional PIN 20683938537bcc6c2a5bfb2a5bcdae5c1e4d8b8d. [V4 receipt](evidence/g09_v4_receipt.json), [Owner guide](docs/OWNER_ACCEPTANCE_GUIDE_KO.md).

- 2026-12-01: Owner WSL2 O01–O07 7/7 scoped PASS, explicit main merge approval. [Final acceptance](docs/reports/G09_FINAL_OWNER_CLOSEOUT_KO.md). Publication and redistribution HOLD; no release tag.
