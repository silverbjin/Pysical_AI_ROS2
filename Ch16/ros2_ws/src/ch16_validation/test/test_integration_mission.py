"""Code 16-2: actual launch_testing with new isolated DDS sessions."""
import json
import os
from pathlib import Path
import unittest

import rclpy
import launch_testing
import launch_testing.actions
import launch_testing.asserts
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription, RegisterEventHandler
from launch.event_handlers import OnProcessExit
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node
from ch16_validation.observer import Observer

def generate_test_description():
    case = os.environ['CH16_G01_CASE']
    folder = Path(os.environ['CH16_EVIDENCE_DIR'])
    executor = str(folder / 'executor')
    exits = []
    def on_exit(event, context):
        exits.append(dict(name=event.process_name, pid=event.pid, exit_code=event.returncode))
    if case == 'normal':
        p = Path(get_package_share_directory('ch16_validation')) / 'launch' / 'integrated_mission_v2.launch.py'
        nodes = [IncludeLaunchDescription(PythonLaunchDescriptionSource(str(p)),
                                          launch_arguments={'evidence_dir':executor}.items())]
    elif case in ('blocked', 'cancel'):
        # Explicit negative fixtures: use the actual existing executable; no modified upstream code.
        nodes = [
            Node(package='ch15_safety', executable='readiness_monitor', output='screen'),
            Node(package='ch15_mission', executable='mission_executor', output='screen',
                 parameters=[{'auto_start':False, 'evidence_dir':executor}]),
        ]
        if case == 'cancel':
            nodes += [
                Node(package='ch15_adapters', executable='mock_servers', output='screen',
                     parameters=[{'nav_fixture_hold_s':2.0}]),
                Node(package='ch15_safety', executable='sensor_watchdog', output='screen'),
                Node(package='ch15_safety', executable='command_arbiter', output='screen',
                     parameters=[{'require_mission_authorization':True}]),
            ]
    else:
        raise ValueError('invalid test case')
    return LaunchDescription([
        RegisterEventHandler(OnProcessExit(on_exit=on_exit)),
        *nodes, launch_testing.actions.ReadyToTest(),
    ]), {'case':case, 'folder':folder, 'exits':exits}

class TestMissionOutcome(unittest.TestCase):
    def test_mission_completion(self, case, folder):
        rclpy.init()
        observer = Observer()
        try:
            if case == 'blocked':
                observer.until(lambda: len(observer.rows['ready']) >= 10 and
                               len(observer.rows['statuses']) >= 3 and
                               observer.start_client.service_is_ready(), 60)
                self.assertTrue(all(not r['ready'] for r in observer.rows['ready']))
                self.assertTrue(all(s['state']=='IDLE' for s in observer.rows['statuses']))
                self.assertFalse(observer.rows['events'])
                self.assertFalse(observer.rows['action_status'])
                self.assertFalse(observer.calls)
                return
            observer.until(observer.admitted, 60)
            observer.call('start')
            if case == 'cancel':
                observer.until(lambda: any(e['event']=='GOAL_ACCEPTED' for e in observer.rows['events']), 20)
                observer.call('cancel')
            observer.until(observer.terminal_observed, 180)
            expected = 'COMPLETED' if case == 'normal' else 'ABORTED'
            self.assertEqual(observer.rows['statuses'][-1]['state'], expected)
            self.assertFalse(observer.rows['statuses'][-1]['full_mission_success'])
            observer.until(observer.post_end_zero, 4)
        finally:
            observer.dump(folder / 'observer.json')
            observer.destroy_node()
            rclpy.try_shutdown()

@launch_testing.post_shutdown_test()
class TestShutdown(unittest.TestCase):
    def test_owned_exit(self, proc_info, case, folder, exits):
        with (folder / 'post_shutdown.json').open('x', encoding='utf-8') as f:
            json.dump(exits, f)
        self.assertEqual(len(exits), 2 if case == 'blocked' else 5)
        self.assertEqual(len({r['pid'] for r in exits}), len(exits))
        launch_testing.asserts.assertExitCodes(proc_info, allowable_exit_codes=[0])
