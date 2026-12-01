"""Code 16-6 full-world derivation. Only prescribed x-axis noise values change."""
from pathlib import Path
import xml.etree.ElementTree as ET
from gazebo_light_control import derive as light,require,sha

ROOT=Path(__file__).resolve().parents[2]
LIGHT=ROOT/'Ch15/ros2_ws/src/ch15_simulation/worlds/fetch_carry.sdf'
IMU=ROOT/'Ch16/worlds/robot_sensors.sdf'

def imu(source,output,scale):
    source,output=Path(source),Path(output)
    require(scale in (1,10,100),'invalid IMU scale')
    require(source.resolve()!=output.resolve(),'source must remain unchanged')
    raw=source.read_bytes();root=ET.fromstring(raw)
    require(len(root.findall(".//world/plugin[@filename='gz-sim-imu-system']"))==1,'one IMU system required')
    require(not root.findall('.//include') and not root.findall('.//uri'),'external resources')
    s=root.findall(".//sensor[@name='ch16_imu'][@type='imu']")
    require(len(s)==1 and s[0].findtext('topic')=='/ch16/imu_gz','IMU contract')
    require(float(s[0].findtext('update_rate'))==100,'IMU rate')
    expected={}
    for field,base in [('angular_velocity',.0002),('linear_acceleration',.017)]:
        v=s[0].find(f'imu/{field}/x/noise/stddev')
        require(v is not None and float(v.text)==base,'baseline noise drift')
        v.text=format(base*scale,'.17g');expected[field+'_x_stddev']=float(v.text)
    with output.open('xb') as f:ET.ElementTree(root).write(f,encoding='utf-8',xml_declaration=True)
    require(source.read_bytes()==raw,'source changed')
    return dict(source_sha256=sha(raw),derived_sha256=sha(output.read_bytes()),scale=scale,
                expected=expected,unit={'angular_velocity':'rad/s','linear_acceleration':'m/s^2'})

def prepare(kind,scale,out):
    if kind=='light':return light(LIGHT,out,scale)
    if kind=='imu':return imu(IMU,out,scale)
    raise ValueError('invalid profile')
