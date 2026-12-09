"""Bounded simulation-only FR thigh demo; use an isolated supported model."""
import json
import math
import time
import numpy as np
import rclpy
from rclpy.node import Node
from rclpy.clock import Clock,ClockType
from rclpy.parameter import Parameter
from rclpy.qos import qos_profile_sensor_data
from std_msgs.msg import Float64,String
from sensor_msgs.msg import JointState
from .controller_core import JOINT_NAMES,JOINT_LIMITS

TARGET='fr_thigh_joint'
def topic(n):return f'/model/my_quadruped/joint/{n}/cmd_pos'
def blend(a,b,s):
    s=min(1.,max(0.,s))
    return a+(b-a)*s*s*(3.-2.*s)

class SingleLegMover(Node):
    def __init__(self):
        super().__init__('single_leg_mover',parameter_overrides=[Parameter('use_sim_time',value=True)])
        self.declare_parameter('mode','sine')
        self.mode=self.get_parameter('mode').value
        if self.mode not in ('sine','hold'):raise ValueError('mode must be sine or hold')
        self.pub=self.create_publisher(Float64,topic(TARGET),10)
        self.state_pub=self.create_publisher(String,'~/state',10)
        self.sub=self.create_subscription(JointState,'/joint_states',self.feedback,qos_profile_sensor_data)
        self.observation=None;self.wall=None;self.start=None;self.last=None;self.center=None
        self.aborted=False
        self.steady=Clock(clock_type=ClockType.STEADY_TIME)
        self.timer=self.create_timer(.01,self.tick,clock=self.steady)

    def feedback(self,msg):
        values=dict(zip(msg.name,msg.position))
        if len(msg.name)!=len(msg.position) or len(values)!=len(msg.name):return
        if all(n in values and math.isfinite(values[n]) and
               JOINT_LIMITS[i%3][0]-.01<=values[n]<=JOINT_LIMITS[i%3][1]+.01
               for i,n in enumerate(JOINT_NAMES)):
            self.observation=values[TARGET];self.wall=time.monotonic()

    def tick(self):
        now=self.get_clock().now().nanoseconds
        if now<=0 or self.observation is None or time.monotonic()-self.wall>.5:return
        if not self.get_parameter('use_sim_time').value:return
        if self.count_publishers('/joint_states')!=1 or any(
            self.count_publishers(topic(n))!=(1 if n==TARGET else 0) for n in JOINT_NAMES):
            self.aborted=True;return
        if self.aborted:return
        if self.start is None:
            self.start=now;self.center=float(np.clip(self.observation,-1.,4.))
        if self.last is not None and (now<self.last or now-self.last>100_000_000):
            self.aborted=True;return
        if self.last==now:return
        self.last=now
        t=(now-self.start)/1e9;c=self.center
        hi=min(4.,c+.20);lo=max(-1.,c-.20)
        stage='RUN'
        if self.mode=='hold':
            if t<1.:q=blend(c,hi,t);stage='RAMP1'
            elif t<2.5:q=hi;stage='HOLD1'
            elif t<3.5:q=blend(hi,lo,t-2.5);stage='RAMP2'
            elif t<5.:q=lo;stage='HOLD2'
            elif t<6.:q=blend(lo,c,t-5.);stage='RETURN'
            else:q=c;stage='DONE'
        else:
            envelope=min(1.,t/.5,max(0.,(4.-t)/.5))
            q=float(np.clip(c+.3*envelope*math.sin(2.*math.pi*t),-1.,4.))
            stage='DONE' if t>=4. else 'SINE'
        self.pub.publish(Float64(data=float(q)))
        self.state_pub.publish(String(data=json.dumps(dict(stage=stage,elapsed=t,goal=q,center=c,mode=self.mode))))

def main(args=None):
    rclpy.init(args=args);n=None
    try:
        n=SingleLegMover();rclpy.spin(n)
    except KeyboardInterrupt:pass
    finally:
        if n is not None:n.destroy_node()
        if rclpy.ok():rclpy.shutdown()
if __name__=='__main__':main()
