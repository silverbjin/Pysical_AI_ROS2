"""Code 16-1: include the existing mock mission, never auto-start."""
from pathlib import Path
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration

def generate_launch_description():
    upstream = Path(get_package_share_directory('ch15_mission')) / 'launch' / 'mission.launch.py'
    return LaunchDescription([
        DeclareLaunchArgument('evidence_dir'),
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(str(upstream)),
            launch_arguments={
                'profile': 'mock', 'auto_start': 'false',
                'evidence_dir': LaunchConfiguration('evidence_dir'),
            }.items(),
        ),
    ])
