# G09 RQA Cycle 43 — exact systemd terminal witness

## 판정
RQA_SYSTEMD_NATURAL_TERMINAL_BOUNDARY_PASS. Native Linux/Windows regression and actual hosted systemd terminal fixture PASS. No Owner WSL2 execution, no production install, no main merge.

## 변경
Cycle39의 host finish_stage는 caller가 전달하는 exit0 및 empty cgroup을 사용하므로 실제 systemd invocation의 자연 종료 여부를 별도 검증해야 했다. remote_qa_guest_service.py의 observe_completion은 systemctl show 13개 property를 검증하고 이전 birth receipt의 exact InvocationID/ExecMainPID를 bind한다. MainPID=0, ExecMainCode=1 (CLD_EXITED), ExecMainStatus=0, Result=success, active/exited, Type=exec, KillMode=control-group, Delegate=no, RemainAfterExit=yes 및 동일 retained slice populated=0을 두 번 관측한다. stop/kill/timeout, changed invocation/PID, populated group 및 drift는 자연 종료 PASS로 인정하지 않는다.
Actual hosted systemd host/guest chain fixture에서 실제 one-use release 소비 후 natural exit0을 관측하고 wrong invocation/PID 거부. 이 witness hash를 host.finish_stage에 전달한다. Host production coordinator는 아직 독립 observer의 proof와 fixed command transport를 강제 연결해야 하며 fixture는 real timesyncd mutation이 아니다.

## 증거
- 구현 913125bba682860343cfb09f2e9d3dfca2035190, 기능 PIN 34d1a69442535ab1057554705d857126d0b54e85.
- Runner 46331733701: Ubuntu job141562902752 PASS, Windows job141562902421 PASS. Actual Linux RQA_ACTUAL_SYSTEMD_TERMINAL_PASS invocation=true natural_exit0=true empty=true owner=false; host/guest durable claim chain PASS. Windows scheduled recovery fixture RQA_TASK_BOUNDARY_PASS owner_mutation=false.
- Book 46331733710 PASS. Installer 46331733716 final follow-up.
- Artifact15338286859 Windows host-profile only 1303 bytes, API digest sha256:4b035e6ac1d81d51450d240ba91110cc4c0d9e53c4c2a7d7f39eda21f4a33398. Raw ZIP independent SHA not verified.

## 다음
Cycle44 host terminal receipt mandatory binding and fixed guest controller; immutable source manifest/launcher bundle, request-owned collector, actual independent recovery task and deployment. RQA-06/07 production remains HOLD. No actual QG07~10/F06/F01/isolated lab/owner acceptance. Keep old successful PIN and existing approved scope.
