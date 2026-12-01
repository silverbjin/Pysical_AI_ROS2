"""Observe original Ch15 watchdog, without changing its behavior or QoS."""
import json,sys,time
from pathlib import Path
import rclpy
from ch15_safety.sensor_watchdog import SensorWatchdog
class Trace(SensorWatchdog):
    def __init__(self):
        super().__init__();self.rows=[]
    def scan(self,msg):
        super().scan(msg)
        self.rows.append(dict(kind='scan',monotonic_ns=time.monotonic_ns(),stamp_ns=self.stamp,
                              age_ns=self.get_clock().now().nanoseconds-self.stamp,valid=self.valid))
    def tick(self):
        before=self.latched
        gap=None if self.last is None else time.monotonic()-self.last
        age=self.get_clock().now().nanoseconds-self.stamp
        super().tick()
        self.rows.append(dict(kind='tick',monotonic_ns=time.monotonic_ns(),stamp_ns=self.stamp,
                              age_ns=age,receipt_gap_s=gap,valid=self.valid,latched=self.latched,
                              first_latch=not before and self.latched))
rclpy.init(args=[]);n=Trace()
try:rclpy.spin(n)
except (KeyboardInterrupt,rclpy.executors.ExternalShutdownException):pass
finally:
    with Path(sys.argv[1]).open('x') as f:json.dump(n.rows,f,indent=2);f.write('\n')
    n.destroy_node();rclpy.try_shutdown()
