# W08 D08 Native Basic R02 — 실제 WSL2 조건부 렌더링 성공

기준 e32391299dac032120ddf31e45ae29d2cbdc9e65; 기존 Job job_9023675db96b, RC0, 194.43s. 원본 독립 on-host 재해시 63/63 (81759437 bytes), component 8/8, R01 61/61 재확인. 외부 전체 archive export 아님. 실행 환경 변수만 LIBGL_ALWAYS_SOFTWARE=true; 이전 R01 실패 및 기존 Linux CI 10/10, 41/41, 86/86 보존.

## 렌더러 격리 및 통합 비교
기존 단일 RGBD, 1-slot mailbox, 독립 worker, capture overlap 재사용. 동일 자세에서 Intel/NVIDIA/llvmpipe 각각 30회 × 3 자세. 실패 자세 중앙값 31.974/92.832/5.845ms. 실제 EGL probe에서 llvmpipe 확인; mission 내 직접 GL 문자열 계측 없음. NVIDIA 강제 설정 미채택. 기존 paired render, delivery, lease 등 15/15 PASS; 최초 component admission 실패는 생성 증거 경로 두 개 때문, 삭제 없이 보존.

|지표(ms)|R01|R02|
|---|---:|---:|
|render p50|53.609|11.284|
|render p95|101.796|21.091|
|render max|191.270|52.503|
|queue p95|53.531|12.135|
|capture→health max|265.788|94.837|
|health gap max|222.350|366.876|

서로 다른 실행 시간의 전체 표본 비교; 단일 조건의 관찰적 효과, 반복 일반화 아님. 300ms safety 유지. Health gap max가 300ms 초과하는 구간이 있으므로 전체 시간 연속 freshness 보장 주장 금지.

## 기능 및 종료
10/10, navigate/find/finish, Nav terminal4, 위치 12.218mm, yaw 0.02644rad, tilt 0.06562rad, 실제 ramp contact 222.65N, 11/11 controller readback. CPU 43.99%, sim 59.836s, wall 163.836s. 9328 matched camera samples, pending 0. Engine normal, 3095 sampled fault rows 0, last ~1s 209 samples zero command, XY drift 1.852mm, max XY speed .007788m/s. Owned residual zero, lock free, bag closed magic PASS, telemetry errors 0. No independent full-step contact stream; no full/pick/Level3/new OS/GUI acceptance. R01 VISION_EXPIRED and historical forbidden contact failures retained. No main/reader changes or paid resources.

## 독자 적용 후보
Ch13.8 Level2 Basic 헤드리스 실행의 기존 command 앞에 LIBGL_ALWAYS_SOFTWARE=true를 프로세스 단위로 적용하는 조건부 대안. 전역 shell/GPU 설정 변경 금지. 동일 model/guide command bytes, source PIN, existing install. WSLg/Gazebo/RViz 또는 다른 PC의 보편 설정으로 일반화하지 않음. D09 guide metadata 및 W09 필수 공백 해소 필요.
