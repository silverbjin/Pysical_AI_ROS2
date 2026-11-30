# G09 RQA Cycle 41 — immutable guest launcher and fixed transaction plan

## 판정
RQA_FIXED_GUEST_SOURCE_BOUNDARY_NATIVE_PASS. Native Linux/Windows fixed plan PASS, actual hosted Linux source and private directory checks PASS. This is not a released installer or a WSL2 execution receipt. RQA-06/07 and Owner L3 remain HOLD; no main merge.

## 실패 원인 및 개선
- 이전 Cycle40의 exact-ID Docker lifecycle과 Cycle39의 host/guest gate는 보존한다. 새 remote_qa_guest_launch.py는 /opt/ch15-rqa/<PIN>의 5개 소스와 manifest를 해시/크기/정확한 파일 집합으로 검증한다. root-owned, writable ancestor 금지, symlink/hardlink 금지, WSL native ext4 확인. 기존 transaction raw SHA256 b61f58567766d79eccd14eae70d86dbb7815f8a69dcc58ffc8f81ae004c7edbc 보존.
- apply/verify/postflight/final만 fixed argv; postflight는 정상 UID/GID setpriv 및 별도 출력 경로. root private baseline exact SHA, stage replay marker 및 source hash를 gate consume 전 재검증. isolated Python and execve only. idle/docker는 신규 collector 연계 전 차단. 실제 source install/approval provenance/transport/WSL runtime은 아직 미검증.
- RED 46331060935 Linux job141560723468: SOURCE_DIRECTORY_UNPROTECTED 2 errors. 실제 hosted /opt mode 0777이 원인임을 후속 출력으로 확인. 보호 조건을 완화하지 않고 root-owned /var/lib fixture 사용 및 read allowed/write denied 실제 UID 시험 추가 (f599ebcefde6ab3a8cf8045883065e076c5826b0).
- RED 46331267723 Windows job141561387460: fixed Linux argv의 Path가 host OS에 따라 Windows separator로 변환. ba14991a4547442c43d82103bd6efda8276387f6에서 PurePosixPath 기반 수정; f00700d3981f520277514dcc57aaf2f71ce321dc exact POSIX argv regression.
- 중간 46331193239 Linux source test PASS, old fixture docker closure assertion 실패(Cycle42의 새 조건을 반영하지 않은 시험); Cycle42 보고서 참조.

## 최종 기능 증거
- 구현 5f3f058fd15ce1111f1acf4278d8fdeb8f158d94, gate/exec 920f4e8c66c71816791e0751e7bcae71cbcf5991, native device check 2274c6cc8a80a5b1fe68baf6963a50f7589f20eb.
- 검증 기능 PIN f00700d3981f520277514dcc57aaf2f71ce321dc, Run 46331586044 Linux 141562417152 PASS / Windows 141562416790 PASS. Native fixed plan 2/2 each; actual root fixture 2/2.
- 실제 로그 RQA_ACTUAL_PROTECTED_SOURCE_PASS native_root=true bytes=verified owner=false; RQA_ACTUAL_PRIVATE_BASELINE_BOUNDARY_PASS root_baseline=true normal_postflight=true owner=false.
- CI checked-out merge commit 8dd6c3148aa1a18f1a0beca5000f382637622376 source manifest SHA256 d868035bff4afab81819c1c2ecba7765415a004227cec09d6218cb8a5dfee5d4. 이것은 CI merge fixture receipt이며 owner production release PIN/manifest가 아니다. 명시적 immutable release source manifest 및 protected bootstrap은 후속 필요.
- Artifact15337658901 host-profile only 1304 bytes API SHA256 abb0b496498cffcd835bd751b0e1ab25aeb4a4cee44d1396c7510cc1f05d4389; raw ZIP independent hash 미수행.
- hosted Linux 실제 protected ext4/WSL check 및 real transaction exec는 수행하지 않았다. Owner /opt ancestry가 unsafe이면 무단 chmod하지 않고 HOLD한다.

## 다음
Cycle42 Docker final closure 통합, Cycle43 actual terminal witness, root-owned production bundle deployment/collector/independent recovery. 기존 approval 범위와 main HOLD 유지.
