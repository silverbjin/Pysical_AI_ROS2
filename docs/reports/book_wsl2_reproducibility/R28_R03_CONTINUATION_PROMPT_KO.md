# R28-R03 — 독자 실행 경로 종결 및 최종 배포 후보 동결

## 역할과 목표
ROS 2 Jazzy·Physical AI·WSL2·Gazebo Harmonic·MuJoCo 기술 검수 전문가로서 R28 작업을 이어간다. 기존 A08 인수와 권리 결정을 유지하고 개발 저장소 없이 독자용 main만으로 필수 실습이 가능한지 검증한다. 검수 인프라 자체 개선이나 전체 재실행보다 독자 차단 문제와 변경된 실행 계약을 우선한다.

## 권위 기준
- 개발 저장소: silverbjin/Pysical_AI_ROS2
- 독자 저장소: silverbjin/physical_ai_ros2
- 작업 브랜치: feat/book-ch01-ch14-wsl2-reproducibility
- 최신 GitHub HEAD 및 BOOK_WSL2_STAGE_STATE.json을 먼저 읽는다. 이 인계문의 작성 직전 부모 HEAD: f25d0d4fe766fba6a691e7bc70e70c30513861b9
- A08: 03e0aa8884cb6b9e0f0b58780895891c27f5b28b (2,150개, 인수 유지)
- R28-R01 기존 동결 작업 후보: 3bba30539255f7026e402450d9d6d4a47e0932f8 (2,147개)
- R02 BookQA 작업본: /home/bookqa/bookqa-r28-7e94s1d6/r02-repo
- R02 후보는 24개 변경·47개 제외 후 2,100개 파일이 관찰되었으나 아직 Git Commit/Tree/Manifest 동결 미수행이다. 기존 R01과 A08은 수정하지 않는다.
- 권위 Receipt: R28_R02_DEPENDENCY_PORTABILITY_RECEIPT.json, R28_R02_NATIVE_DELTA_VALIDATION_RECEIPT.json, R28_R02_CONTINUATION_RECEIPT.json
- 재개 지점: R28_R03_BOOKQA_READBACK_AND_CPU_INSTALL_CAUSAL_RECOVERY_THEN_REQUIRED_DELTA_FREEZE

## 수행 순서
1. SentinelX 공식 경로에서 BookQA 가벼운 실행 및 파일 readback을 확인한다. 마지막 /bin/true도 timeout이었다. 기존 설치 job 두 건은 종료되었으며, 먼저 남은 소유 프로세스와 디스크/I/O 및 부분 venv 상태를 읽기 전용 확인한다. 사용자 환경 재시작·삭제·전역 설정 변경 금지. 연결이 불가하면 GitHub 정적/문서/권리 감사 등 독립 작업을 이어가며 NOT_RUN을 유지한다.
2. R02 실제 diff 및 local r02_edit.json, r02_static.json, r02_navigation.json, r02_command_syntax.json을 확인한다. 기존 변경을 중복 적용하지 않는다. 24개 변경/47개 제외와 역사적 JSON 87개 동일성, 보호 경로 9개 시험, 631 셸 문법, 1040 링크, 7 Alias를 계승한다. 삭제된 개발 전용 도구가 실제 동적 호출 경로에 필요한지 확인하며 과거 동결/실패 증거는 그대로 보존한다.
3. Ch14 CPU 설치를 원인 기반으로 종결한다. wheelhouse /home/bookqa/bookqa-r28-7e94s1d6/r02-cpu-native/wheelhouse의 45개 고정 wheel SHA256은 이미 검증하였다. 네트워크 취득을 반복하지 않는다. R01 install 내부 RC124(50초), R02 RC124(180초), onnx import 실패를 보존한다. 실제 I/O/설치 단계 원인을 조사하고 필요 시 새 격리 venv에서 동일 lock 및 해시를 유지한 --no-compile 또는 분할 설치를 사용하되 문서와 검수 명령의 동일성을 확인한다. pip check 및 g00_cpu_smoke.py의 실제 ABI, ROS, ONNX 검수까지 완료한다. 시간 제한을 안전 기준 변경으로 해결하지 않는다.
4. Ch13의 변경 경로만 검수한다. 이전 94개 공식 원본의 해시 검증 증거와 기존 compatible build를 재사용하며, 필요한 경우 공식 원본 직접 취득 또는 권한 내 읽기 전용 보존본 회수 후 정확한 해시 확인을 수행한다. 새 소스 동결을 생성하고 staging, install audit, 변경 guard/launch/build, 필수 Level2 Basic의 영향 범위를 확인한다. 기존 freeze 87개를 재작성하지 않는다. 실제 변경된 실행 경로는 필요한 범위에서 실제 검수한다. 전체 Full Mission, 모델 재학습, 불필요한 Gazebo/MuJoCo 전체 반복 금지.
5. 15 README·110 공식 가이드의 의미적 명령 매핑과 필수 의존성 폐쇄, 최종 allowlist·권리 보존, 실제 colcon 패키지 인식을 마무리한다. GHCR 기존 digest 유지; 공식 문서의 별도 공개 설정과 현재 익명 manifest 확인을 계승하되 실제 package 관리 설정 및 Private 전환 사후 익명 접근은 구분한다. G07 원본 23개/11 payload PASS 재사용, tag book-ch01-ch14-v1.0.0 사용 가능 여부 실제 확인. 실제 공개 Release 및 URL 검증은 승인 후에만 한다.
6. R02 local 후보에 대한 정확한 Git Commit/Tree/Manifest와 변경 행을 확인하고 GitHub에 단계별 Receipt 및 재현 가능한 변경 자료를 기록한다. 아직 동결하지 못한 상태를 성공으로 바꾸지 않는다. P01~P08 만족 후 R28-07 최종 후보 동결, 사용자에게 공개 배포 승인 요청. 명시적 승인 이전 개발 main/독자 main 변경, G07 발행, Private 전환 금지. P09·P10은 별도 실제 승인 이후 수행한다.

## 연속 작업 지침
실제 차단 문제만 수정하고 독립 작업은 승인 요청 없이 계속한다. 새 유료 자원 금지, 기존 FAIL/HOLD/RED/NOT_RUN 유지, 실제 미검수를 PASS 처리하지 않는다. 권위 원장·Receipt를 각 작업 단위 종료 시 커밋하고 Readback한다. 이번 작업이 종료되는 시점에는 최신 HEAD와 실제 결과, 다음 재개 지점, 잔여 Gate, 금지 사항이 포함된 **다음 작업 무중단 프롬프트를 작성하고 GitHub에 게시**한다.
