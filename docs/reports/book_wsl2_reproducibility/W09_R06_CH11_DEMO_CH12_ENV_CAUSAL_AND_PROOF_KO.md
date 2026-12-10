# W09 R06 — BookQA Ch11 설치·명령 적분, Ch12 환경 장애 및 12.1 실제 검수

- 2026-12-10 KST. 기준 인계 3e9002df1f2050f238398b4d18dc1a9b28c112f4, 실제 source 280f456112674f3dedb5b331a3ccd5aa31d7486e. 개발 main/reader main 불변.
- 기존 D01~D09 및 A01~A08 계약 유지. 추가 관리자 인증 없이 수행 가능한 범위만 진행. 현행 공식 SentinelX script_run 및 named BookQA non-root 사용, 명령 allowlist 0, file_ops roots 0; 정책 확장/원본 우회 없음.

## Ch11
- 네 필수 패키지가 이미 설치되어 있었음. apt simulation 0 new/upgrade/remove, rosdep check all satisfied. job_c1bd9765b06f RC0 25.41s, colcon 2/2 (17.9s), 실제 install prefix 확인. 다음 job에서 build log 4/4 host 재해시. 두 초기 probe의 quoting 및 sudo 인증 실패 보존.
- job_fea9b198fad5 RC0 12.74s. Ch11.1 command_odometry_demo, isolated domain 173. 119 odom, active 90, tail 22, x 0→0.516752→0.534590m, 마지막 publish 후 0.230425s에 zero, source timeout 0.2s. odom/base_footprint frame, finite, node rc0, owned group empty, late graph empty. Host hashes 4개; offhost export 아님. ROS_LOCALHOST_ONLY 경고 보존. 시뮬레이터 없는 교육용 명령 적분이며 실제 주행/추정 정확도 아님.
- 11.2~11.7 fresh BookQA 필수 기능·SLAM/CLI·recovery 및 source/원본 JOIN 잔여. W06 이전 scoped 실제 결과는 재사용.

## Ch12
- 과거 job_114b202f0dfc TIMEOUT 181.05s: 출력은 evidence path 한 줄, 원인 미확정 그대로.
- job_34d95a9ff926: Python 3.12.3/pip 24.0 가상환경 present, 초기 wrapper의 VENV_RC 누락 및 unary operator warning으로 개별 phase rc 판정 제한.
- job_fcd991b3f83f RC1 invalid editable requirement. 고정 Git SHA의 Ch12 tree 존재(28b28cbc5087430879c2dbae065391df4bce8a25), 실제 sparse checkout에 Ch12 디렉터리/pyproject 부재. 이번 실패 직접 원인. 과거 TIMEOUT 원인으로 소급 단정하지 않음.
- job_54c4b63339ab RC0 3.55s: 기존 격리 checkout에 Ch12만 추가, SHA 및 pyproject blob b18f194c7b91446cc5d8eb22482feda33ff28409 확인, 기존 장 유지.
- job_91d91aa2dda0 RC0 15.51s: editable test,visual 설치 및 pip check 성공. MuJoCo 3.3.7, Gymnasium 1.2.1, NumPy 2.5.5, pytest 8.4.2. 학습 extras/ROS ABI 및 모델 권리 합격 아님.
- job_6f223608bcef RC0 5.23s: test_env.py 16/16, warning 4(관측 무한 범위). random/stand 각 1000 steps, 100Hz/30 obs/10s sim. random 24 falls, 64.0816deg tilt, 0.13205m min height; stand 0 falls, 0.5727deg tilt, 0.39228m min height, time limit 1. 두 목표 속도 다름. 예상 educational fall 보존, PPO 성능/학습 성공 아님. 설치 2/2 재해시 및 실제 raw outputs SHA, offhost export 및 별도 owned residual/GUI audit 없음.
- 다음은 12.2~12.8 필수 scope/source/ABI/provenance 재사용 및 제한된 추가 검수. 장시간 학습 금지.

## 원고 의미 대조 및 Ch09 수정
- 552쪽 private proof indexed text 재접근, raw materialization 불가, 새 PDF digest 없음. 이전 29행 + 신규 3행 = 32/110 targeted, 78 pending. 전수 의미 감사 아님. 원문 PDF 커밋 없음.
- 9.4 p296–300: ROS/Gz cmd_pos 명칭 및 YAML 분리, use_sim_time=True 확인. guide stale false 문구만 수정, 코드 fences 6개 동일, no product change, 실제 fresh stance/param 미검수. commit e26e6ed4b8240fa94155c365d5e17ac0d01330a8.
- 11.5 p380–383: 실제 my_quadruped_bot 및 single EKF, base_footprint, /scan/slam, lifecycle launch, map saver wrapper 10s vs 11.7 official CLI 15s. 원고/가이드 errata 제안, 실제 SLAM/CLI 추가 검수 필요.
- 12.1 p395–397: 30 obs/12 torque 일치, 5 substeps, 100Hz, separate truncated, reset 의무 등 코드 예시 보완. 추가 원고 수정 승인 전 변경 없음.

## 인수
- A01~A08 및 D07/D09 승격 없음. 이전 FAIL/HOLD/RED/NOT_RUN 유지.
- Ch10/Ch14 official roots 0 및 offhost 원본 HOLD; 3교 의미 78행, remaining required GUI/function/rights/OS verification HOLD.
- 활성 BookQA job 없음(이번 job terminal joined). 신규 CI, paid resources, product code, main/reader 변경 없음.
- 상세 receipt: W09_R06_CH11_DEMO_CH12_ENV_CAUSAL_AND_PROOF_RECEIPT.json
- 다음: W09_R06_BOOKQA_CH11_SLAM_MAP_AND_CH12_REMAINING_REQUIRED_SCOPE_AND_PROOF_JOIN
