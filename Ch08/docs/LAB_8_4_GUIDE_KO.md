# LAB 8.4 — 6자유도 ReachEnv 관측·물리계약 검증

[장 목차](../README.md) · [전체 목차](../../README.md)

> 저장소 위치와 실습별 환경을 먼저 확인합니다. 아래의 실행 명령과 정상 결과 및 제한 사항을 함께 읽습니다.

**목적:** 원고의 3DOF 설계를 출발점으로 삼되, GitHub `main`의 **현재 실제 구현은 6DOF**라는 점을 눈으로 확인한다. 교육 활동: 모델 관찰 → 계약 비교 → Gymnasium 테스트 → 평가.

## 준비
```bash
cd ~/physical_ai_ros2/Ch08/ros2_ws
python3 -m venv .venv
source .venv/bin/activate
python -m pip install mujoco gymnasium numpy stable-baselines3
```
헤드리스 검사에는 ROS 2가 필요하지 않다. Viewer 실습은 Ubuntu GUI/WSLg 필요.

## 실습 A — 모델과 관측 차원 검사
```bash
python - <<'PY'
import numpy as np
from rl_env import ReachEnv
env=ReachEnv(render_mode=None)
try:
    m=env.model
    print("nq/nv/nu",m.nq,m.nv,m.nu,"observation",env.observation_space.shape,
          "action",env.action_space.shape)
    print("physical_dt",m.opt.timestep, "control_dt",m.opt.timestep*5,
          "control_Hz",1/(m.opt.timestep*5))
    a,_=env.reset(seed=42)
    print("EE",a[12:15],"target",a[15:18])
    assert a.shape==(18,)
    assert env.action_space.shape==(6,)
    assert m.nmocap>=1
    assert np.isfinite(a).all()
finally: env.close()
PY
```
**정답 포인트:** 관측의 `[6:9]`는 목표가 아니라 관절 속도의 일부다. 파일별 계약을 적고 원고의 12차원과 비교한다.

## 실습 B — 랜덤 동작 시뮬레이션
```bash
python - <<'PY'
import numpy as np
from rl_env import ReachEnv
env=ReachEnv(render_mode=None)
try:
    obs,_=env.reset(seed=7)
    for i in range(30):
        obs,reward,terminated,truncated,info=env.step(env.action_space.sample())
        assert obs.shape==(18,) and np.isfinite(obs).all()
        assert np.isfinite(float(reward))
        assert isinstance(terminated,bool)
        if i%10==0: print(i, "reward",reward,"success",info["is_success"])
        if terminated or truncated: obs,_=env.reset(seed=i)
finally: env.close()
PY
```

## 실습 C — GUI 시연(선택)
```bash
python test_reach_env.py
```
R10 수정본은 마지막 세 관측값 `obs[-3:]`(현재 18차원 규격의 `[15:18]`)을 목표 좌표로 출력하며, 거리 값은 `info['distance']`를 사용한다. 누락된 거리 값을 0으로 대체하지 않는다. 화면의 빨간 모캡 목표와 EE 위치를 구분해 관찰한다. 시연 `sleep(.05)`는 화면 재생 속도 조절이며 실제 100Hz 제어 간격과 같지 않다. 이전 `[6:9]` 오출력 이력은 보존한다. 출력·종료 fixture와 구문 검사는 통과했으며 수정본의 실제 GUI 재실행은 아직 하지 않았다.

## 심화·분석 과제
1. `env.model.opt.timestep*5`를 직접 계산하여 100Hz를 설명한다.
2. `env.data.site("ee_site").xpos`와 `env.data.mocap_pos[0]`으로 거리를 별도 계산하고 성공 조건 0.05m를 확인한다.
3. 300 스텝 제한을 Gymnasium `TimeLimit`으로 적용하여 `truncated`에 반영하는 설계안을 제안한다.
4. `mj_resetData` 도입 시 기존 `mocap_pos`, `last_action`, `qpos/qvel` 초기화 순서를 설명한다.

## 성공·오류 기준
- 6DOF/18D/6-action/100Hz 확인과 finite 관측 30회면 API 스모크 통과.
- `AttributeError`, XML 컴파일 오류, 관측 차이 등은 그대로 로그 보존.
- 랜덤 행동으로 목표를 달성할 필요는 없다. **학습 성공 여부는 별도로 증명해야 한다.**

[코드 리뷰](SECTION_8_4_REPORT_KO.md)

## 종료 및 복구

해당 절에서 안내한 종료 절차를 우선합니다. 실습에서 직접 실행한 프로세스만 종료하고, 다른 장 또는 실물 로봇과 연결하지 않습니다. 별도 가상환경을 활성화했다면 종료 후 해제합니다.

## 다음 학습

[이전 실습](LAB_8_3_GUIDE_KO.md) · [다음 실습](LAB_8_5_GUIDE_KO.md) · [장 목차](../README.md)
