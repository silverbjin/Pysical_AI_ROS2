# G09 — Owner Windows 정상화 후 실제 timesyncd 단일 변수 실험 재분석 (2026-11-30)

## 원본 및 실제 실행
Owner approved temporary stop/restore source PIN b20f9bc7af6066f14a02ccc2e3d3a3486b2a7d99 SHA256 4ad89f807b889a7d2aabec645726bdf3c17d3c4435a0e17a04df4473267c689d; trace PIN bafcf08b2c9072467009c6f232242d74eca8a767 SHA e64e6898fa0a71acffc90761d13bce05b729af4623418f0779a4d00e54a2a9eb. Reported outer archive 84195 bytes SHA bf5a76bcafb56b339c37ac60d3afef58ea0a4769f9ed9d6f94b870c45298925e manifest26; inner 37076 bytes SHA ede7ccbe1bbf561c9c3a5a07a5eef416c5d5b41d89cd748828463e1e831bf2ae manifest16. Raw text from allowed private workspace independently analyzed; raw binary archive and all member hashes not independently verified in this turn. No raw private logs published.

EXPERIMENT_COMPLETE_REVIEW_REQUIRED, CAPTURE_COMPLETE, restore ACTIVE_AND_UNIT_FILE_STATE_MATCH, timer INACTIVE. Actual before active/running/enabled, inactive/dead/enabled/PID0 at stop, 36 during checks and capture-end, restored active/running/enabled. Live SentinelX verifies restored state and Windows LI0/stratum5/source time.windows.com,0x9. No new settings mutation by assistant. No forced-death timer test; timer armed and verified, not fired.

## Independent numerical result
719 exact JSONL rows; raw179.8300839s, midpoint MONO179.8106207685s, conservative RAW/MONO whole bounds +108.158941..108.325840ppm. Adjacent REALTIME-minus-MONO using integer nanoseconds and conservative brackets: no >100ms step nor threshold uncertainty, max absolute bracket residual218098ns. Max adjacent MONO sample gap258.066748ms (trace sampler nominal250ms; not equivalent to 50ms full qualification collector). Tick counts: 9770:4,9992:16,9996:35,9997:33,9999:80,10000:499,10001:25,10002:10,10004:9,10005:4,10034:4. Freq range -140.690796..117.255829ppm; 8/719 instantaneous tick/freq observations outside +/-1000ppm. Status8193 and0.
10s windows (start relative RAW, conservative lower/upper ppm):
| start s | lower | upper |
|---:|---:|---:|
|0|1856.708|1860.030|
|10.034|93.265|97.619|
|20.051|207.949|212.910|
|30.069|258.745|265.024|
|40.089|-71.353|-66.124|
|50.107|-289.797|-284.038|
|60.122|-95.208|-89.298|
|70.141|-13.419|-9.345|
|80.156|-8.785|-3.014|
|90.171|-9.892|-4.391|
|100.188|-8.745|-3.873|
|110.204|-3.585|1.597|
|120.220|-3.143|0.878|
|130.244|-1.633|3.389|
|140.260|-4.591|0.520|
|150.277|-3.132|2.628|
|160.294|-4.189|2.339|

First window FAIL vs +/-1000, remaining 16 within, tail near0. Whole trace NOT a stability PASS; no selective suffix qualification. Experiment starts boot-relative MONO21.334s, earlier post-repair idle first window starts24.845s with timesyncd active +1244.175..1244.412ppm. Both active and stopped cold-start show short-window rate failure. Non-paired historical observations are not proof that stop worsens or removes drift. Prior severe +9.096%/2.93s step signature not reproduced. Trace header1666/1666; decoded lines parsed Python719 entry/719 exit, chronyd114 entry/113 exit, one nonzero0x5 (state return, not necessarily errno), one boundary/unparsed event. No timesyncd call in parsed trace. chronyd not identified in local process lists; namespace and actual syscall modes remain unconfirmed. Do not kill chronyd or change tick directly.

## Decision and next
Do NOT permanently disable timesyncd on this evidence. Windows quantitative read-only PASS preserved (2538e715d01bd71405b3b8282f084205a6464471). First directly test warm steady state with original enabled/active service, using existing independently verified source bundle PIN 0816a5d116063fd0816c3de50d3a00a4fe0043cb SHA 6f4eb849209178be00ace6e0958a80b8d5fae6ebd08d35bd56c186bfdeb89cda. Extract via VerifyBundleOnly; invoke pinned source/scripts/clock_diag_windows.ps1 with -Mode preflight -Seconds 620 (existing read-only configuration collection and active guard), following explicit bounded 180s warmup; no settings change and no release-gate bypass. Collect before/after boot identity, require same WSL instance; warmup is a predeclared preparation period, not post hoc trimming. Existing short preflight parser is not the long-phase evaluator; independently analyze both raw full windows >=600s, existing ±1000ppm/100ms and guard/timex coverage. Existing collector may fail on overlap/timing; preserve result, do not weaken. If active steady state passes, favor no permanent settings change and evaluate explicit startup readiness contract before mission. If full active state fails, isolated timesyncd persistent candidate with original backup/restore only under approved supervised path. Current installed broker only permits 30s preflight; 620s requires local invocation, no privilege escalation or Remote QA expansion. No F06/F01 dispatch yet. QG07/08/10 full release remains BLOCKED/NOT_RUN/HOLD, F06 FAIL/F01 NOT_RUN, main HOLD. No hourly automation.
