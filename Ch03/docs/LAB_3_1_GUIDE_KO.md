# LAB 3.1 — URDF로 첫 강체와 관절 정의하기

[장 목차](../README.md) · [전체 목차](../../README.md)

> 저장소 위치와 실습별 환경을 먼저 확인합니다. 아래의 실행 명령과 정상 결과 및 제한 사항을 함께 읽습니다.

## 학습 목표
`visual`, `collision`, `inertial`, `link`, `joint`를 비교하고, 좌표계·질량중심·관성 모멘트가 동일한 형상을 다른 목적으로 기술함을 설명한다. 결과물은 **2개 링크/1개 관절**의 `simple_arm.urdf`이다.

## 준비
Ubuntu 24.04, ROS 2 Jazzy. 책의 `~/ros2_ws`는 예시 경로이며 실제 저장소는 `~/physical_ai_ros2/Ch03/ros2_ws`이다. 다른 장의 `install/setup.bash`를 중첩 source하지 않는다.
```bash
cd ~/physical_ai_ros2/Ch03/ros2_ws
source /opt/ros/jazzy/setup.bash
sudo apt update
sudo apt install -y liburdfdom-tools ros-jazzy-xacro ros-jazzy-robot-state-publisher
```

## 실습 A — XML/URDF 정적 점검
```bash
python3 - <<'PY'
import xml.etree.ElementTree as ET
p='src/my_robot_description/urdf/simple_arm.urdf'
r=ET.parse(p).getroot()
print('robot:',r.attrib['name'])
print('links:',[x.get('name') for x in r.findall('link')])
print('joints:',[x.get('name') for x in r.findall('joint')])
assert len(r.findall('link'))==2
assert len(r.findall('joint'))==1
PY
check_urdf src/my_robot_description/urdf/simple_arm.urdf
```
**예상 관찰**: `simple_bot`, `base_link`·`link1`, `joint1`; 파싱 성공. XML 파싱만으로 물리값의 현실성은 확인되지 않는다.

## 실습 B — 링크의 중심 비교
`base_link/visual/origin`과 `base_link/inertial/origin`의 z=0.025, `link1`의 z=0.15를 비교한다. `joint1/origin`의 z=0.05는 부모 원점에서 **관절 부착 지점**을 나타내므로 관성 중심과 다르다. 변환 전후 모델의 링크 개수·관절 개수가 변하지 않는 것을 확인한다.

## 실습 C — 응용 실험
별도 실험 브랜치에서만 link1의 `visual/origin` z=0.15→0 변경 후 RViz에서 중심 변화를 관찰하고 원복한다. **관성 값만 변경해서 RViz 화면이 달라지지는 않는다.** 물리 엔진 실험은 3.7~3.8절에서 수행한다.

## 검증 체크리스트
- [ ] XML 파서/URDF 파서 종료코드 0
- [ ] 질량이 모두 양수이고 관성 대각이 양수
- [ ] joint 축·회전 범위를 설명
- [ ] 정적 형상과 실제 중력하 운동 검증을 구분
- [ ] 터미널 출력과 수정 전후 `git diff` 보관

**문제 해결**: `check_urdf: command not found`면 `liburdfdom-tools` 설치, `package not found`면 ROS 환경 source, 시각화는 3.2절의 `display.launch.py` 수정 이후 연결한다. 참고: [코드 리뷰](SECTION_3_1_REPORT_KO.md).


## 출판사 3교 정오표 — R15
원고 74–75쪽의 `simple_arm.urdf`는 2축 완성 모델이 아니라 가동 관절 1개, 링크 2개인 예제이다. 현재 완성본은 base 관성 중심 z=0.025 m, 관성 대각 (0.0135416667, 0.0135416667, 0.025) kg·m²를 사용한다. 원고의 단순 예시 0.1과 구분한다. URDF 파싱은 물리 정확도를 보장하지 않으며 MuJoCo 변환/지원 범위는 별도다.

## 종료 및 복구

해당 절에서 안내한 종료 절차를 우선합니다. 실습에서 직접 실행한 프로세스만 종료하고, 다른 장 또는 실물 로봇과 연결하지 않습니다. 별도 가상환경을 활성화했다면 종료 후 해제합니다.

## 다음 학습

[다음 실습](LAB_3_2_GUIDE_KO.md) · [장 목차](../README.md)
