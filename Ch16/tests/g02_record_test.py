"""New integration only: actual launch, passive logger and recorder, explicit admission."""
import json
import os
import time
import unittest
from pathlib import Path
import rclpy
import launch_testing
import launch_testing.actions
import launch_testing.asserts
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription,ExecuteProcess,RegisterEventHandler
from launch.event_handlers import OnProcessExit
from launch.launch_description_sources import PythonLaunchDescriptionSource
from ament_index_python.packages import get_package_share_directory, get_package_prefix
from ch16_validation.observer import Observer

ROOT=Path(__file__).resolve().parents[2]
def generate_test_description():
    d=Path(os.environ['CH16_EVIDENCE_DIR'])
    cfg=json.loads((ROOT/'Ch15/config/g05_record.json').read_text())
    launch=Path(get_package_share_directory('ch16_validation'))/'launch/integrated_mission_v2.launch.py'
    exits=[]
    def on_exit(event,context):
        exits.append(dict(name=event.process_name,pid=event.pid,exit_code=event.returncode))
    record=ExecuteProcess(cmd=['ros2','bag','record','--storage','mcap',
        '--storage-config-file',str(ROOT/'Ch15/config/mcap_storage.yaml'),
        '--max-bag-size',str(cfg['split_bytes']),'--qos-profile-overrides-path',
        str(ROOT/'Ch15/config/bag_qos.yaml'),'-o',str(d/'bag'),'--topics',*cfg['required']],output='screen')
    logger_exe=Path(get_package_prefix('ch16_metrics'))/'lib/ch16_metrics/metric_logger'
    logger=ExecuteProcess(cmd=[str(logger_exe),'--run-id',d.name,
        '--source-sha',os.environ['CH15_SOURCE_SHA'],'--output',str(d)],output='screen')
    mission=IncludeLaunchDescription(PythonLaunchDescriptionSource(str(launch)),
        launch_arguments={'evidence_dir':str(d/'executor')}.items())
    return LaunchDescription([RegisterEventHandler(OnProcessExit(on_exit=on_exit)),
        record,logger,mission,launch_testing.actions.ReadyToTest()]),dict(folder=d,exits=exits,cfg=cfg)

class TestMetrics(unittest.TestCase):
    def test_capture(self,folder,cfg):
        rclpy.init()
        n=Observer()
        try:
            def linked():
                return (all(n.count_publishers(t)>0 and any(x.node_name=='rosbag2_recorder'
                        for x in n.get_subscriptions_info_by_topic(t)) for t in cfg['required'])
                        and all(any(x.node_name=='ch16_metric_logger' for x in n.get_subscriptions_info_by_topic(t))
                                for t in ('/ch15/mission_event','/ch15/mission_state')))
            n.until(lambda:linked() and n.admitted(),60)
            # Observe real owned process resources across ten seconds; no mission timing manipulation.
            end=time.monotonic()+10
            n.until(lambda:time.monotonic()>=end and linked() and n.admitted(),15)
            n.call('start')
            n.until(n.terminal_observed,180)
            self.assertEqual(n.rows['statuses'][-1]['state'],'COMPLETED')
            n.until(n.post_end_zero,4)
            (folder/'capture_topics.json').write_text(json.dumps(list(cfg['required'])))
        finally:
            n.dump(folder/'observer.json');n.destroy_node();rclpy.try_shutdown()

@launch_testing.post_shutdown_test()
class TestExit(unittest.TestCase):
    def test_clean(self,proc_info,folder,exits):
        with (folder/'post_shutdown.json').open('x') as f:json.dump(exits,f)
        self.assertEqual(len(exits),7)
        launch_testing.asserts.assertExitCodes(proc_info,allowable_exit_codes=[0])
