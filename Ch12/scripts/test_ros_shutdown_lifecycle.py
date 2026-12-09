"""Real rclpy lifecycle: duplicate signals may arrive during node destruction."""
import os
import signal

import pytest
import rclpy
from rclpy.node import Node
from quadruped_rl_ros.shutdown import run_node


@pytest.mark.parametrize('initial', [signal.SIGINT, signal.SIGTERM])
def test_repeated_shutdown_does_not_interrupt_cleanup(initial):
    events = []
    before = {s: signal.getsignal(s) for s in (signal.SIGINT, signal.SIGTERM)}

    class Probe(Node):
        def __init__(self):
            super().__init__('shutdown_probe')
            self.timer = self.create_timer(0.01, self.request)

        def request(self):
            self.timer.cancel()
            events.append('stop')
            os.kill(os.getpid(), initial)

        def destroy_node(self):
            events.append('destroy_enter')
            os.kill(os.getpid(), signal.SIGINT)
            os.kill(os.getpid(), signal.SIGTERM)
            result = super().destroy_node()
            events.append('destroy_exit')
            return result

    run_node(Probe)
    assert events == ['stop', 'destroy_enter', 'destroy_exit']
    assert not rclpy.ok()
    assert all(signal.getsignal(s) == v for s, v in before.items())


def test_construction_error_not_swallowed():
    def factory():
        raise RuntimeError('fixture constructor failure')
    with pytest.raises(RuntimeError, match='fixture constructor failure'):
        run_node(factory)
    assert not rclpy.ok()


def test_cleanup_error_not_swallowed():
    class Probe(Node):
        def __init__(self):
            super().__init__('shutdown_failure_probe')
            self.timer = self.create_timer(0.01, self.request)

        def request(self):
            self.timer.cancel()
            os.kill(os.getpid(), signal.SIGINT)

        def destroy_node(self):
            super().destroy_node()
            raise RuntimeError('fixture cleanup failure')

    with pytest.raises(RuntimeError, match='fixture cleanup failure'):
        run_node(Probe)
    assert not rclpy.ok()
