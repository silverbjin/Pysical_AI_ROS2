# 16.4 실습 — 실행 가능한 문서와 API 계약
목표: 코드 16-8~11을 실제 근거와 연결하여 다른 개발자가 재현할 수 있는 문서를 작성합니다.

1. [README](../README.md)의 실행 환경·범위·설치·증거·권리를 확인하고 기존 Mock와 실제 물리 결과를 구분합니다. 기존 원장은 [여기](CH16_ACCEPTANCE_LEDGER.md).
2. [Mock Mermaid](system_architecture.mmd)와 [물리 Mermaid](physical_architecture.mmd)를 Mermaid 미리보기로 열어 /cmd_vel의 단일 소유자, /scan과 stop_request, mission_block을 따라갑니다. 실제 graph/TF와 비교합니다. [ICD](ICD_KO.md), [TF](TF_TREE_KO.md).
3. [코드 16-10](../ros2_ws/src/ch16_validation/ch16_validation/mission_status_doc.py)의 타입과 Google 스타일 Docstring을 읽고, ROS 환경 빌드 후 `python3 -m unittest discover -s Ch16/tests -p test_g06_status_doc.py -v`를 실행합니다. 다섯 typed 사례: 정상/물리/ABORTED/IDLE/물리 flag 오류.
4. [CHANGELOG](../CHANGELOG.md)에서 Added/Fixed/Inherited/Known Issues를 구분하고 [실패 분석](KNOWN_ISSUES_KO.md)을 기록합니다. 새로운 릴리스 태그를 만들지 않습니다.

완료 조건: 문서 링크 정상, Mermaid 렌더, typed helper 5/5, Mock와 physical 별도, 권리 및 미검증 기능 표시. 실제 환경의 사용자 실행은 G09에 연결합니다.

## G09 검수 후보 실제 실행 진입점
[Owner 원샷 가이드](OWNER_ACCEPTANCE_GUIDE_KO.md)의 다운로드·PIN·SHA256 확인 후 해당 BOOT와 환경변수를 사용한다. 기능 PIN 20683938537bcc6c2a5bfb2a5bcdae5c1e4d8b8d. 아래 실행은 기존 합격 검수를 반복할 필요가 없는 경우 실행하지 않는다. 사용자 로컬 실습 시 새 evidence/run을 사용한다.
```bash
bash "$HOME/ch16-owner/sources/20683938537bcc6c2a5bfb2a5bcdae5c1e4d8b8d/Ch16/scripts/run_lab.sh" 16.4 --guide
```
검수 결과와 실제 archive 경로를 제출하고 scope/한계를 기재한다.
