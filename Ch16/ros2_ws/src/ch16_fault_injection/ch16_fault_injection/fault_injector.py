"""Opt-in single-thread FIFO LaserScan delay/drop relay; no other topic modified."""
from collections import deque
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import random
import time

KEYS={'delay_ms','drop_probability','queue_limit','seed','preserve_source_stamp'}

def config(c):
    if set(c)!=KEYS:raise ValueError('config fields')
    for k,lo,hi in [('delay_ms',0,500),('drop_probability',0,1)]:
        if type(c[k]) not in (int,float) or not math.isfinite(c[k]) or not lo<=c[k]<=hi:raise ValueError(k)
    for k,lo,hi in [('queue_limit',1,100),('seed',0,2**31-1)]:
        if type(c[k]) is not int or not lo<=c[k]<=hi:raise ValueError(k)
    if c['preserve_source_stamp'] is not True:raise ValueError('source stamp preservation required')
    return dict(c)

class Queue:
    def __init__(self,c):
        self.c=config(c);self.rng=random.Random(c['seed']);self.q=deque()
        self.count=dict(received=0,forwarded=0,random_drop=0,overflow_drop=0,shutdown_drop=0)
        self.rows=[];self.max_pending=0
    def receive(self,msg,key,now):
        if len(self.rows)>=20000:raise RuntimeError('bounded receipt limit')
        self.count['received']+=1
        row=dict(seq=self.count['received'],key=key,received_ns=now,due_ns=now+round(self.c['delay_ms']*1e6))
        self.rows.append(row)
        if self.rng.random()<self.c['drop_probability']:
            row['outcome']='random_drop';self.count['random_drop']+=1
        elif len(self.q)>=self.c['queue_limit']:
            row['outcome']='overflow_drop';self.count['overflow_drop']+=1
        else:
            row['outcome']='pending';self.q.append((msg,row));self.max_pending=max(self.max_pending,len(self.q))
    def drain(self,now,publish):
        while self.q and self.q[0][1]['due_ns']<=now:
            msg,row=self.q[0]
            at=publish(msg)
            self.q.popleft();row.update(outcome='forwarded',forwarded_ns=at)
            self.count['forwarded']+=1
    def finish(self):
        while self.q:
            _,r=self.q.popleft();r['outcome']='shutdown_drop';self.count['shutdown_drop']+=1
        c=dict(self.count,pending=len(self.q))
        assert c['received']==sum(c[k] for k in ('forwarded','random_drop','overflow_drop','pending','shutdown_drop'))
        return dict(config=self.c,counts=c,max_pending=self.max_pending,rows=self.rows,rng='Python random.Random; one draw per received message')

def main():
    import rclpy
    from rclpy.node import Node
    from rclpy.qos import QoSProfile,ReliabilityPolicy,DurabilityPolicy
    from rclpy.clock import Clock,ClockType
    from rclpy.serialization import serialize_message
    from sensor_msgs.msg import LaserScan
    p=argparse.ArgumentParser();p.add_argument('--config',type=Path,required=True);p.add_argument('--receipt',type=Path,required=True);a=p.parse_args()
    if os.environ.get('CH16_ISOLATED_DDS')!='1' or not 1<=int(os.environ.get('ROS_DOMAIN_ID','0'))<=232 or os.environ.get('ROS_LOCALHOST_ONLY')!='1':
        return 2
    q=Queue(json.loads(a.config.read_text()))
    if a.receipt.exists():return 2
    rclpy.init(args=[]);n=Node('ch16_scan_relay')
    qos=QoSProfile(depth=1,reliability=ReliabilityPolicy.BEST_EFFORT,durability=DurabilityPolicy.VOLATILE)
    pub=n.create_publisher(LaserScan,'/scan',qos)
    def key(m):return dict(stamp_ns=m.header.stamp.sec*10**9+m.header.stamp.nanosec,sha256=hashlib.sha256(serialize_message(m)).hexdigest())
    def receive(m):q.receive(m,key(m),time.monotonic_ns())
    n.create_subscription(LaserScan,'/ch16/injection/scan_in',receive,qos)
    def send(m):
        at=time.monotonic_ns();pub.publish(m);return at
    n.create_timer(.005,lambda:q.drain(time.monotonic_ns(),send),clock=Clock(clock_type=ClockType.STEADY_TIME))
    try:rclpy.spin(n)
    except (KeyboardInterrupt,rclpy.executors.ExternalShutdownException):pass
    finally:
        n.destroy_node();rclpy.try_shutdown()
        with a.receipt.open('x') as f:json.dump(q.finish(),f,indent=2);f.write('\n')
    return 0

if __name__=='__main__':raise SystemExit(main())
