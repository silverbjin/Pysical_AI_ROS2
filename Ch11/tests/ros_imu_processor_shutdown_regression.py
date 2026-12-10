"""Actual ROS DDS regression for the Ch11 imu_processor shutdown boundary.

Run from an installed Ch11 workspace with an isolated ROS_DOMAIN_ID.
No Gazebo, motion commands, or other processes are required.
"""
import math
import os
import signal
import subprocess
import time
import unittest

import rclpy
from ament_index_python.packages import get_package_prefix
from sensor_msgs.msg import Imu
from std_msgs.msg import Float32MultiArray
from rclpy.qos import qos_profile_sensor_data


class ImuProcessorShutdownTest(unittest.TestCase):
    def test_shutdown_under_live_dds(self):
        rclpy.init()
        observer = rclpy.create_node('ch11_imu_shutdown_regression_observer')
        publisher = observer.create_publisher(Imu, '/imu/data_raw', qos_profile_sensor_data)
        received = []
        observer.create_subscription(Float32MultiArray, '/imu/rpy_filtered', lambda msg: received.append(list(msg.data)), 10)
        exe = os.path.join(get_package_prefix('my_quadruped_bot'), 'lib', 'my_quadruped_bot', 'imu_processor')
        try:
            for sig in (signal.SIGINT, signal.SIGTERM):
                for repeat in range(3):
                    with self.subTest(signal=sig.name, repeat=repeat):
                        received.clear()
                        self.assertFalse(observer.count_publishers('/imu/rpy_filtered'))
                        child = subprocess.Popen([exe], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
                        try:
                            deadline = time.monotonic() + 12
                            seq = 0
                            while len(received) < 25 and time.monotonic() < deadline:
                                self.assertIsNone(child.poll())
                                seq += 1
                                m = Imu()
                                m.header.frame_id = 'imu_link'
                                m.header.stamp.sec = 1
                                m.header.stamp.nanosec = seq * 1000000
                                m.linear_acceleration.z = 9.81
                                publisher.publish(m)
                                rclpy.spin_once(observer, timeout_sec=0.02)
                            self.assertGreaterEqual(len(received), 25)
                            self.assertTrue(all(len(v) == 3 and all(math.isfinite(x) for x in v) for v in received))
                            child.send_signal(sig)
                            output, _ = child.communicate(timeout=8)
                            self.assertEqual(child.returncode, 0, output)
                            self.assertNotIn('Traceback', output)
                            deadline = time.monotonic() + 5
                            while observer.count_publishers('/imu/rpy_filtered') and time.monotonic() < deadline:
                                rclpy.spin_once(observer, timeout_sec=0.1)
                            self.assertEqual(observer.count_publishers('/imu/rpy_filtered'), 0)
                            print(f'{sig.name} repeat={repeat+1} samples={len(received)} rc={child.returncode}', flush=True)
                        finally:
                            if child.poll() is None:
                                child.terminate()
                                try:
                                    child.communicate(timeout=5)
                                except subprocess.TimeoutExpired:
                                    child.kill()
                                    child.communicate()
        finally:
            observer.destroy_node()
            rclpy.shutdown()


if __name__ == '__main__':
    unittest.main()
