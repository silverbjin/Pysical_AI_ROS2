# W08 D05 R01 빌드 실패 및 최소 복구

- CI 48296359063, 307초, FAILURE. 원본 ZIP CRC 및 내부 SHA256 17/17 일치.
- 신규 문법 검사 py_compile이 launch/__pycache__를 만들었고 기존 setup.py launch/* glob에 디렉터리가 포함되어 ch13_navigation_reuse 설치 실패. 에이전트가 추가한 검수 준비 코드의 부작용이다.
- 영향 회귀 및 Basic 물리 실행은 NOT_RUN. 기존 R02 물리 FAIL과 별개이며 성공으로 승격하지 않는다.
- 수정: in-memory compile, bytecode 미생성 assertion. 제품 코드, 정책, 안전, 목표 허용오차 및 D04 후보는 변경하지 않는다.
- 동일 R07 recipe 및 영향 회귀 통과 후 Basic 단일 필수 실행. 추가 물리 반복 없음.
