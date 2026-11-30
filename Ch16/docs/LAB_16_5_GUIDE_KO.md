# 16.5 실습 — Debug Overlay와 증거 기반 데모
코드 16-12 [DebugVisualizer](../ros2_ws/src/ch16_visualization/ch16_visualization/debug_visualizer.py)는 카메라 원본을 읽고 상단 40행만 표시용으로 바꾼다. 실제 객체 검출·bbox·Confidence는 생성하지 않는다. Header stamp/frame_id 보존, 센서 BE/V/1 구독/발행, status R/TL/10 구독. 발행 간격은 monotonic ≥200ms. 제어 토픽 발행 없음.

## 실행과 검수
G09의 immutable release 실행기와 별도 격리 domain 사용. 개발 중에는 G07 CI의 두 독립 profile을 참조한다. 이미 Ch15 interface와 Ch16 visualization overlay를 빌드/source 한 ROS 환경 및 실제 GZ_CUBE camera bridge가 있는 세션에서만 다음 명령 사용.

```bash
ros2 run ch16_visualization debug_visualizer
```

기본 기대 session identity 미지정이므로 UNKNOWN. 실제 같은 세션의 mission_id/epoch/profile/source를 확인한 뒤에만 expected_mission_id와 expected_epoch를 함께 지정한다. LAST RX는 수신 시점 기준이며 영상 stamp와 동기화된 상태가 아니다. 1초 초과 STALE, 무수신·잘못된 identity UNKNOWN. 물리 카메라 세션에 Mock status를 합성하지 않는다.

다른 터미널에서 같은 격리 domain으로 `ros2 topic info /camera/debug_overlay -v`, `ros2 topic hz /camera/debug_overlay`를 확인한다. topic hz는 수신 측 속도이므로 발행 monotonic receipt를 대신하지 않는다. RViz2 또는 rqt_image_view Image 표시에서 /camera/image_raw 및 /camera/debug_overlay를 별개 패널로 선택. 실제 RViz/WSLg 화면 확인은 G09 Owner NOT_RUN. 카메라 frame_id와 stamp를 일치시켜 비교한다.

## OBS storyboard
| 장면 | 출처 표기 | 확인할 항목 |
|---|---|---|
| 1 | GZ_CUBE_OVERLAY / 실제 Run ID | 원본 영상, 동일 stamp의 overlay UNKNOWN |
| 2 | 별도 SYNTHETIC_DDS_FIXTURE / Run ID | UNKNOWN → LAST RX → STALE, fixture임을 화면에 표시 |
| 3 | 이전 G05 Run ID / Mock | 실제 안전 반응 receipt, 동시 물리 미션으로 편집 금지 |
| 4 | G07 receipt / source SHA | 발행 간격, 헤더 및 원본 불변성, 제어 publisher 0 |
OBS에서 화면 캡처 및 텍스트 소스에 profile/Run ID/실험 범위를 넣는다. 서로 다른 실행은 split scene 또는 별도 장면으로 구분한다. 원본 영상/Owner 로그 공개는 권리 확인 전 금지. 사용자 GUI 확인은 G09. 데모가 미션 성공 증거를 대신하지 않는다.

OBS 권장 녹화 1080p/30fps; 이는 영상 저장 설정이며 Overlay의 발행 5Hz 제한을 변경하지 않습니다. 로컬 영상 제출 가능(공개 업로드 필수 아님).
