# LAB 9.2 — Xacro 매크로와 4개 다리 자동 생성

[장 목차](../README.md) · [전체 목차](../../README.md)

> 저장소 위치와 실습별 환경을 먼저 확인합니다. 아래의 실행 명령과 정상 결과 및 제한 사항을 함께 읽습니다.

> 첨부 원고 「9.2 효율적인 모델링을 위한 Xacro 매크로 설계」의 학습 목적을 유지하면서 **현행 Ch09 소스의 실제 명칭·경로**를 적용했다. 환경: Ubuntu 24.04 / ROS 2 Jazzy / Gazebo Harmonic / Python 3.12 기준. 아래 명령은 검증 절차이며 이 세션에서 실제 실행되었다는 뜻이 아니다.

## 학습 목표

전역 파라미터 → 다리 매크로 → 4회 호출 구조를 추적하고, 설치된 Xacro와 RViz의 자산 경로를 검증한다.

## 1. 사전 준비와 워크스페이스

```bash
# 새 터미널: 다른 장의 install/setup.bash는 source하지 않음
source /opt/ros/jazzy/setup.bash
cd ~/physical_ai_ros2/Ch09/ros2_ws
rosdep install --from-paths src --ignore-src -r -y --rosdistro jazzy
colcon build --symlink-install --packages-select my_quadruped_bot
source install/setup.bash
ros2 pkg prefix my_quadruped_bot
PKG="$(ros2 pkg prefix --share my_quadruped_bot)"
```

`ros2 pkg prefix`가 **Ch09/ros2_ws**를 가리켜야 한다. 같은 이름의 Ch10/Ch11 패키지가 overlay에 남으면 지금 점검 중인 코드와 다른 버전이 실행된다. WSL2에서는 Gazebo GUI와 ROS 실행을 Ubuntu 터미널에서 수행한다.

## 2. Xacro 전개와 반복 매크로 검수

```bash
xacro "$PKG/urdf/robot.urdf.xacro" > /tmp/ch09_9_2.urdf
check_urdf /tmp/ch09_9_2.urdf
python3 - <<'PY'
from pathlib import Path
import xml.etree.ElementTree as ET
p=Path('/tmp/ch09_9_2.urdf')
r=ET.parse(p).getroot()
names=[j.get('name') for j in r.findall('joint')]
assert len(names)==len(set(names))
for leg in ('fr','fl','rr','rl'):
    for joint in ('hip','thigh','calf'):
        assert f'{leg}_{joint}_joint' in names
print('PASS: 12 distinct articulated joint names')
PY
```

`check_urdf` 명령이 없다면 `liburdfdom-tools` 설치를 확인한다. 각 링크의 `visual`, `collision`, `inertial`은 전개된 XML의 실제 내용을 보고 확인한다.

## 3. 설치 자산과 RViz 확인

```bash
find "$PKG/urdf" -type f | sort
test -f "$PKG/rviz/display.rviz" && echo "RViz asset installed"
ros2 launch my_quadruped_bot display.launch.py
```

**주의:** R20에서 다른 장 패키지를 참조하던 RViz 설정 경로를 Ch09 자체 share로 수정했다. 독립 overlay에서 실제 실행 결과를 확인한다.

원고 예시의 `hip_limit_min`이 아니라 실제 `robot_properties.xacro`의 `hip_min`/`hip_max`를 사용한다. FR/FL/RR/RL 좌표 반사와 회전축 부호를 혼동하지 않는다.

## 4. 파라미터 변경 실험

별도 복사본에서 `thigh_length`를 0.25 → 0.27m로 임시 변경해 전개한 XML의 4개 thigh 형상이 모두 바뀌는지 확인한다. 원본은 복원하고 `git diff --check`로 원치 않는 변경이 없는지 검증한다. 힘·접촉·IK 값까지 그대로 유효하다는 뜻은 아니다.

## 6. 학습 과제·증거 기록

| 실습 과제 | 제출 Evidence |
|---|---|
| 1. 4개의 다리에 총 12개 유일한 회전 관절이 전개되는가? | 실행 명령, 콘솔 출력 또는 스크린샷, PASS/FAIL과 이유 |
| 2. robot_properties.xacro 한 곳의 변수 변경이 4개 다리에 모두 반영되는가? | 실행 명령, 콘솔 출력 또는 스크린샷, PASS/FAIL과 이유 |
| 3. Ch09 단독 overlay에서 display.launch.py가 작동하는가? 실패한다면 정확히 어떤 패키지 조회가 원인인가? | 실행 명령, 콘솔 출력 또는 스크린샷, PASS/FAIL과 이유 |

**수용 기준:** Xacro 확장, 링크/조인트 고유성, 설치된 파일 위치가 확인되어야 한다. RViz 실행 및 모델 표시 여부는 별도 실제 증거로 판정한다.

## 7. 흔한 오류와 교정 포인트

원고의 예시 `xacro ~/ros2_ws/src/my_bot/...`는 실제 Ch09 경로가 아니다. 실제 패키지 share 경로를 사용한다.

오류를 만나면 재현 명령과 `ros2 pkg prefix my_quadruped_bot` 출력, `ros2 topic list` 결과, 사용 중인 ROS/Gazebo 버전을 함께 남긴다. 다른 장의 동명 패키지 overlay를 먼저 배제한다. 필요한 코드를 검토한 다음 실제 환경에서 다시 검증할 때까지 **실행 완료로 판정하지 않는다.**

관련: [코드 리뷰](SECTION_9_2_REPORT_KO.md) · [Ch09 소스](..) · [Ch12 교육 문서 형식](../../Ch12/docs).

## 종료 및 복구

해당 절에서 안내한 종료 절차를 우선합니다. 실습에서 직접 실행한 프로세스만 종료하고, 다른 장 또는 실물 로봇과 연결하지 않습니다. 별도 가상환경을 활성화했다면 종료 후 해제합니다.

## 다음 학습

[이전 실습](LAB_9_1_GUIDE_KO.md) · [다음 실습](LAB_9_3_GUIDE_KO.md) · [장 목차](../README.md)
