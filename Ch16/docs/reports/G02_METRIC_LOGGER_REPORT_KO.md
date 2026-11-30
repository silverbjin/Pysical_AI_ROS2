# G02 — 신규 계측 통합 검수
상태: V2_L1_PASS / TARGETED_L0_PENDING, G01 실제 DDS scoped PASS 계승.
- Code 16-3: exclusive 14-column CSV, event/status separation, bounded asynchronous writer, duplicate/conflict/gap/wrong epoch/IO/overflow accounting. Actual typed source SHA is immutable main Ch15 closure; Ch16 SHA separately manifest.
- Resource monitor: owned launch process tree only, 1 Hz, CPU percent one-core, RSS bytes, threads, missing/warmup. Ten-second pre-start observation, no safety threshold changes.
- Actual DDS new normal run with logger and MCAP subscriptions discovered before admission. Ch15 recorder QoS/typed decode reused unchanged. Independent comparison with executor JSONL, original ROS event order/key/payload and G01 terminal/stop/cleanup contract. Raw bag/CSV withheld from public artifact; sanitized summary/hash only.
- Unit fixtures normal/duplicate/gap/wrong-epoch/IO + exclusive creation. V2 actual unit tests 6/6 PASS.

[V1 RED](G02_V1_LOGGER_SHUTDOWN_RED_KO.md): actual mission succeeded, logger wrapper failed, residual graph detected. Direct installed executable V2.

## V2 actual L1 acceptance evidence
- PIN a7e7b287393b0f51488a7be1b8b1711f89003503, run46440592271 / job141925228334 / artifact15388883664; direct download ZIP 4817 bytes SHA256 16fab63cde621712e09b1c74c4c4502a688ccd21d09fda2a1c23899ed14a3fd0, exact 9/9 internal manifest hashes and CRC verified. Book CI46440606785 success. Upstream build4/4, overlay2/2, unit6/6.
- Actual normal COMPLETED; 4 exact terminal UUID, 23/23 typed event key/order/payload from CSV, MCAP and producer JSONL matched in CI; 305 status rows, total328/328 flush, no overflow/duplicate/gap/conflict/epoch/IO errors. All 10 required topics nonempty. Resource18 samples at 1Hz (missing counter7; no complete lifecycle claim). Child7/7 exit0 including direct metric_logger, force0, launch0, pre/post 10 empty samples, container audit PASS. Prior V1 RED preserved. Raw bag/CSV not distributed; independent ZIP verification of sanitized receipt, not independent raw bag read outside CI.
- V3 supplements deterministic bounded-queue overflow and typed payload/order mismatch negative fixtures only, without rerunning accepted V2 actual integration. Source code runtime unchanged. G02 final gate pending these new L0 checks.
