"""Simulation-only odometry input adapter; never subscribes to cmd_vel."""
import signal

import rclpy
from rclpy.node import Node
from rclpy.executors import SingleThreadedExecutor
from rclpy.signals import SignalHandlerOptions
from rclpy.qos import qos_profile_sensor_data
from nav_msgs.msg import Odometry

from my_quadruped_bot.odometry_observation import ObservationStream


class SimOdometry(Node):
    """Publish observations; do not synthesize motion during sensor loss."""

    def __init__(self):
        super().__init__('sim_odometry')
        self.publisher = self.create_publisher(Odometry, '/odom/raw', 10)
        self.subscription = self.create_subscription(
            Odometry, '/simulation/odom', self.on_observation, qos_profile_sensor_data)
        self.stream = ObservationStream()
        self.last_error = None
        self.get_logger().info('SIMULATION ONLY: Gazebo model observations -> /odom/raw')

    def on_observation(self, message):
        try:
            observation = self.stream.accept(message)
        except ValueError as error:
            if str(error) != self.last_error:
                self.get_logger().error(str(error))
                self.last_error = str(error)
            return
        self.last_error = None
        if observation is not None:
            self.publisher.publish(observation)


def main(args=None):
    # Same cooperative shutdown contract as Ch12 shutdown.run_node; keep Ch11
    # standalone. A signal requests stop only; never interrupt a pybind11 take.
    # Unexpected callback or cleanup failures still propagate.
    stop_requested = False

    def request_stop(signum, frame):
        nonlocal stop_requested
        stop_requested = True

    previous = {}
    node = executor = None
    initialized = False
    try:
        for sig in (signal.SIGINT, signal.SIGTERM):
            previous[sig] = signal.signal(sig, request_stop)
        rclpy.init(args=args, signal_handler_options=SignalHandlerOptions.NO)
        initialized = True
        if not stop_requested:
            node = SimOdometry()
            executor = SingleThreadedExecutor()
            executor.add_node(node)
            while not stop_requested and rclpy.ok():
                executor.spin_once(timeout_sec=0.1)
    finally:
        try:
            try:
                if executor is not None:
                    if not executor.shutdown(timeout_sec=5.0):
                        raise RuntimeError('ROS executor shutdown timed out')
            finally:
                try:
                    if node is not None:
                        node.destroy_node()
                finally:
                    if initialized and rclpy.ok():
                        rclpy.shutdown()
        finally:
            for sig, handler in previous.items():
                signal.signal(sig, handler)

if __name__ == '__main__':
    main()
