# W08 R05 종료 및 R06 내부 의존성 보완 / W09-R02 병행 진단

R05 48235688585 / job 148070080092 / PIN e51e492423946e4d07f917ac2ac275a35ae47a1d. 310초 failure. ZIP 89,055 bytes, SHA256 7ebc95b24c3cec8eb719048d7b48b563ca8c746df01fc2c1a2d628a65bfb7033, CRC PASS 및 32/32 독립 검증. BT5, assets94, 기존 실행8 build/prefix, pip, BT14, ament tooling 및 공식 MuJoCo msgs import 성공. rosdep exit2: integrated_robot_interfaces 내부 키만 미해결, 원문 All system dependencies have been satisfied.

R06: integrated_robot_vision/package.xml의 실제 내부 ROSIDL 의존성은 외부 apt 패키지가 아니다. 공통 준비 helper를 frozen runtime 외부에 추가하여 독자 별도 build overlay에 local interface 1개 먼저 build, TrackedTarget/PickObject import 검수, 기존 실행8 build 유지. 13.5~13.8 안내에 helper 및 필요 sparse/ROSIDL apt 추가. CI 9개 prefix와 rosdep source set에 실제 interface 포함. 과거 freeze/런타임/모델 변경 없음. R06 CI는 정확한 13.8 guide를 검수; 다른 절 개별 실행은 자동 승격 금지.

W09-R02 diagnostic run 48236139071 success, PIN 4fc79fbd28061a6abb513515e2e9cbb19237818c, artifact 16252292759, SHA256 1eb4790f28e88f3b5ab85fe83260aee5acb564a9d9a690d5b7f99212785655ae, 14/14 독립 해시. 실제 MoveIt 2.12.4 installed generate_demo_launch: db default false, warehouse conditional. 현재 apt No packages found, rosdep no rule. 기존 W04 원본은 동일 key 외 모든 system deps satisfied, build4/ABI9 PASS. DB 선택 확장과 필수 실습 구분의 근거 확보. 아직 guide skip/실행 검수 미변경, 실제 DB는 HOLD. 후속 최소 reader command CI 필요.

SentinelX 실제 정책 미변경: 외부 경로/지원 실행 HOLD. 신규 WSL2, fresh OS, full manuscript, rights, A04 복구 및 W10 미인수. 비용 신규 0, main/reader 변경 없음.
