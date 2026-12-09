# W07 N04 — Ch10 성공 사례 차등 분석 및 적용 (2026-12-09)

기준 826cf20f5b304b868d685bb2002cd859a103ff5a. 현재 N04를 PASS로 승격하는 문서가 아니다.

## 사실 대조

Ch10 원장 blob 45e2fe120dad1a344e1daba44513436d4ba850a5 및 실제 runner blob 453b3e1a390220fa0d76bfc12dd0a22e341dadd7 조회. Ch10과 W07은 DESKTOP-4B51LPI, Agent 0.23.60, Free, allowlist32, script_run disabled 동일.

W07 자체의 preflight는 업로드, host SHA256, bash -n, 실제 실행 rc0/1.9초 모두 성공(1506 bytes, receipt ddab185826fc25d4f5e9ac808fb486da448ba1b0). 차단은 이후 통합 Core runner upload 한 요청에 발생. 기록된 후보 SHA256 723d5e81ea48a24377f864b67adef9834ab3a3819a83b62cf66f1e5254018ad9, local bash -n/AST PASS. 정확한 거부 payload, 요청 ID, 시각, 원본 Git 경로/commit과 구체 검사 사유는 회수되지 않았다. 원격 실행 NOT_RUN. Agent 설정 문제로 확정하지 않는다.

Ch10 첫 qualification CI 48199198130 / 2a40d156... 실제 API completed success 확인. 6509 bytes runner, upload/WSL SHA match 및 bash -n rc0. 후속 physical CI 48202359197 / 68c74e51... 실제 API completed success 확인. 동일 pin 7273 bytes runner, upload/WSL SHA match 및 bash -n rc0. repair_foundation 91.82s RED 보존, dynamic 92.55s, force 98.04s 실제 검수 성공. G07 CI 정적 검수와 G08 실제 GUI는 별개. 기존 W07 preflight 성공 이후 Ch10이 성공했으므로 호스트 전체 차단이라는 해석은 부적절하다. 단, CI 성공 여부·길이·내용·복잡도가 OpenAI 안전 검사 결과를 결정했다는 증거는 없다. Ch10 이전 1200초 계약과 현재 관측된 일반 exec 최대600초도 구별한다.

## 실제 적용

기존 BOOK_WSL2_NATIVE_QA_ADMISSION_CONTRACT.json에 이 차등 분석 및 적용 경계를 추가한다. 신규 runner나 새로운 실행 경로 구현은 하지 않는다.

- Ch10의 이식 대상은 exact PIN/asset identity, 범위 한정 qualification, admission과 runtime 분리, 동일 host 직렬 및 종료 원본 검수 계약이다. Ch10 실행 권한이나 과거 업로드 성공을 W07 승인으로 전용하지 않는다.
- W07의 실제 reader 설치/기능 검수 pin f114714e...과 현재 기준에서 pyproject, ppo, ROS checker, ros_env, launch, package.xml 6/6 Git blob 동일 확인. 기존 Wheel/Replay 정적 fixture 5/5 receipt 재조회; 재실행하지 않는다. 이 증거는 차단 payload 동일성이나 전체 source equality를 보증하지 않는다.
- 실제 잔여 범위는 Wheel 독립 설치/asset, 신뢰 가능한 원본 locomotion Replay, ROS 실제 transport, H05이다. 전체 설치·GUI·33개 기능 반복 및 신규 학습 불필요. 정확한 차단 원인 확인에 필요한 원문/요청 ID가 없어 공급자 판정 미확정.
- 공식 지원에서 해당 합법적 시뮬레이터 검수 scope와 요청의 지원 절차를 확인하고 근거 reference를 기록할 때만 N04 재판정한다. 원래 오류 문구, 후보 SHA256, W07 preflight 성공, Ch10 성공 및 실제 필요한 scope를 전달할 진단 자료로 삼는다. 지원 요청 원문 재전송이나 차단 우회는 하지 않는다. 이번 지원 문의 발송 없음.
- 기존 수동 Wheel/Replay PAUSED 유지. remote_dispatch HOLD, supported_route=null, approval_reference=null, N05 HOLD, N06 NOT_RUN. 현재 host 전체 프로세스 부재를 추정하지 않는다. 원격 upload/exec, 새 CI 요청, 신규 runner, 권한 확대, 유료 자원 없음.

## 원장

110행 Matrix blob bd9eb86c0945af5fa73d7a6991c20f2a7d7cd368 유지. A01~A08, 과거 FAIL/HOLD/RED/NOT_RUN, 기존 Ch10 L4/배포 및 Issue #123 종료 보존. main/reader 변경 없음. 새로운 실제 runtime PASS 없음. 기술적 준비 상태와 외부 지원 판정의 경계를 분리한다.

## 공식 공개 지원 지침 확인 (2026-12-09)

- [OpenAI — Troubleshooting plugins and apps in ChatGPT](https://help.openai.com/en/articles/20001497-troubleshooting-plugins-and-apps-in-chatgpt): 명시적 안전 차단은 앱 권한 변경, 재연결 또는 저장된 승인으로 해제되지 않는다. 반복적인 권한 변경을 중지하고 정확한 오류 및 표시된 진단 ID를 포함해 지원 문의한다.
- [OpenAI — How can I contact support?](https://help.openai.com/en/articles/6614161-how-can-i-contact-support): 공식 Help Center 채팅을 이용하며 실제 오류, 시각/시간대, 환경, 요청 ID(표시된 경우), 민감정보가 제거된 진단 자료를 제공한다.
- 기존 문의는 사용자가 제출했다고 보고했으나 Case ID 및 해당 W07 실행 범위에 대한 구체적인 지원 절차/해결 회신은 확인되지 않았다. 공개 지침 확인은 개별 실행 승인 또는 차단 해소가 아니다. 기존 문의에 필요시 차등 분석 근거를 추가한다. 이번에는 문의 재발송, 차단 재현, 권한 수정, CI dispatch, 신규 runner, 실제 실행 없음.
- 기술 준비 자산 재사용 → N04 지원되는 실행 범위 확인 → Wheel → trusted locomotion Replay → ROS → H05 순서를 유지한다. 추가 인프라 동결 및 기존 A01~A08/110행/기술 이력 보존.
