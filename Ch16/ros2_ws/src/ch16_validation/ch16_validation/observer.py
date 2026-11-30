"""DDS observer: explicit Trigger only; no Action goal or velocity publisher."""
import json
import math
import time

import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy, DurabilityPolicy
from ch15_interfaces.msg import MissionEvent, MissionStatus, ReadyState, SafetyState
from action_msgs.msg import GoalStatusArray
from geometry_msgs.msg import Twist
from std_srvs.srv import Trigger

def qos(depth, transient=False):
    return QoSProfile(depth=depth, reliability=ReliabilityPolicy.RELIABLE,
                      durability=DurabilityPolicy.TRANSIENT_LOCAL if transient else DurabilityPolicy.VOLATILE)

def stamp(msg):
    return msg.header.stamp.sec * 10**9 + msg.header.stamp.nanosec

class Observer(Node):
    """Record typed DDS observations on one monotonic receive clock."""
    def __init__(self):
        super().__init__('ch16_g01_observer')
        self.rows = {k: [] for k in ('events', 'statuses', 'ready', 'safety', 'velocity', 'action_status')}
        self.calls = []
        self.create_subscription(MissionEvent, '/ch15/mission_event', self.event, qos(100))
        self.create_subscription(MissionStatus, '/ch15/mission_state', self.status, qos(10, True))
        self.create_subscription(ReadyState, '/ch15/ready', self.ready, qos(1))
        self.create_subscription(SafetyState, '/ch15/safety_state', self.safety, qos(10, True))
        self.create_subscription(Twist, '/cmd_vel', self.velocity, qos(1))
        for endpoint in ('/navigate_to_pose', '/pick_object', '/place_object'):
            self.create_subscription(GoalStatusArray, endpoint + '/_action/status',
                                     lambda msg, e=endpoint: self.action(msg, e), qos(10, True))
        self.start_client = self.create_client(Trigger, '/ch15/start_mission')
        self.cancel_client = self.create_client(Trigger, '/ch15/cancel_mission')
        self.admission = None

    def append(self, name, **data):
        if len(self.rows[name]) >= 20000:
            raise RuntimeError('observer bounded trace overflow')
        self.rows[name].append(dict(record_ns=time.monotonic_ns(), **data))

    def event(self, m):
        self.append('events', mission_id=m.mission_id, epoch=m.epoch, source=m.source,
                    producer=m.producer, event_seq=m.event_seq, steady_ns=m.steady_ns,
                    ros_ns=stamp(m), event=m.event, request_id=m.request_id,
                    goal_uuid=m.goal_uuid, detail=json.loads(m.detail))

    def status(self, m):
        self.append('statuses', mission_id=m.mission_id, epoch=m.epoch,
                    source=m.source, profile=m.profile, state=m.state,
                    full_mission_success=m.full_mission_success, ros_ns=stamp(m))

    def ready(self, m):
        self.append('ready', epoch=m.epoch, ready=m.ready, missing=list(m.missing), ros_ns=stamp(m))

    def safety(self, m):
        self.append('safety', epoch=m.epoch, owner=m.owner, blocked=m.blocked,
                    latched=m.latched, reason=m.reason, ros_ns=stamp(m))

    def velocity(self, m):
        x = [m.linear.x, m.linear.y, m.linear.z, m.angular.x, m.angular.y, m.angular.z]
        if not all(math.isfinite(v) for v in x):
            raise ValueError('nonfinite cmd_vel')
        self.append('velocity', zero=all(abs(v) <= 1e-9 for v in x))

    def action(self, m, endpoint):
        for s in m.status_list:
            self.append('action_status', endpoint=endpoint,
                        uuid=bytes(s.goal_info.goal_id.uuid).hex(), status=int(s.status))

    def until(self, predicate, timeout):
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            rclpy.spin_once(self, timeout_sec=0.02)
            if predicate():
                return
        raise TimeoutError('observer deadline')

    def admitted(self):
        a = self.rows
        if len(a['ready']) < 3 or not a['statuses'] or not a['safety']:
            return False
        now = time.monotonic_ns()
        state, safe = a['statuses'][-1], a['safety'][-1]
        ready = a['ready'][-3:]
        if safe['latched']:
            raise RuntimeError('startup safety latch; no reset')
        good = (
            state['state'] == 'IDLE' and state['profile'] == 'mock' and
            state['source'] == 'MOCK' and state['mission_id'] and
            all(r['ready'] and r['epoch'] == state['epoch'] for r in ready) and
            0 <= now - ready[-1]['record_ns'] <= 250_000_000 and
            0 <= now - state['record_ns'] <= 300_000_000 and
            0 <= now - safe['record_ns'] <= 150_000_000 and
            safe['epoch'] == state['epoch'] and safe['owner'] == 'MOCK:ch15_command_arbiter' and
            not safe['latched'] and self.start_client.service_is_ready() and
            self.count_publishers('/cmd_vel') == 1 and
            self.count_publishers('/ch15/cmd_vel_in') == 1 and
            self.count_publishers('/ch15/stop_request') == 1 and
            self.count_publishers('/ch15/mission_event') == 1 and
            all(self.count_publishers(e+'/_action/status') == 1 for e in
                ('/navigate_to_pose','/pick_object','/place_object')) and
            not a['events']
        )
        # Pre-start mission_block is intentional; unlatched owner + fresh READY is admission.
        if good:
            self.admission = dict(ready=ready, status=state, safety=safe, observed_ns=now)
        return good

    def call(self, which):
        client = self.start_client if which == 'start' else self.cancel_client
        assert client.service_is_ready(), 'service unavailable'
        row = dict(which=which, request_ns=time.monotonic_ns())
        self.calls.append(row)
        future = client.call_async(Trigger.Request())
        self.until(future.done, 10)
        reply = future.result()
        row.update(response_ns=time.monotonic_ns(), success=bool(reply.success), message=reply.message)
        if not reply.success:
            raise RuntimeError(which + ' rejected')

    def terminal_observed(self):
        e, s = self.rows['events'], self.rows['statuses']
        return bool(e and s and e[-1]['event'] == 'END' and
                    s[-1]['state'] in ('COMPLETED', 'ABORTED') and
                    (s[-1]['mission_id'], s[-1]['epoch']) == (e[-1]['mission_id'], e[-1]['epoch']))

    def post_end_zero(self):
        if not self.terminal_observed():
            return False
        end = self.rows['events'][-1]['record_ns']
        rows = [r for r in self.rows['velocity'] if r['record_ns'] >= end]
        return (len(rows) >= 6 and all(r['zero'] for r in rows) and
                rows[-1]['record_ns']-rows[0]['record_ns'] >= 300_000_000 and
                self.rows['safety'][-1]['blocked'] and
                self.rows['safety'][-1]['record_ns'] >= end)

    def dump(self, path):
        with path.open('x', encoding='utf-8') as f:
            json.dump(dict(rows=self.rows, calls=self.calls, admission=self.admission), f)
