# LAB 3.5 — 로봇 외형과 실제 충돌 범위 비교

[장 목차](../README.md) · [전체 목차](../../README.md)

> 저장소 위치와 실습별 환경을 먼저 확인합니다. 아래의 실행 명령과 정상 결과 및 제한 사항을 함께 읽습니다.

## 목표
`visual`은 표현, `collision`은 접촉 검사, `inertial`은 질량 분포임을 **동일 링크에 대한 XML·GUI 관찰**로 설명한다. 현재 모델의 정적 비교를 수행하며 수동 GUI 관찰은 별도 검수한다.

## 1. 파일 선택·모델 구분
```bash
cd ~/physical_ai_ros2/Ch03/ros2_ws
grep -n -A 22 '<link name="link1"' src/my_robot_description/urdf/two_dof_arm.urdf
if [ -d src/my_robot_description/meshes ]; then
  find src/my_robot_description/meshes -maxdepth 1 -type f -name '*.stl' -print
else
  printf '%s\n' 'Optional STL assets not included; primitive model is the default.'
fi
```
기본 URDF는 단순 primitive box/cylinder이며 STL은 주석화된 선택 심화 경로다. 권리 미확인 STL·이미지는 기본 배포 대상에서 제외한다. `meshes` 디렉터리가 없거나 목록이 비어도 기본 XML·GUI 비교 실습을 계속한다.

## 2. 정적 비교 실험
```bash
python3 - <<'PY'
from xml.etree import ElementTree as ET
p='src/my_robot_description/urdf/two_dof_arm.urdf'
r=ET.parse(p).getroot()
l=next(x for x in r.findall('link') if x.get('name')=='link1')
for tag in ['visual','collision','inertial']:
    e=l.find(tag)
    print(tag, 'origin=',e.find('origin').attrib if e.find('origin') is not None else {})
PY
```
**기대**: 현재 모델의 link1 visual/collision `xyz=0 0 0.25`, `rpy=0 0 0`; inertial 중심 `z=0.25`. 서로 다른 geometry를 써도 중심축은 같아야 한다.

## 3. GUI 검사
```bash
source /opt/ros/jazzy/setup.bash
colcon build --symlink-install --packages-select my_robot_description
source install/setup.bash
ros2 launch my_robot_description display.launch.py model:=two_dof_arm.urdf
```
RViz에서 RobotModel의 Collision geometry 표시를 켜거나 Gazebo에서 충돌 형상 렌더링을 활성화하여 visual과 비교한다. 이전 모델의 축 불일치 이력은 현재 모델의 예상 결과가 아니다. 실제 물리 운동은 3.7·3.8에서 별도로 확인한다.

## 4. 응용 과제
선택 심화: 별도로 적법하게 취득한 STL이 있을 때만 visual 변경을 시도한다. STL이 없으면 이 과제는 생략하며 기본 실습 결과에 영향을 주지 않는다. STL로 visual을 바꾸더라도 collision은 저해상도 primitive를 유지한다. STL 단위와 축을 Blender에서 확인하지 않고 임의 scale로 맞추지 말 것. `link_1.stl`·`link_2.stl` 동일성은 파일 정보로 확인되지만 형상 설계 의도는 확인되지 않았다.

## 합격 기준
코드 링크, XML 출력, 충돌체/외형 스크린샷, CoM 공식 계산 과정, 전체 시스템 테스트 미수행 항목을 증거로 남긴다. [리뷰](SECTION_3_5_REPORT_KO.md).


## 출판사 3교 정오표 — R15
원고 87–89쪽 대비 현재 정적 URDF link1은 visual box(0.05×0.05×0.5 m), collision cylinder(r=0.05 m, h=0.5 m), 양쪽 중심 z=0.25 m 및 rpy=0이다. Gazebo용 Xacro는 두 팔에 box collision을 사용한다. 6개 관성값은 대칭 텐서의 독립 성분이지 고유값 6개가 아니다. 렌더링 부하와 충돌 검사 부하를 구분한다.

## 종료 및 복구

해당 절에서 안내한 종료 절차를 우선합니다. 실습에서 직접 실행한 프로세스만 종료하고, 다른 장 또는 실물 로봇과 연결하지 않습니다. 별도 가상환경을 활성화했다면 종료 후 해제합니다.

## 다음 학습

[이전 실습](LAB_3_4_GUIDE_KO.md) · [다음 실습](LAB_3_6_GUIDE_KO.md) · [장 목차](../README.md)
