"""Actual ROS DDS regression for the Ch11 sim_odometry shutdown boundary.

Run from an installed Ch11 workspace with an isolated ROS_DOMAIN_ID.
No Gazebo, motion commands, or other processes are required.
"""
import os
import signal
import subprocess
import time
import unittest

import rclpy
from ament_index_python.packages import get_package_prefix
from nav_msgs.msg import Odometry
from rclpy.qos import qos_profile_sensor_data


class SimOdometryShutdownTest(unittest.TestCase):
    def test_shutdown_under_live_dds(self):
        rclpy.init()
        observer = rclpy.create_node('ch11_shutdown_regression_observer')
        publisher = observer.create_publisher(Odometry, '/simulation/odom', qos_profile_sensor_data)
        received = []
        observer.create_subscription(Odometry, '/odom/raw', lambda msg: received.append(msg.header.stamp.nanosec), 10)
        exe = os.path.join(get_package_prefix('my_quadruped_bot'), 'lib', 'my_quadruped_bot', 'sim_odometry')
        try:
            for sig in (signal.SIGINT, signal.SIGTERM):
                for repeat in range(3):
                    with self.subTest(signal=sig.name, repeat=repeat):
                        received.clear()
                        self.assertFalse(observer.count_publishers('/odom/raw'))
                        child = subprocess.Popen([exe], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
                        try:
                            deadline = time.monotonic() + 12
                            seq = 0
                            while len(received) < 25 and time.monotonic() < deadline:
                                self.assertIsNone(child.poll())
                                seq += 1
                                m = Odometry()
                                m.header.frame_id = 'odom'
                                m.child_frame_id = 'base_footprint'
                                m.header.stamp.sec = 1
                                m.header.stamp.nanosec = seq
                                m.pose.pose.orientation.w = 1.0
                                publisher.publish(m)
                                rclpy.spin_once(observer, timeout_sec=0.02)
                            self.assertGreaterEqual(len(received), 25)
                            child.send_signal(sig)
                            output, _ = child.communicate(timeout=8)
                            self.assertEqual(child.returncode, 0, output)
                            self.assertNotIn('Traceback', output)
                            deadline = time.monotonic() + 5
                            while observer.count_publishers('/odom/raw') and time.monotonic() < deadline:
                                rclpy.spin_once(observer, timeout_sec=0.1)
                            self.assertEqual(observer.count_publishers('/odom/raw'), 0)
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
