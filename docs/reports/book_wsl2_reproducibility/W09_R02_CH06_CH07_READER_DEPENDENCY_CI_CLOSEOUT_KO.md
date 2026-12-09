# W09-R02 Ch06/Ch07 필수 설치 명령 범위 한정 CI 검수

Ch06 run 48237078250: install/check PASS, R01 전체 FAIL의 Ch07 결함과 분리. Ch06 소스와 가이드 변경 없이 기존 성공 재사용.

Ch07 run 48239895341, PIN 9a0248f126e6e88abfed74c1a05f660079a86629, 90초, SUCCESS. ZIP 29059 bytes, SHA256 c453528b862dc10c803afdda12fc92eb874e52c726b2f65e682f23c6f29fe3c2, CRC/PIN/15개 내부 SHA 독립 검증. Ch06 description source 한 개를 Ch07 workspace에서 함께 빌드. rosdep install/check PASS, 3 packages finished 2.09s, 3/3 installed prefix Ch07. 선택 MongoDB key만 제외하며 no rosdep rule 원문 보존. 실제 DB 기능 HOLD, Ch07 full pick G01 범위 및 기존 FAIL 보존. 새로운 시뮬레이션/Owner/fresh OS 실행 없음. 전체 W09-R02 또는 W10 PASS 아님.

W08 R07 별도 진행중, run 48239895377, 동일 소스 PIN. 실제 Agent 외부 경로/지원 실행 적격성 미변경. 신규 유료 자원 없음.
