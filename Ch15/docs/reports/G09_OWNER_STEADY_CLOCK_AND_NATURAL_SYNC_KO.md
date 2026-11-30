# G09 — actual steady-state original-configuration diagnostics and durable Windows sync repair (2026-11-30)

## Actual collection and integrity boundary
Owner completed existing pinned bundle 0816a5d116063fd0816c3de50d3a00a4fe0043cb, mode preflight, requested620s x2 after planned180s warmup. Receipt collector_exit0, same_boot=true, same_pid1_start=true. Actual status COLLECTON_COMPLETE_REVIEW_REQUIRED / acceptance NOT_EVALUATED, both wsl_exit0, analysis_exit0. Reported ZIP 4081160 bytes SHA256 008fd25f8cbd9db72d8840bf50020cf53d9f8bf642b1d9cc0a2d0c48e3ee39e2. Manifest and extracted evidence available privately; ZIP raw bytes and full member hashes not independently verified. No claim of full 69,590 raw row independent recomputation; stored cross-analysis parsed in chunks, failed window endpoint raw samples independently read and recomputed in all three load layers. Raw personal logs not published.

| phase/layer | samples | duration_s | max abs RAW/MONO window bound ppm | step >100ms (stored analyzer) |
|---|---:|---:|---:|---:|
| idle Windows |9959|623.4018833|NA|0|
| idle WSL |12400|619.948817626|400.308364|0|
| load Windows |10043|628.3816421|NA|0|
| load WSL |12397|619.983722292|1401.296642|0|
| load plain |12395|619.960440292|1403.600034|0|
| load ROS |12396|619.977831403|1838.360149|0|

All stored layer quality COMPLETE, no gaps in analyzer, 69,590 samples. Idle cross-layer candidate within review, load DIAGNOSTIC_FAIL, three window32 failures, unknown empty. Guest/QPC anchors lower/upper bounds within provisional +/-1000; container/host anchored lower coverage614.670/614.673s, both within rate bounds. ROS system/steady/ROS clock comparisons to corrected MONO within limits; not proof against independent RAW anomaly. Container residual diagnostic list empty, wsl_exit0.

## Exact failed-window alignment
Independently fetched raw endpoint rows and calculated conservative bounds from delta RAW divided by max/min bracketed MONO delta.
- Host +1401.246572..1401.296642ppm, UTC04:26:50.304..04:27:00.304 (KST13:26:50..13:27:00), elapsed phase320.882s.
- Plain +1403.539950..1403.600034ppm, UTC04:26:51.562..04:27:01.562.
- ROS +1838.280401..1838.360149ppm, UTC04:26:52.618..04:27:02.668.
Same time-domain common kernel behavior supported, not proof of actual correction writer or load causality. Whole host RAW/MONO idle -0.6655ppm, load -0.1463ppm; averaging hides failure. No timeout or safety threshold relaxation.
- Guard idle310/load312 records, all ok, same instance per phase, active/running/enabled, original same service PID during run, max gap2.064/2.057s.
- Timex modes0 125/125 each; instantaneous +/-1000ppm combined tick/freq criterion violated idle2/load1. Idle tick9961..10001; load9970..10000. Load bad tick9970, freq+21.121338ppm at MONO2790.5815s (outside failed 10s window, do not infer exact same event). Load status8193 observed. Therefore idle CROSS_LAYER candidate is not full timex PASS either.

## Windows persistence blocker
Earlier VerifyOnly result two windows PASS, actual source report2538e715d01bd71405b3b8282f084205a6464471; original peer restored 0x9. New actual w32time.txt at long collector start (KST~13:10:53): LI0/stratum5, Last Sync Error2 inaccurate time data, last successful sync12:13:22, age3451.1095378s, root dispersion7.770397s, MinPollInterval10/Max15/SpecialPollInterval32768, source time.windows.com,0x9, displayed polling1024s. Live basic status after experiment still last successful sync12:13:22 (now old); current verbose state not available via remote policy. No new external UTC probe during full run. Previous point-in-time PASS does not establish sustained Host health; direct causal relationship between Windows error and window32 not proven. Microsoft docs recommend 0x8 adaptive polling for documented SpecialPollInterval spike condition (https://learn.microsoft.com/en-us/troubleshoot/windows-server/active-directory/specialpollinterval-polling-interval-time-service-not-correct), not proof that this case is Spike state. No permanent Guest change while Host authority remains unqualified. Current remote calls started approved Ubuntu-24.04 to check restored service and Docker; both other distros initially stopped, no clock/service changes, no active containers observed. WSL boot after end not counted as same-instance measurement.

## Narrow repair implementation (no Remote QA expansion)
Use existing OwnerRecoveryApproved mode; one extra *read-only* post-reference window only for genuine coverage shortage, rc0, observed sample count1..3, valid measured max/median within unchanged limits, preserve original and repeat evidence; no repeat for high offset/native failure or repeated shortage. Each passing window still requires >=4/5 each, median<=100ms/max<=200ms. No extra resync. After two successful post windows, require a new distinct last-successful-sync timestamp and QPC-consistent age reset without additional manual resync by runner, max1800s observation, 60s polling, exact service PID/static config and final external reference validation. Not proof no external manual intervention; supervised no concurrent sync commands. On failure original peer and owned service state restored under existing safeguards; uncertain restoration/manual recovery reported. No new registry policy or clock rewind. Actual NTP hostname unchanged, 0x9->0x8 only if existing need-repair logic says required. Current original restored settings are not declared healthy. Max1800s is bounded observation budget, not a new robot latency acceptance threshold.

## CI
RED46356040880 scope diff included post-baseline evidence-only docs, no actual owner mutation. Scope base updated to evidence HEAD ce8e269fe6418f49986ea18e3e094e94c9b72fdd. GREEN functional PIN 760be93692a081efdfb778ca40cc5a604cadd8da, raw release SHA256 f77c2a238810bde8234d332a337052362bc29271f515acaa730703efec44bf73 verified from raw Git blob in both shells. Runner46356065876 job141640321173 success, Windows PowerShell5.1 and pwsh7.6.10 OWNER_NATURAL_SYNC_AND_COVERAGE_RECHECK_QA_PASS fixture=true owner=false. 17 fixture transactions per shell (11 prior+6 new) including recovered coverage, persistent shortage, high offset/no retry, native failure/no retry, stale natural sync, natural sync error. Book46356065896 success. New actual W32Time change NOT_RUN. Draft PR210 unmerged. QG07/08/10 full release BLOCKED/NOT_RUN/HOLD, F06 FAIL/F01 NOT_RUN/main HOLD.

## Next
Use same approved supervised Windows one-shot (new PIN/SHA), only after stopping robot workloads, no concurrent manual resync, save private evidence to existing workspace. If automatic new sync PASS, then Guest-only longer intervention with original service backup/restore and same 620s gates; if natural sync fails or repeated external coverage fails, preserve rollback and isolate Windows time source/network or polling failure before further Guest experiments. No repeated identical resync, no permanent Guest disable until qualified. Existing actual full-release HOLD maintained. Separate lab condition removed; current host experiment scope approved.
