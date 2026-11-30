"""Actual ROS bridge observer. Independent Gazebo model pose and numeric witnesses."""
import hashlib
import itertools
import json
import math
from pathlib import Path
import re
import subprocess
import time
import numpy as np

def require(ok,why):
    if not ok:raise RuntimeError(why)

def native_pose(name):
    p=subprocess.run(['gz','model','-m',name,'-p'],capture_output=True,text=True,timeout=8,check=True)
    pairs=re.findall(r'\[\s*([-+0-9.eE]+)[,\s]+([-+0-9.eE]+)[,\s]+([-+0-9.eE]+)\s*\]',p.stdout)
    require(len(pairs)>=2,'cannot parse actual Gazebo model pose: '+name)
    a=np.array([float(v) for v in pairs[-2]+pairs[-1]])
    require(np.isfinite(a).all(),'nonfinite model pose');return a

def rotation(r,p,y):
    cr,sr=math.cos(r),math.sin(r);cp,sp=math.cos(p),math.sin(p);cy,sy=math.cos(y),math.sin(y)
    return np.array([[cy*cp,cy*sp*sr-sy*cr,cy*sp*cr+sy*sr],
                     [sy*cp,sy*sp*sr+cy*cr,sy*sp*cr-cy*sr],[-sp,cp*sr,cp*cr]])

def gt_box(cube,cam,k):
    # Independent engine pose and pinhole projection; same 5cm cube geometry as Ch15 witness.
    rot=rotation(*cam[3:])@np.array([[0,0,1],[-1,0,0],[0,-1,0]])
    vertices=np.array(list(itertools.product([-.025,.025],repeat=3)))@rotation(*cube[3:]).T+cube[:3]
    opt=(vertices-cam[:3])@rot
    require(np.all(opt[:,2]>0),'GT behind camera')
    u=k[0]*opt[:,0]/opt[:,2]+k[2];v=k[4]*opt[:,1]/opt[:,2]+k[5]
    return [float(u.min()),float(v.min()),float(u.max()),float(v.max())]

def iou(a,b):
    inter=max(0,min(a[2],b[2])-max(a[0],b[0]))*max(0,min(a[3],b[3])-max(a[1],b[1]))
    area=(a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-inter
    require(area>0,'bad GT or detector bbox');return inter/area

def ns(m):return m.header.stamp.sec*10**9+m.header.stamp.nanosec
def write(path,obj):
    with path.open('x') as f:json.dump(obj,f,indent=2,allow_nan=False);f.write('\n')

def observe(kind,out):
    import rclpy
    from rclpy.node import Node
    from rclpy.qos import QoSProfile,ReliabilityPolicy,DurabilityPolicy
    from rosgraph_msgs.msg import Clock
    from sensor_msgs.msg import Image,CameraInfo,Imu
    q=QoSProfile(depth=50,reliability=ReliabilityPolicy.BEST_EFFORT,durability=DurabilityPolicy.VOLATILE)
    rclpy.init();n=Node('ch16_g04_observer');clock=[0];maps={k:{} for k in ('rgb','depth','info','imu')}
    rows=[];pose={}
    def add(key,m):
        stamp=ns(m)
        if stamp>0:
            maps[key][stamp]=m
            while len(maps[key])>100:maps[key].pop(next(iter(maps[key])))
    n.create_subscription(Clock,'/clock',lambda m:clock.__setitem__(0,m.clock.sec*10**9+m.clock.nanosec),q)
    if kind=='light':
        import cv2
        from cv_bridge import CvBridge
        from ch15_simulation.cube_detector import locate
        cv=CvBridge()
        for key,typ,topic in [('rgb',Image,'/camera/image_raw'),('depth',Image,'/camera/depth/image_raw'),('info',CameraInfo,'/camera/camera_info')]:
            n.create_subscription(typ,topic,lambda m,k=key:add(k,m),q)
    else:n.create_subscription(Imu,'/ch16/imu',lambda m:add('imu',m),q)
    def controls():
        require(not any(n.count_publishers(t) for t in ('/cmd_vel','/ch15/cmd_vel_in','/ch13/reuse/cmd_vel_safe')),
                'unexpected control publisher')
    try:
        end=time.monotonic()+45
        while clock[0]<2_000_000_000 and time.monotonic()<end:rclpy.spin_once(n,timeout_sec=.05)
        require(clock[0]>=2_000_000_000,'actual clock missing')
        if kind=='light':
            cube=native_pose('red_cube');cam=native_pose('rgbd_rig');pose.update(cube_before=cube.tolist(),camera_before=cam.tolist())
            require(np.linalg.norm(cube[:3]-np.array([2.,0.,.225]))<=.005,'cube reference pose')
            require(np.allclose(cam,[.6,0,.5,0,.19,0],atol=1e-4),'camera reference pose')
        else:
            ref=native_pose('imu_rig');pose['imu_before']=ref.tolist()
            require(np.allclose(ref,[0,0,1,0,0,0],atol=1e-4),'stationary reference pose')
        after=clock[0];last=after;needed=10 if kind=='light' else 200;deadline=time.monotonic()+60
        while len(rows)<needed and time.monotonic()<deadline:
            rclpy.spin_once(n,timeout_sec=.02)
            common=(set(maps['rgb'])&set(maps['depth'])&set(maps['info'])) if kind=='light' else set(maps['imu'])
            for s in sorted(x for x in common if last<x<=clock[0]):
                controls()
                if kind=='light':
                    rgb,d,info=[maps[k][s] for k in ('rgb','depth','info')]
                    require(rgb.header.frame_id==d.header.frame_id==info.header.frame_id=='camera_optical','RGBD frame mismatch')
                    image=cv.imgmsg_to_cv2(rgb,desired_encoding='bgr8')
                    depth=cv.imgmsg_to_cv2(d,desired_encoding='passthrough')
                    if d.encoding=='16UC1':depth=depth.astype(np.float32)*.001
                    elif d.encoding=='32FC1':depth=depth.astype(np.float32,copy=True)
                    else:raise ValueError('depth encoding')
                    gt=gt_box(cube,cam,info.k)
                    require(0<=gt[0]<gt[2]<=image.shape[1] and 0<=gt[1]<gt[3]<=image.shape[0],'GT bounds')
                    x0,y0,x1,y1=math.floor(gt[0]),math.floor(gt[1]),math.ceil(gt[2]),math.ceil(gt[3])
                    gray=cv2.cvtColor(image,cv2.COLOR_BGR2GRAY);roi=gray[y0:y1,x0:x1]
                    result,reason=locate(image,depth,info.k)
                    row=dict(stamp_ns=s,frame=rgb.header.frame_id,rgb_sha256=hashlib.sha256(bytes(rgb.data)).hexdigest(),
                             gray_mean=float(gray.mean()),roi_mean=float(roi.mean()),gray_p05=float(np.percentile(gray,5)),
                             gray_p95=float(np.percentile(gray,95)),gt_present=True,gt_bbox=gt,
                             valid=result is not None,reason=reason,det_bbox=result['bbox'] if result else None,
                             iou=iou(result['bbox'],gt) if result else None)
                    if not rows:require(cv2.imwrite(str(out/'first-rgb.png'),image),'RGB PNG write')
                else:
                    m=maps['imu'][s];a=m.angular_velocity;l=m.linear_acceleration;o=m.orientation
                    av=[a.x,a.y,a.z];la=[l.x,l.y,l.z];quat=[o.x,o.y,o.z,o.w]
                    require(bool(m.header.frame_id) and all(math.isfinite(v) for v in av+la+quat),'invalid IMU sample')
                    row=dict(stamp_ns=s,frame=m.header.frame_id,angular_velocity=av,linear_acceleration=la,
                             orientation=quat,reference_angular_x=0.,reference_acceleration_x=0.)
                rows.append(row);last=s
                if len(rows)==needed:break
        require(len(rows)==needed,'actual sample count '+str(len(rows)))
        controls()
        if kind=='light':
            cube2=native_pose('red_cube');cam2=native_pose('rgbd_rig');pose.update(cube_after=cube2.tolist(),camera_after=cam2.tolist())
            require(np.max(np.abs(cube2-cube))<=.001 and np.max(np.abs(cam2-cam))<=.0001,'GT moved during samples')
        else:
            ref2=native_pose('imu_rig');pose['imu_after']=ref2.tolist()
            require(np.max(np.abs(ref2-ref))<=1e-4,'IMU rig moved')
        return dict(samples=len(rows),clock_end_ns=clock[0],first_stamp_ns=rows[0]['stamp_ns'],
                    last_stamp_ns=rows[-1]['stamp_ns'],controls=0)
    finally:
        write(out/'samples.json',rows);write(out/'native_poses.json',pose)
        n.destroy_node();rclpy.try_shutdown()
