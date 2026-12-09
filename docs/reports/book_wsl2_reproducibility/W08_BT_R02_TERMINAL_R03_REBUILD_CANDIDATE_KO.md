# W08 R02 종료 및 R03 동일 upstream 버전 재빌드 후보 검수

R02 run 48232289131, 74초, failure. ZIP 6485 bytes / SHA256 0392c4e5c9e73647a28f466cc3b5afa062dddda9c3a9c4e06bdba8d8b716b0c7, CRC PASS, 내부 15/15, source PIN 일치. 두 exact snapshot URL은 curl(60) 호스트명 인증서 불일치로 실패했으며 서버의 실제 파일 부재는 확인하지 못했다. TLS 완화 금지.

현재 APT index 원본에서 기존 upstream 2.6.0 / 2.1.2를 유지하는 새 rebuild 2종의 정확한 버전·size·SHA256을 얻었다. 나머지 3개 pin/hash 그대로. 임의 최신 버전이 아니라 이 두 후보만 교체, 다운로드 SHA256과 실제 설치 API/ROS snapshot 및 기존 BT/mock 테스트로 호환성 판정한다. 현재 후보는 아직 미검수. 추출 파일명도 exact 지정하여 stale glob 혼입 차단.

동결 영향: 기존 407개 범위 중 prepare_bt_deps.sh 한 경로만 변경 후보(나머지 런타임 소스는 이 commit에서 변경하지 않음). 과거 v7/v53 및 원본 결과, 실패 기록 변경 없음. 현재 소스로 13.7 실제 사례는 새 freeze 지정 필요; guide의 stale branch/sparse 경로도 정정. 13.8은 이미 새 freeze 생성 계약이다. 역사 PASS 자동 전파 금지, 실제 WSL2 Level2 대표 1회 별도.

W09-R01: 기존 Ch10 L4 receipt 및 publication receipt 재조회, 승인 runtime PIN/현재 개발 branch/개발 main/독자 main 네 지점에서 ROS workspace 및 QA tree 동일. 8개 범위 한정 인수 재사용, 50N posture 제한·non-trot/reverse/50Hz dynamic·manual GUI·vendor RED·fresh OS 제한 보존. 독립 원본 재회수 및 독자 명령 검수 미완료, stage 전이 없음.

R03 CI 종료 원본 JOIN 전 실제 WSL2 명령 배포 금지. SentinelX 지원 실행 및 외부 경로 HOLD. Main/reader 무변경, 신규 과금 0, 최종 사용자 인수 false.
