#!/usr/bin/env python3
"""Ch10 ROS adapter: one measured-feedback FSM, 12 Float64 position commands.

Odometry is command-integrated teaching dead reckoning, NOT Gazebo ground truth.
A local all-or-none validity check precedes individual DDS publications.
"""
import json
from collections import deque
import math
import time
import numpy as np
import rclpy
from rclpy.node import Node
from rclpy.clock import Clock, ClockType
from rclpy.parameter import Parameter
from rclpy.qos import qos_profile_sensor_data
from rcl_interfaces.msg import SetParametersResult
from std_msgs.msg import Float64, String
from geometry_msgs.msg import Twist, TransformStamped
from nav_msgs.msg import Odometry
from sensor_msgs.msg import JointState
from tf2_ros import TransformBroadcaster
from my_robot_interfaces.srv import SetGait
from .controller_core import (TrotController,RobotState,LEGS,KINDS,JOINT_NAMES,
    valid_frame,valid_velocity,MAX_DT)
from .generalized_gait_planner import GAIT_LIBRARY

CMD_TIMEOUT=.5
FEEDBACK_TIMEOUT=.5
# Simulator-only independent topic arrival skew; never consume a future sample.
FEEDBACK_LEAD_NS=20_000_000
CAUSAL_FALLBACK_NS=100_000_000
CAUSAL_FALLBACK_WALL=.1
FEEDBACK_DEFER_WALL=.05

class TrotControllerNode(Node):
    def __init__(self,node_name='trot_controller',rate=100.,
                 parameter_style='fsm',motion_enabled=True,publish_odom=True,preview_seconds=0.):
        super().__init__(node_name,parameter_overrides=[Parameter('use_sim_time',value=True)])
        self.dt=1./rate
        self.motion_enabled=motion_enabled
        self.preview_seconds=preview_seconds
        self.preview_start=None
        self.preview_cancelled=False
        self.preview_cancel_reason=''
        self.ever_admitted=False
        self.controller=TrotController()
        self.alpha_key='alpha' if parameter_style=='ros2' else 'lpf_alpha'
        self.frequency_key='step_freq' if parameter_style=='ros2' else 'gait_period'
        self.declare_parameter(self.alpha_key,.1)
        self.declare_parameter(self.frequency_key,2. if parameter_style=='ros2' else .5)
        self.declare_parameter('gait_type','trot')
        self.declare_parameter('step_height',.05)
        self.declare_parameter('locomotion_crouch',0.)
        self.declare_parameter('locomotion_x_bias',0.)
        self.declare_parameter('base_frame_id','base_footprint')
        self.declare_parameter('odom_frame_id','odom')
        self.alpha=.1
        self.base_frame_id='base_footprint'
        self.odom_frame_id='odom'
        self._apply_parameters(self._parameter_values())
        self.add_on_set_parameters_callback(self.parameters_callback)
        self.add_post_set_parameters_callback(lambda params:self._apply_parameters(self._parameter_values()))
        self.target=np.zeros(3)
        self.filtered=np.zeros(3)
        self.last_cmd_wall=None
        self.last_cmd_sim=None
        self.feedback=None
        self.feedback_wall=None
        self.feedback_stamp=None
        self.feedback_history=deque(maxlen=32)
        self.feedback_defer_since=None
        self.feedback_order_fallbacks=0
        self.feedback_order_deferrals=0
        self.feedback_detail=''
        self.last_sim=None
        self.odom=np.zeros(3)
        self.block_reason=''
        self.last_report_wall=0.
        self.joint_publishers={n:self.create_publisher(Float64,
            f'/model/my_quadruped/joint/{n}/cmd_pos',10) for n in JOINT_NAMES}
        self.joint_state_sub=self.create_subscription(JointState,'/joint_states',self.on_joint_states,qos_profile_sensor_data)
        self.cmd_sub=self.create_subscription(Twist,'/cmd_vel',self.cmd_vel_callback,10)
        self.gait_srv=self.create_service(SetGait,'set_gait',self.on_set_gait) if motion_enabled and not preview_seconds else None
        self.status_pub=self.create_publisher(String,'~/state',10)
        self.odom_pub=self.create_publisher(Odometry,'odom',10) if publish_odom else None
        self.tf_broadcaster=TransformBroadcaster(self) if publish_odom else None
        self.steady_clock=Clock(clock_type=ClockType.STEADY_TIME)
        self.timer=self.create_timer(self.dt,self.timer_callback,clock=self.steady_clock)
        self.get_logger().info(f'Ch10 simulation {rate:g}Hz; waiting for actual measured 12 joints and /clock; odom is command-integrated')

    def _parameter_values(self):
        names=(self.alpha_key,self.frequency_key,'gait_type','step_height','locomotion_crouch','locomotion_x_bias','base_frame_id','odom_frame_id','use_sim_time')
        return {n:self.get_parameter(n).value for n in names}

    def _validate_parameters(self,values):
        try:
            alpha=float(values[self.alpha_key])
            v=float(values[self.frequency_key])
            freq=v if self.frequency_key=='step_freq' else 1./v
            h=float(values['step_height'])
            crouch=float(values['locomotion_crouch'])
            x_bias=float(values['locomotion_x_bias'])
            return (math.isfinite(alpha) and 0.<alpha<=1. and math.isfinite(freq) and .5<=freq<=3.
                and values['gait_type'] in GAIT_LIBRARY and math.isfinite(h) and 0.<=h<=.08
                and math.isfinite(crouch) and 0.<=crouch<=.08
                and math.isfinite(x_bias) and 0.<=x_bias<=.15
                and values['base_frame_id']=='base_footprint' and values['odom_frame_id']=='odom'
                and values['use_sim_time'] is True)
        except (ValueError,TypeError,ZeroDivisionError):
            return False

    def parameters_callback(self,params):
        values=self._parameter_values()
        for param in params:
            if param.name in values:values[param.name]=param.value
        return SetParametersResult(successful=self._validate_parameters(values),
            reason='' if self._validate_parameters(values) else 'invalid simulation parameter or TF frame contract')

    def _apply_parameters(self,values):
        if not self._validate_parameters(values):
            raise ValueError('invalid initial parameter contract')
        self.alpha=float(values[self.alpha_key])
        f=float(values[self.frequency_key])
        freq=f if self.frequency_key=='step_freq' else 1./f
        self.controller.configure(values['gait_type'],freq,float(values['step_height']),float(values['locomotion_crouch']),float(values['locomotion_x_bias']))

    def on_set_gait(self,request,response):
        if request.gait_name not in GAIT_LIBRARY:
            response.success=False;response.message='unsupported gait'
        else:
            result=self.set_parameters([Parameter('gait_type',value=request.gait_name)])[0]
            response.success=result.successful
            response.message='accepted; apply at neutral stance (see ~/state)' if result.successful else result.reason
        return response

    def _clear_command(self):
        self.target=np.zeros(3);self.filtered=np.zeros(3)
        self.last_cmd_wall=None;self.last_cmd_sim=None
        self.controller.request_stop()

    def _cancel_preview(self,reason):
        if self.preview_seconds and not self.preview_cancelled:
            self.preview_cancelled=True
            self.preview_cancel_reason=reason
            self.get_logger().warn('preview cancelled: '+reason)

    def cmd_vel_callback(self,msg):
        # A real velocity command (including zero) cancels the bounded preview.
        self._cancel_preview('external_command')
        v=np.array([msg.linear.x,msg.linear.y,msg.angular.z])
        now=self.get_clock().now().nanoseconds
        if not self.motion_enabled or self.preview_seconds or not valid_velocity(v) or now<=0:
            self._clear_command()
            return
        self.target=v
        self.last_cmd_wall=time.monotonic()
        self.last_cmd_sim=now

    def on_joint_states(self,msg):
        if len(msg.name)!=len(msg.position) or len(set(msg.name))!=len(msg.name):
            return
        measured=dict(zip(msg.name,msg.position))
        if not all(n in measured for n in JOINT_NAMES):
            return
        frame={leg:np.array([measured[f'{leg.lower()}_{k}_joint'] for k in KINDS]) for leg in LEGS}
        if not valid_frame(frame,tolerance=.01):
            self.feedback=None
            self.feedback_history.clear()
            self.feedback_defer_since=None
            return
        self.feedback=frame
        self.feedback_wall=time.monotonic()
        self.feedback_stamp=msg.header.stamp.sec*1000000000+msg.header.stamp.nanosec
        self.feedback_history.append((self.feedback_stamp,self.feedback_wall,frame))

    def _ownership_ok(self):
        return (self.count_publishers('/joint_states')==1 and all(
            self.count_publishers(pub.topic_name)==1 for pub in self.joint_publishers.values()))

    def _report(self,wall):
        if wall-self.last_report_wall<.1:return
        self.last_report_wall=wall
        data=dict(state=self.controller.state.name,active_gait=self.controller.applied[0],
            requested_gait=self.controller.requested[0],frequency=self.controller.applied[1],
            amplitude=self.controller.amplitude,locomotion_crouch_m=self.controller.applied[3],locomotion_x_bias_m_s=self.controller.applied[4],block=self.block_reason,
            fault=self.controller.fault_reason,command_fresh=self.last_cmd_wall is not None,
            preview_cancelled=self.preview_cancelled,preview_cancel_reason=self.preview_cancel_reason,
            preview_start_sim_ns=self.preview_start,admitted=self.ever_admitted,
            feedback_detail=self.feedback_detail,feedback_order_fallbacks=self.feedback_order_fallbacks,
            feedback_order_deferrals=self.feedback_order_deferrals,
            odometry='command_integrated_not_ground_truth')
        self.status_pub.publish(String(data=json.dumps(data)))

    def timer_callback(self):
        wall=time.monotonic()
        stamp=self.get_clock().now()
        now=stamp.nanoseconds
        # Steady timer continues during paused simulation: clear stale command.
        if self.last_cmd_wall is not None and (wall-self.last_cmd_wall>CMD_TIMEOUT or
                now-self.last_cmd_sim>int(CMD_TIMEOUT*1e9) or now<self.last_cmd_sim):
            self._clear_command()
        previous=self.last_sim
        self.last_sim=now
        if previous is None or previous<=0 or now<=0:
            # Acquiring the first positive simulated clock is not a runtime jump.
            # Once admitted, a reset to zero is a discontinuity and cancels motion.
            if now<=0 and previous is not None and previous>0:
                self.feedback_history.clear();self.feedback=None;self.feedback_defer_since=None
                self._clear_command();self._cancel_preview('clock_reset')
                self.block_reason='clock_discontinuity'
            self._report(wall);return
        dt=(now-previous)/1e9
        if not 0.<dt<=MAX_DT:
            if dt<0. or dt>MAX_DT:
                self.feedback_history.clear();self.feedback=None;self.feedback_defer_since=None
                self._clear_command()
                if self.ever_admitted or dt<0.:
                    self._cancel_preview('clock_discontinuity')
                self.block_reason='clock_discontinuity'
            self._report(wall);return
        if not self._ownership_ok():
            if self.block_reason!='ownership':
                # Missing endpoints during discovery are readiness, not a conflict.
                # A genuine duplicate publisher, even before admission, cancels preview.
                duplicate=(self.count_publishers('/joint_states')>1 or any(
                    self.count_publishers(pub.topic_name)>1 for pub in self.joint_publishers.values()))
                if self.ever_admitted or duplicate:self._cancel_preview('ownership')
                self.controller.reset();self._clear_command()
            self.block_reason='ownership'
            self._report(wall);return
        frame_for_control=self.feedback
        age_ns=None if self.feedback_stamp is None else now-self.feedback_stamp
        wall_age=None if self.feedback_wall is None else wall-self.feedback_wall
        fresh=(frame_for_control is not None and wall_age is not None and 0<=wall_age<=FEEDBACK_TIMEOUT
               and age_ns is not None and 0<=age_ns<=int(FEEDBACK_TIMEOUT*1e9))
        self.feedback_detail='causal' if fresh else 'invalid_or_stale'
        if (not fresh and frame_for_control is not None and wall_age is not None
                and 0<=wall_age<=CAUSAL_FALLBACK_WALL and age_ns is not None
                and -FEEDBACK_LEAD_NS<=age_ns<0):
            # Independent /clock and JointState delivery can be reordered.
            # Prefer a recent causal valid frame; otherwise withhold ALL new
            # commands briefly until clock catches up. Neither path uses future data.
            causal=[(ts,received,frame) for ts,received,frame in self.feedback_history
                    if 0<=now-ts<=CAUSAL_FALLBACK_NS and 0<=wall-received<=CAUSAL_FALLBACK_WALL]
            if causal:
                frame_for_control=max(causal,key=lambda item:item[0])[2]
                fresh=True
                self.feedback_order_fallbacks+=1
                self.feedback_detail='causal_fallback'
            else:
                if self.feedback_defer_since is None:self.feedback_defer_since=wall
                if wall-self.feedback_defer_since<=FEEDBACK_DEFER_WALL:
                    self.feedback_order_deferrals+=1
                    self.feedback_detail='future_deferred_no_publish'
                    self._report(wall);return
        if not fresh:
            self.feedback_defer_since=None
            self.feedback_history.clear()
            if self.block_reason!='feedback':
                self.get_logger().warn(f'feedback invalid: age_ns={age_ns} wall_age_s={wall_age} frame_valid={self.feedback is not None}')
                if self.ever_admitted:self._cancel_preview('feedback_loss')
                self.controller.reset();self._clear_command()
            self.block_reason='feedback'
            self._report(wall);return
        self.feedback_defer_since=None
        self.block_reason=''
        if self.controller.state==RobotState.IDLE:
            if not self.controller.initialize(frame_for_control):
                self._report(wall);return
            self.ever_admitted=True
        active=self.last_cmd_wall is not None and (math.hypot(*self.target[:2])>.01 or abs(self.target[2])>.01)
        if active:
            self.filtered+=self.alpha*(self.target-self.filtered)
        else:self.filtered=np.zeros(3)
        if self.preview_seconds and not self.preview_cancelled:
            if self.preview_start is None and self.controller.state==RobotState.STAND:
                self.preview_start=now
            active=self.preview_start is not None and now-self.preview_start<int(self.preview_seconds*1e9)
        self.controller.set_velocity(self.filtered,active=active and self.motion_enabled)
        frame=self.controller.run_step(dt)
        if frame and valid_frame(frame):
            # Validate all 12 first; no partial invalid frame. Individual DDS sends are not atomic.
            for leg in LEGS:
                for i,kind in enumerate(KINDS):
                    self.joint_publishers[f'{leg.lower()}_{kind}_joint'].publish(Float64(data=float(frame[leg][i])))
            if self.odom_pub is not None:self.publish_odometry(stamp,dt)
        self._report(wall)

    def publish_odometry(self,stamp,dt):
        vx,vy,w=self.controller.effective_velocity()
        theta=self.odom[2]
        self.odom+=dt*np.array([vx*math.cos(theta)-vy*math.sin(theta),vx*math.sin(theta)+vy*math.cos(theta),w])
        msg=Odometry()
        msg.header.stamp=stamp.to_msg();msg.header.frame_id='odom';msg.child_frame_id='base_footprint'
        msg.pose.pose.position.x=float(self.odom[0]);msg.pose.pose.position.y=float(self.odom[1])
        msg.pose.pose.orientation.z=math.sin(self.odom[2]/2.)
        msg.pose.pose.orientation.w=math.cos(self.odom[2]/2.)
        msg.twist.twist.linear.x=float(vx);msg.twist.twist.linear.y=float(vy);msg.twist.twist.angular.z=float(w)
        # Large covariance: this is not sensor-measured odometry.
        for i in range(6):
            msg.pose.covariance[i*7]=1e3;msg.twist.covariance[i*7]=1e3
        self.odom_pub.publish(msg)
        t=TransformStamped()
        t.header=msg.header;t.child_frame_id=msg.child_frame_id
        t.transform.translation.x=msg.pose.pose.position.x
        t.transform.translation.y=msg.pose.pose.position.y
        t.transform.rotation=msg.pose.pose.orientation
        self.tf_broadcaster.sendTransform(t)

def run_node(factory,args=None):
    rclpy.init(args=args)
    node=None
    try:
        node=factory()
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        if node is not None:node.destroy_node()
        if rclpy.ok():rclpy.shutdown()

def main(args=None):run_node(TrotControllerNode,args)
if __name__=='__main__':main()
