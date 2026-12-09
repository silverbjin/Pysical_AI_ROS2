"""Targeted real DDS regression: fixture sensors/policy, real ROS command publishers.

Not a new training run, physical plant integration, or WSL2 acceptance.
The controller timers are explicitly driven to isolate each protection boundary.
"""
import json
import time

import numpy as np
import pytest
import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Imu, JointState
from nav_msgs.msg import Odometry
from std_msgs.msg import Float64, String
from quadruped_rl import QuadrupedLocomotionEnv
from quadruped_rl_ros import rl_controller


class Policy:
    def __init__(self):
        self.action = np.linspace(-.20, .20, 12, dtype=np.float32)
        self.delay = 0.

    def predict(self, obs, deterministic=True):
        if self.delay:
            time.sleep(self.delay)
        return self.action.copy(), None


@pytest.mark.parametrize('backend', ['mujoco', 'gazebo'])
def test_real_dds_named_wire_hold_overrun_conflict(backend, monkeypatch):
    policy = Policy()
    monkeypatch.setattr(rl_controller, 'load_bundle', lambda *a, **kw:
        (policy, QuadrupedLocomotionEnv(), {'task': 'locomotion'}))
    rclpy.init(args=['--ros-args', '-p', 'enabled:=true',
                     '-p', 'bundle_path:=fixture', '-p', 'backend:='+backend])
    controller = probe = None
    try:
        controller = rl_controller.RLController()
        controller.timer.cancel()
        controller.watchdog.cancel()
        probe = Node('w07_wire_probe')
        names = tuple(controller.contract.joint_names)
        assert names == tuple(f'{leg}_{joint}_joint' for leg in ('fr','fl','rr','rl')
                              for joint in ('hip','thigh','calf'))
        status = []
        frames = {n: [] for n in names}
        joint_frames = []
        subscriptions = [probe.create_subscription(String, '/rl/controller_status',
                         lambda msg: status.append(json.loads(msg.data)), 10)]
        topics = {n: f'/model/my_quadruped/joint/{n}/cmd_pos' for n in names}
        if backend == 'mujoco':
            subscriptions.append(probe.create_subscription(JointState, '/rl/joint_targets',
                                 joint_frames.append, 10))
        else:
            for n in names:
                subscriptions.append(probe.create_subscription(Float64, topics[n],
                                     lambda msg, n=n: frames[n].append(msg.data), 10))
        imu_pub = probe.create_publisher(Imu, '/imu/data_raw', qos_profile_sensor_data)
        joints_pub = probe.create_publisher(JointState, '/joint_states', qos_profile_sensor_data)
        odom_pub = probe.create_publisher(Odometry, '/simulation/odom', qos_profile_sensor_data)

        def pump():
            rclpy.spin_once(controller, timeout_sec=0.)
            rclpy.spin_once(probe, timeout_sec=.005)

        def until(predicate, seconds=5.):
            end = time.monotonic() + seconds
            while not predicate():
                assert time.monotonic() < end, 'DDS witness deadline'
                pump()

        def drain(seconds=.06):
            end = time.monotonic()+seconds
            while time.monotonic()<end:
                pump()

        def counts():
            return (len(joint_frames),) if backend=='mujoco' else tuple(len(frames[n]) for n in names)

        def check_target(expected):
            if backend=='mujoco':
                assert tuple(joint_frames[-1].name)==names
                got=joint_frames[-1].position
            else:
                got=[frames[n][-1] for n in names]
            assert np.isfinite(got).all()
            np.testing.assert_allclose(got, expected, rtol=0., atol=1e-7)

        def sensors(imu_offset=0.):
            now=controller.get_clock().now()
            stamp=now.to_msg()
            if imu_offset:
                from rclpy.duration import Duration
                imu_stamp=(now-Duration(seconds=imu_offset)).to_msg()
            else:
                imu_stamp=stamp
            imu=Imu(); imu.header.stamp=imu_stamp; imu.orientation.w=1.
            joints=JointState(); joints.header.stamp=stamp
            joints.name=list(reversed(names))
            joints.position=controller.contract.nominal[::-1].tolist()
            joints.velocity=[0.]*12
            if backend=='gazebo':
                joints.name.append('fixture_extra_joint')
                joints.position.append(0.)
                joints.velocity.append(0.)
            odom=Odometry(); odom.header.stamp=stamp
            odom.child_frame_id='base_link'; odom.pose.pose.position.z=.5
            imu_pub.publish(imu); joints_pub.publish(joints); odom_pub.publish(odom)
            expected_stamp=stamp.sec+stamp.nanosec*1e-9
            expected_imu=imu_stamp.sec+imu_stamp.nanosec*1e-9
            until(lambda: all(abs(controller.core.stamps.get(n,-1)-t)<1e-6
                  for n,t in [('imu',expected_imu),('joints',expected_stamp),('velocity',expected_stamp)]),1.)
            assert not controller.faults

        def step(expected_status, publish):
            before=counts()
            before_status=len(status)
            controller.control_loop()
            until(lambda: len(status)>before_status)
            assert status[-1]['status']==expected_status, status[-1]
            if publish:
                until(lambda: all(a==b+1 for a,b in zip(counts(),before)))
            else:
                drain()
                assert counts()==before

        until(lambda: all(p.get_subscription_count()>=1 for p in (imu_pub,joints_pub,odom_pub))
              and all(x.get_publisher_count()>=1 for x in subscriptions))
        controller.last_graph_check=0.
        controller.wall_watchdog()
        drain()
        assert not controller.conflict
        sensors()
        step('arming',True)
        assert controller.armed
        nominal=controller.contract.nominal.copy()
        check_target(nominal)
        sensors()
        step('active',True)
        expected=np.clip(nominal+controller.contract.action_scale*policy.action,
                         controller.contract.joint_limits[:,0],controller.contract.joint_limits[:,1])
        assert np.max(np.abs(expected-nominal))<=.1
        check_target(expected)
        np.testing.assert_allclose(status[-1]['target'],expected,atol=1e-7)
        assert len(status[-1]['observation'])==48
        assert np.isfinite(status[-1]['observation']).all()
        inf=controller.inferences

        time.sleep(.30)
        step('Stale/future sensor or simulation clock reset',True)
        check_target(expected)
        assert controller.inferences==inf
        sensors(.15)
        step('Sensor time skew exceeds limit',True)
        check_target(expected)
        assert controller.inferences==inf
        sensors()
        policy.delay=.035
        step('inference_overrun',False)
        assert controller.overruns==1 and controller.inferences==inf
        assert status[-1]['inference_seconds']>.02
        policy.delay=0.
        topic='/rl/joint_targets' if backend=='mujoco' else topics[names[0]]
        other=probe.create_publisher(JointState if backend=='mujoco' else Float64,topic,10)
        until(lambda: len(controller.get_publishers_info_by_topic(topic))>=2)
        controller.last_graph_check=0.
        controller.wall_watchdog()
        drain()
        assert controller.conflict
        sensors()
        step('Multiple command publishers',False)
        assert controller.inferences==inf
        probe.destroy_publisher(other)
        print(json.dumps(dict(backend=backend,ordered_names=list(names),active_target=expected.tolist(),
              observed_wire=counts(),active_obs=48,stale_hold=True,skew_hold=True,
              inference_overrun_block=True,foreign_publisher_block=True,
              scope='actual DDS fixture; no simulator, training or owner model'),sort_keys=True))
    finally:
        if probe is not None: probe.destroy_node()
        if controller is not None: controller.destroy_node()
        if rclpy.ok(): rclpy.shutdown()
