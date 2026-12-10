# W09 R07 — Ch11 지도 저장 기능 회복 및 Ch12 기존 증거 재사용

- 기준 HEAD: 76415200041b6288db0382be781727d4367fb6c8
- 실행 PIN: 280f456112674f3dedb5b331a3ccd5aa31d7486e
- 환경: Ubuntu-24.04-BookQA / bookqa / Jazzy / Harmonic
- 판정: R01 실제 FAIL, R02 기능 PASS / 엄격 종료 FAIL. W10 HOLD 유지.

## 실제 실행

| 항목 | R01 | R02 |
|---|---|---|
| Job | job_d75e9520e638 | job_510b0031ac1b |
| 전체 RC | 127 | 1 |
| SLAM lifecycle | active | active |
| 지도 | 없음 | 197×197, known 1,580 cells |
| IMU / scan / filtered / odom | 미확보 | 71 / 8(360 rays) / 4 / 21 |
| map→base TF | 없음 | 확인 |
| 공식 Map Saver CLI | 124 | 0 |
| PGM | 없음 | 38,824 bytes, P5, 197×197 |
| RViz / Gazebo | 부분 창 확인 | 창 확인, 수동 시각 검수 아님 |
| 종료 | 제품 노드 오류 포함 | Gazebo -15, 강제 종료, 잔류 없음 |

R01 Gazebo transport discovery RecvMessages→env→getenv segmentation fault가 clock/world/spawn 이전 발생. 지도 미생성의 직접 장애이며 세부 원인 미확정. 초기 실행 오류를 vendor 종료 예외로 처리하지 않는다. R01 검수 래퍼도 외부 timeout 15초 및 PowerShell CRLF 결함이 있었다. R02는 기존 W06 probe를 재사용하고 환경 정리·readiness 대기·외부 CLI timeout 35초를 적용했다. 변경 요인이 복수이므로 개별 인과는 미확정이다. 제품 소스 수정 및 재빌드 없음. 자율 탐사 비활성화; 안전한 실제 탐사·후속 실습 회복 미확인. R02 strict verdict는 1 유지.

R01 host 12/12 및 R02 host 13/13 재해시 일치. R02 YAML image=map.pgm, resolution=0.05, origin=[-4.916,-4.911,0]. 원본 공식 offhost 접근 및 독립 검증 HOLD. 최초 R02 재해시 호출은 CRLF 처리 오류로 실패, 수정 호출만 성공.

## Ch12 및 원고

기존 W07 기능 33/33, wheel/200-step replay 및 ROS 통합 범위 재사용. PIN 비교에서 환경 코드 변경을 관측하지 않았고 ROS runtime/종료 테스트 변경을 분리했다. 현재 BookQA 학습 환경 NumPy 2.5.5는 ROS extra의 NumPy 1.26.4와 별개. PPO 재학습하지 않음; ROS ABI/GUI/모델 권리 HOLD. 11.7 원고를 보강 대조했으나 기존 집계 중복 제외. 12.7 외력 배열, 12.8 ROS 토픽/관절 순서/실제 action history 및 시간·안전 경계의 정합성 수정 권고. targeted 34/110, 잔여 76. 원고 원본 미배포, 새 원본 digest 없음.

## 다음

W09_R07_CH11_POST_FUNCTION_RECOVERY_AND_CH12_ROS_ABI_REQUIRED_GAP_JOIN

R02 이후 안전 정지 및 실제 후속 실습 복구가 충족되기 전 vendor 종료 gate를 면제하지 않는다. 필수 탐사 범위·Ch12 ROS ABI/권리 및 나머지 장/원고 공백은 유지. A01~A07 미승격, A08 미승인, main/reader 병합 금지.
