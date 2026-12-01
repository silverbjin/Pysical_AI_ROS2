# Ch16 G09 O06/O07 최종 인수 전용 실행기
기능 PIN 변경 없음: 20683938537bcc6c2a5bfb2a5bcdae5c1e4d8b8d. 기존 4개 실제 Owner 아카이브(278개 manifest members)를 대상으로 O06 육안 확인과 O07 명시적 인수/main 병합 승인을 기록한다. 기존 155-file candidate manifest 이후 additive approval tool이며 기존 manifest 범위를 바꾸지 않는다.
실제 제출 아카이브로 Python --verify-only 실행 PASS, 4/4,278/278. 승인 파일 미생성. 실제 승인 모드는 사용자에게만 맡긴다.
스크립트 SHA256 c15bb776933df3612ad03765dbc1ada947886e5aa2ca8bdf10d4de3669cd640b. Git blob de015d06d7a85f8df9594c12ef8a5b85ea63f171.
기본 경로 ~/ch16-owner/runs. 기존 archive sidecar 필수. 외부 archive_receipt가 있으면 추가 검증하고, 없으면 독립 재검증으로 대체한 사실을 명시. 기존 runtime receipts를 재확인하며 로봇 재실행/MCAP 재디코딩/OS screenshot 생성 없음. 사용자 YES 및 APPROVE CH16 입력 시에만 새 ch16_final_owner_approval.json 생성(기존 파일 덮어쓰기 금지). Git merge는 하지 않는다. Publication HOLD. 실제 WSLg 시각 확인을 하지 않았다면 승인하지 않는다.
