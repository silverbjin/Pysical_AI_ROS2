# R06 및 W09-R02 R01 종료, 최소 수정

R06 48236676633, ZIP b0adc37ab6f992793b54a93f1b939bfbc154fca216f36929002219b4085e8d30, CRC/PIN/17개 내부 SHA 검증. 94 assets, apt pins5, pip check 성공. 새 helper의 ${var:?message} 내부 apostrophe로 bash parse 실패, 실제 build NOT_RUN. 메시지에서 apostrophe 제거, 동일 형태 로컬 bash -n PASS, nested helper와 guide block을 설치 전에 syntax 검수. 기존 runtime/lock 무변경.

W09 48237078250 ZIP 354f6099cfb76d55f3b9abe07c1affb709d5582acc69f78b94c56739741d4136, CRC/PIN/12개 해시 일치. Ch06 기본 rosdep install/check PASS; Ch07의 my_robot_moveit_config가 Ch06에 있는 my_robot_description 소스를 필요로 하여 실패. 해당 소스 한 패키지를 rosdep 및 colcon base paths에 추가(Ch06 전체 overlay 재사용 아님). Ch06 성공은 반복하지 않음. Ch07 신규 명령 CI 실제 3 package prefix까지 검수. 선택 DB 외 오류는 fatal; 기존 full pick BLOCKED 등 범위 유지.

Owner WSL2/GUI, SentinelX 정책, fresh OS 및 W10 HOLD 유지. main/reader 변경 없음.
