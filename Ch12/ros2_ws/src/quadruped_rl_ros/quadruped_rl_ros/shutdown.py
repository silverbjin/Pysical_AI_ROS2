"""Cooperative, idempotent SIGINT/SIGTERM shutdown for chapter 12 ROS nodes."""
import signal

import rclpy
from rclpy.executors import SingleThreadedExecutor
from rclpy.signals import SignalHandlerOptions


def run_node(node_factory, args=None):
    """The signal callback only requests stop; it never interrupts destruction.

    ROS launch can deliver a signal after the process group already received it.
    Use one owner of signal handling and a bounded executor wait. Unexpected
    construction, callback, and cleanup errors must still propagate.
    """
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
            node = node_factory()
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
