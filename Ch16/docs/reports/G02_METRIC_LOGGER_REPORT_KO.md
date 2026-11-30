# G02 V1 — 신규 계측 통합 후보
상태: V1_SHUTDOWN_RED / V2_CI_PENDING, G01 실제 DDS scoped PASS 계승.
- Code 16-3: exclusive 14-column CSV, event/status separation, bounded asynchronous writer, duplicate/conflict/gap/wrong epoch/IO/overflow accounting. Actual typed source SHA is immutable main Ch15 closure; Ch16 SHA separately manifest.
- Resource monitor: owned launch process tree only, 1 Hz, CPU percent one-core, RSS bytes, threads, missing/warmup. Ten-second pre-start observation, no safety threshold changes.
- Actual DDS new normal run with logger and MCAP subscriptions discovered before admission. Ch15 recorder QoS/typed decode reused unchanged. Independent comparison with executor JSONL, original ROS event order/key/payload and G01 terminal/stop/cleanup contract. Raw bag/CSV withheld from public artifact; sanitized summary/hash only.
- Unit fixtures normal/duplicate/gap/wrong-epoch/IO + exclusive creation. Candidate not yet verified.

[V1 RED](G02_V1_LOGGER_SHUTDOWN_RED_KO.md): actual mission succeeded, logger wrapper failed, residual graph detected. Direct installed executable V2.
