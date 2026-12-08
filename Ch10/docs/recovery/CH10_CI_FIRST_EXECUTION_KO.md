# CI 우선 개발·최종 SentinelX 검수 정책 (2026-12-09)
사용자 변경 지시: G00~G07 CI에서 개발·수치·실제 headless Gazebo 검수 우선. G08에서만 SentinelX 실제 WSL2/WSLg 독자 환경 검수 일괄 수행(호스트 직렬, 각 실행 1200초 이하). L4 별도 승인. CI PASS를 Local/GUI PASS로 승격하지 않는다.
## 기존 자산 재사용
- `book-dynamic-boundaries.yml`은 Ch10 명시적 제외, manual-only이므로 직접 재사용하면 다른 장만 실행된다.
- `ci/docker/next_scope.sh` 기존 colcon/xacro/check_urdf, Gazebo world/bridge, scoped shutdown 및 Ch09 물리 관측 경로를 후속 G05/G06에 검토·재사용. 기존 broad runner 수정하지 않는다.
- 기존 GHCR immutable image digest 8288028a25df2dee0f8a4980231b0b9594bfd1048cdab9fc8ac49298e079e82f 재사용. public repository 확인; standard hosted ubuntu-24.04만 사용. 신규 이미지 빌드/유료 runner/원격 인프라 확장 없음.
- 신규 narrow branch-only push workflow는 G00 실제 Xacro 확장 및 기존 원본 IK 직접 import, 독립 행렬 FK 및 수치 witness 재현만 실행. 기존 HOLD와 dynamic NOT_RUN 보존. 녹색 CI는 BASELINE_DEFECT_REPRODUCED, 결함 해결 아님.
- CI 결과 원본과 source pin을 JOIN한 뒤 G01~G02. 이후 G03/G04 결정론/ROS 계약, G05/G06 CI physics, G07 가이드. G08 전까지 SentinelX 연결 여부로 차단하지 않는다.
- G00 audit 당시의 host offline 기록은 보존. 기존 artifact 404는 별도 역사 기록.
