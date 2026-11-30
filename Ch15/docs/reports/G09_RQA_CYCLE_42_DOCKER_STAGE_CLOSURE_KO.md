# G09 RQA Cycle 42 — Docker lifecycle completion as a required host stage gate

## 판정
RQA_DOCKER_STAGE_CLOSURE_NATIVE_PASS. Native Linux/Windows plus actual hosted Docker fixture PASS. Not actual WSL/ROS clock collection, not production dispatch or recovery. RQA-06/07 and L3 remain HOLD. No main merge.

## 문제와 해결
Cycle40의 lifecycle receipt chain이 PASS해도 기존 host.finish_stage("docker")는 exit0와 cgroup empty만으로 done을 발행할 수 있었다. 컨테이너는 WSL stage cgroup과 별개의 Docker daemon 소유 리소스이므로 해당 조건만으로 residual zero를 증명할 수 없다.
- remote_qa_container_receipts.seal_complete: exact approved spec, all lifecycle records, both exit0 and baseline census equality를 immutable exclusive host receipt로 보존한다. 이후 추가 lifecycle claim을 차단한다.
- host.finish_stage("docker"): sealed receipt chain 및 새 full-ID census 필수. 같은 daemon에서 baseline stopped set, request/legacy set, active set 복귀를 확인하고 sealed SHA를 done에 bind.
- 후속 final stage 진입 때 _prior가 전체 receipt와 sealed spec/census/hash를 재검증한다. done-only 위조/receipt 삭제/새 외부 stopped container 발생을 거부한다.
- 실 daemon proof와 production transport는 구분한다. Hosted Linux test는 local fixture image two containers (stub ROS/python), exact-ID create/start/exit/remove/residual verification; no real 620s ROS. final stage는 모의 receipt. 실제 사용자 PC 서비스 변경 없음.
- 첫 중간 RED 46331193239 Linux 141561158484: 기존 host test가 새 필수 docker census 없이 stage 종료를 기대하여 실패. 585cf7eb8b86c9f69c109237ca0db1102e59c95e에서 기대값을 fail-closed로 변경; bb203e21521130c20f61442af6d8d04faaaa6a3c에서 전체 positive path와 tamper negative test 보완; actual daemon fixture 9d12142c1df8adb9dc1877c485297295a66fdfc5.

## 검증 증거
- lifecycle seal 1ae0ee8cabb7cdc4cef74ae9e9646a8c745a8cdf; host mandatory binding 2be4af62f1903b4153e971cf186bbb652387eb46.
- 46331267723 Linux 141561387729 PASS; Windows 141561387460 실패 원인은 Cycle41 Linux path representation (별도 보고서).
- 최종 기능 PIN f00700d3981f520277514dcc57aaf2f71ce321dc. Runner 46331586044 Linux job141562417152 PASS and Windows job141562416790 PASS. HostStageGate 7/7, ContainerReceiptTests 5/5 each. Actual Linux RQA_ACTUAL_DOCKER_STAGE_CLOSURE_PASS fresh_census=true sealed=true final_fixture=true owner=false. Windows scheduled fixture RQA_TASK_BOUNDARY_PASS owner_mutation=false.
- Artifact15337658901 Windows host-profile only, API SHA256 abb0b496498cffcd835bd751b0e1ab25aeb4a4cee44d1396c7510cc1f05d4389; independent raw ZIP not verified.
- 다음 Cycle43: actual natural terminal proof bound to exact systemd InvocationID and ExecMainPID; fixed guest controller and request-owned 620s collector, independent recovery dispatch and production installation still required. Existing successful candidate/runner PIN and read-only agent policy preserved; no user reapproval for already scoped actions, no deployment before safety gates.
