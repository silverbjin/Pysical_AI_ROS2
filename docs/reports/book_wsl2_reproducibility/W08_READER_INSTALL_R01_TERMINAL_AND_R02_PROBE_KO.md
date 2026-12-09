# W08 독자 설치 R01 종료 및 R02 최소 복구

- R01: [48231525617](https://github.com/silverbjin/Pysical_AI_ROS2/actions/runs/48231525617), PIN `13b75ef17f454755dcd77e6a9e9ea1941f779cdf`, 74초(시작~갱신), failure.
- 원본 ZIP 6030 bytes, SHA256 `b43cccaa8386e3837556b683017b79c95176ead6dd5b69ff84d9e933933354fa`, artifact 16250651248. 독립 ZIP CRC 및 내부 SHA256 12/12, source PIN 일치.
- 독자 sparse 계약 PASS. apt index에서 기존 BT 5개 pin 중 두 버전 미확보. 실제 deb 다운로드/venv/8개 build/WSL2는 NOT_RUN. 버전 부재를 코드 오류나 전체 설치 실패로 일반화하지 않는다.
- 공식 ROS snapshot 문서 https://github.com/ros-infrastructure/ros_buildfarm/blob/master/doc/source/ros_snapshot_repositories.rst 및 Jazzy 2026-10-05 sync를 후보 근거로 삼는다. URL과 실제 deb 존재/해시 일치는 R02 실행 전 미확인. 정확한 기존 SHA256, package/version/arch 대조; 현재 APT 후보 메타데이터도 확보. TLS 유지, 시스템 apt 변경/패키지 설치/모델 실행/원본 재배포 없음.
- R02가 exact 성공한 경우에만 정규 reader 설치 경로의 최소 수정을 검토한다. 실패하면 호환성 별도 증거를 요구한다. 과거 동결 manifest와 407 소스 파일은 이번 변경에서 수정하지 않는다.
- 독립 병행 W09: Ch14 전체 recursive tree 비교 328→337 blobs, 25 경로 차이는 README/docs/evidence만. 실행 코드와 Docker/모델 manifest 동일. Ch14 sparse 및 마운트 경계 확인. 과거 82/82 증거 원본은 재회수하지 않았고 기존 범위 한정 결과를 새 PASS로 승격하지 않는다. 별도 receipt 참조.
- SentinelX 연결 정상/실제 외부 경로 미허용·지원 실행 HOLD 유지. 원격 실행 및 설정 변경 없음. 신규 과금·main/reader 변경·전체 인수 없음.
