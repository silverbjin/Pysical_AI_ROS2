"""Code 16-12: passive, receive-age status overlay. Never a detector or safety controller."""
import copy
import hashlib
import json
import os
from pathlib import Path
import re
import time
import cv2
import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile,ReliabilityPolicy,DurabilityPolicy
from rclpy.serialization import serialize_message
from sensor_msgs.msg import Image
from ch15_interfaces.msg import MissionStatus
from cv_bridge import CvBridge

SENSOR=QoSProfile(depth=1,reliability=ReliabilityPolicy.BEST_EFFORT,durability=DurabilityPolicy.VOLATILE)
STATUS=QoSProfile(depth=10,reliability=ReliabilityPolicy.RELIABLE,durability=DurabilityPolicy.TRANSIENT_LOCAL)
PERIOD_NS=200_000_000
STALE_NS=1_000_000_000
def sha(x):return hashlib.sha256(x).hexdigest()
def header(m):return [m.header.stamp.sec,m.header.stamp.nanosec,m.header.frame_id]
def image_digest(m):
    """Stable semantic digest of the complete Image message, excluding CDR padding."""
    fields=header(m)+[m.height,m.width,m.encoding,m.is_bigendian,m.step,len(m.data)]
    h=hashlib.sha256(json.dumps(fields,ensure_ascii=True,separators=(',',':')).encode('utf-8'))
    h.update(b'\x00');h.update(bytes(m.data));return h.hexdigest()

class Freshness:
    """Explicit expected session identity; unsolicited retained state cannot become FRESH."""
    def __init__(self,mission_id='',epoch=-1,profile='mock',source='MOCK'):
        self.expected=(mission_id,epoch,profile,source)
        self.latest=None
    def receive(self,m,now):
        identity=(m.mission_id,m.epoch,m.profile,m.source)
        if not self.expected[0] or self.expected[1]<0 or identity!=self.expected:
            return False
        if not re.fullmatch(r'[A-Z_]{1,32}',m.state):return False
        self.latest=(m.state,now)
        return True
    def label(self,now):
        if self.latest is None:return 'UNKNOWN','UNKNOWN',None
        state,at=self.latest;age=now-at
        if age<0:return 'UNKNOWN','UNKNOWN',None
        if age>STALE_NS:return 'STALE','STALE STATUS',age
        return 'FRESH','LAST RX: '+state,age

def render(image,label):
    """Copy BGR pixels, change only top 40 rows. No fabricated bbox."""
    if image.ndim!=3 or image.shape[2]!=3 or image.shape[0]<40 or image.shape[1]<240:
        raise ValueError('expected BGR image >= 240x40')
    out=image.copy()
    out[:40,:,:]=0
    cv2.putText(out,label,(8,26),cv2.FONT_HERSHEY_SIMPLEX,.55,(255,255,255),1,cv2.LINE_8)
    return out

class DebugVisualizer(Node):
    def __init__(self):
        super().__init__('ch16_debug_visualizer')
        self.bridge=CvBridge()
        identity=self.declare_parameter('expected_mission_id','').value
        epoch=self.declare_parameter('expected_epoch',-1).value
        profile=self.declare_parameter('expected_profile','mock').value
        source=self.declare_parameter('expected_source','MOCK').value
        if bool(identity)!=(epoch>=0):raise ValueError('expected_mission_id and expected_epoch must be set together')
        self.fresh=Freshness(identity,epoch,profile,source)
        self.trace_path=self.declare_parameter('trace_path','').value
        self.trace=[];self.status_trace=[];self.invalid_trace=[];self.last=None
        self.count=dict(input=0,published=0,throttled=0,invalid=0,status_rejected=0,status_accepted=0,trace_overflow=0,cdr_repeat_mismatch=0,cdr_after_mismatch=0)
        if self.trace_path:
            if not Path(self.trace_path).is_absolute() or Path(self.trace_path).exists():raise ValueError('new absolute trace path required')
        self.create_subscription(Image,'/camera/image_raw',self.on_image,SENSOR)
        self.create_subscription(MissionStatus,'/ch15/mission_state',self.on_status,STATUS)
        self.pub=self.create_publisher(Image,'/camera/debug_overlay',SENSOR)
    def on_status(self,m):
        at=time.monotonic_ns();ok=self.fresh.receive(m,at)
        self.count['status_accepted' if ok else 'status_rejected']+=1
        if self.trace_path:
            if len(self.status_trace)<10000:
                self.status_trace.append(dict(receive_ns=at,accepted=ok,mission_id=m.mission_id,epoch=m.epoch,profile=m.profile,source=m.source,state=m.state))
            else:self.count['trace_overflow']+=1
    def on_image(self,m):
        self.count['input']+=1
        at=time.monotonic_ns()
        if self.last is not None and at-self.last<PERIOD_NS:
            self.count['throttled']+=1;return
        try:
            if not m.header.frame_id or not 0<=m.header.stamp.nanosec<10**9:raise ValueError('invalid image header')
            raw_before=image_digest(m) if self.trace_path else None
            cdr_before=sha(serialize_message(m)) if self.trace_path else None
            if self.trace_path and cdr_before!=sha(serialize_message(m)):self.count['cdr_repeat_mismatch']+=1
            # Keep the ROS message itself immutable, even if a converter aliases a buffer.
            image=self.bridge.imgmsg_to_cv2(copy.deepcopy(m),desired_encoding='bgr8')
            at=time.monotonic_ns();kind,label,age=self.fresh.label(at)
            out=self.bridge.cv2_to_imgmsg(render(image,label),encoding='bgr8')
            out.header=copy.deepcopy(m.header)
            raw_after=image_digest(m) if self.trace_path else None
            if self.trace_path and cdr_before!=sha(serialize_message(m)):self.count['cdr_after_mismatch']+=1
            if raw_before!=raw_after:raise ValueError('semantic input mutation')
        except Exception as exc:
            self.count['invalid']+=1
            if self.trace_path and len(self.invalid_trace)<1000:
                self.invalid_trace.append(dict(header=header(m),encoding=m.encoding,width=m.width,height=m.height,step=m.step,reason=str(exc)[:200]))
            self.get_logger().error(str(exc)[:200]);return
        emitted=time.monotonic_ns();self.pub.publish(out)
        # The next publish cannot be earlier than 200 ms after this call returned.
        self.last=time.monotonic_ns();self.count['published']+=1
        if self.trace_path:
            if len(self.trace)<10000:
                self.trace.append(dict(header=header(out),input_header=header(m),input_before_sha256=raw_before,
                    input_after_sha256=raw_after,output_sha256=sha(bytes(out.data)),kind=kind,label=label,
                    status_age_ns=age,label_at_ns=at,emission_ns=emitted,publication_return_ns=self.last))
            else:self.count['trace_overflow']+=1
    def close(self):
        if self.trace_path:
            with Path(self.trace_path).open('x') as f:
                json.dump(dict(counts=self.count,frames=self.trace,status=self.status_trace,invalid=self.invalid_trace),f,indent=2);f.write('\n')

def main():
    rclpy.init();n=None
    try:
        n=DebugVisualizer();rclpy.spin(n)
    except (KeyboardInterrupt,rclpy.executors.ExternalShutdownException):pass
    finally:
        if n is not None:n.close();n.destroy_node()
        rclpy.try_shutdown()
    return 0
if __name__=='__main__':raise SystemExit(main())
