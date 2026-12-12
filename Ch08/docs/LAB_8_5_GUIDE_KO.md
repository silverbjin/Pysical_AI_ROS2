# LAB 8.5 — 보상 구성 요소 분해 및 경계 테스트

[장 목차](../README.md) · [전체 목차](../../README.md)

> 저장소 위치와 실습별 환경을 먼저 확인합니다. 아래의 실행 명령과 정상 결과 및 제한 사항을 함께 읽습니다.

**학습 목표:** '밀집 거리 보상 + 행동 비용 + 변화량 비용 + 성공 보너스'를 숫자로 분석한다. 실행 대상은 원고의 `compute_reward`가 아닌 저장소 `ReachEnv.calculate_reward`다.

## 사전 준비
```bash
cd ~/physical_ai_ros2/Ch08/ros2_ws
source .venv/bin/activate  # 없는 경우 LAB_8_4_GUIDE_KO.md에서 venv 준비
python -m pip install mujoco gymnasium numpy
```

## 시연: 한 스텝의 보상 항 확인
```bash
python - <<'PY'
import numpy as np
from rl_env import ReachEnv
env=ReachEnv(render_mode=None)
try:
    obs,_=env.reset(seed=10)
    action=np.zeros(env.action_space.shape, dtype=np.float32)
    _,total,term,trunc,detail=env.step(action)
    print("total",total,"terminated",term)
    for k,v in detail.items(): print(k,v)
    total_parts=sum(detail[k] for k in
        ["reward_dist","reward_ctrl","reward_smooth","reward_contact","reward_bonus"])
    assert np.isclose(total, total_parts)
finally: env.close()
PY
```

## 따라하기: 성공 반경 경계
```bash
python - <<'PY'
import numpy as np
from rl_env import ReachEnv
env=ReachEnv()
try:
    env.reset(seed=1)
    action=np.zeros(env.model.nu,dtype=np.float32)
    env.last_action=action.copy()
    for distance in (0.049,0.050,0.051):
        total, info=env.calculate_reward(
            np.array([0.,0.,0.]),
            np.array([distance,0.,0.]),action)
        print(distance, "success",bool(info["is_success"]),
              "bonus",info["reward_bonus"],"reward",round(float(total),4))
finally: env.close()
PY
```
**예상 해석:** `distance < 0.05`가 조건이므로 정확히 0.050은 성공이 아니다. `data.ncon`은 테스트 상태의 접촉 개수에 따라 0 또는 다른 값일 수 있다.

## 원리 확인·확장 실험
1. `r_ctrl` 가중치가 .01에서 .1로 커지면 큰 action의 불이익이 어떻게 바뀌는가? (코드 수정 전 수식으로 예측)
2. `last_action = -ones(6)`, `action=ones(6)`인 상황의 `r_smooth` 값을 계산한다.
3. `env.step`의 `info['distance']`를 확인한다. 현재 수정된 `calculate_reward`는 실제 계산 거리(m)를 반환한다. 이전 버전에서 distance가 누락되어 기본값 0.0으로 평가했던 기록은 오류로 보존하고, 수정 전 평가를 성공 증거로 삼지 않는다.
4. 보상이 커져도 실제 도달률이 낮을 수 있는 이유(목표 분포/탐색/성공 보너스)를 논의한다.

## 산출물과 평가
보상 계산 표(거리·제어·변화량·접촉·보너스·총합), 거리 경계 시험 로그, 오류·개선 아이디어를 제출한다. 숫자 비교 시 시드, MuJoCo 버전, XML 모델명을 함께 기록한다. 이 문서 작성 과정은 실기 실행을 수행하지 않았으므로 실제 성공률·수렴을 주장하지 않는다.

[리뷰 보고서](SECTION_8_5_REPORT_KO.md)

## R11 원고 대조 정정 (2026-12-10)

원고 270~272쪽의 `compute_reward` 예시와 현재 `calculate_reward`를 구별한다. 실제 가중치는 거리 1.0, 제어 0.01, 변화량 0.05, 접촉 수 0.01, 성공 보너스 10.0(거리 < 0.05m)이며 reward_info에는 가중치 적용 후 항목과 실제 `distance`가 들어 있다. 6차원 행동에서 이전 -1, 현재 +1이면 변화량 비용 원항은 -24, 가중 항은 -1.2이다. `data.ncon`은 모든 접촉 수이며 금지 충돌 판정과 동일하지 않다. 기존 성능 FAIL 및 학습 한계를 유지한다. 정적 대조이지 신규 물리 검수는 아니다.

## 종료 및 복구

해당 절에서 안내한 종료 절차를 우선합니다. 실습에서 직접 실행한 프로세스만 종료하고, 다른 장 또는 실물 로봇과 연결하지 않습니다. 별도 가상환경을 활성화했다면 종료 후 해제합니다.

## 다음 학습

[이전 실습](LAB_8_4_GUIDE_KO.md) · [다음 실습](LAB_8_6_GUIDE_KO.md) · [장 목차](../README.md)
