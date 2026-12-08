import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import (
    DeclareLaunchArgument,
    IncludeLaunchDescription,
    TimerAction,
    SetEnvironmentVariable,
    OpaqueFunction,
)
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch.conditions import IfCondition

def _gazebo_resource_path(context):
    gazebo_share = get_package_share_directory('asump_sim')
    bundled_paths = [
        os.path.join(gazebo_share, 'models'),
        gazebo_share,
    ]
    
    try:
        desc_share = get_package_share_directory('asump_description')
        bundled_paths.append(desc_share)
    except Exception:
        pass
    
    existing_paths = [p for p in os.environ.get('GZ_SIM_RESOURCE_PATH', '').split(os.pathsep) if p]
    
    all_paths = []
    seen = set()
    for path in bundled_paths + existing_paths:
        if path and path not in seen:
            all_paths.append(path)
            seen.add(path)
    
    return os.pathsep.join(all_paths)


def generate_launch_description():
    use_sim_time = LaunchConfiguration('use_sim_time', default='true')
    use_rviz_arg = LaunchConfiguration('use_rviz_arg', default='true')


    asump_sim_pkg = get_package_share_directory('asump_sim')
    asump_description_pkg = get_package_share_directory('asump_description')
    
    world_path = os.path.join(asump_sim_pkg, 'worlds', 'warehouse.sdf')
    rviz_config = os.path.join(asump_sim_pkg, 'config', 'default.rviz')
    
    rsp_launch_file = os.path.join(asump_description_pkg, 'launch', 'rsp.launch.py')

    gz_resource_path = OpaqueFunction(
        function=lambda context: [
            SetEnvironmentVariable(
                name='GZ_SIM_RESOURCE_PATH',
                value=_gazebo_resource_path(context),
            )
        ],
    )
    
    rsp = IncludeLaunchDescription(
        PythonLaunchDescriptionSource([rsp_launch_file]),
        launch_arguments={
            'use_sim_time': use_sim_time,
            'use_ros2_control': 'true'
        }.items()
    )
    
    gazebo = IncludeLaunchDescription(
        PythonLaunchDescriptionSource([
            os.path.join(
                get_package_share_directory('ros_gz_sim'),
                'launch',
                'gz_sim.launch.py'
            )
        ]),
        launch_arguments={
            'gz_args': world_path + ' -r',  # -r = auto-start
        }.items()
    )
    
    spawn_entity = Node(
        package='ros_gz_sim',
        executable='create',
        arguments=[
            '-topic', 'robot_description',
            '-name', 'asump0',
            '-x', '1.5', #'-4.5', 
            '-y', '-4.5', #'-8.5',
            '-z', '0.3',
            '-Y', '1.5708', #'-1.5708',
            '-allow_renaming', 'false'
        ],
        output='screen'
    )
    

    ros_gz_bridge = Node(
        package='ros_gz_bridge',
        executable='parameter_bridge',
        name='ros_gz_bridge',
        output='screen',
        parameters=[{
            'config_file': os.path.join(asump_sim_pkg, 'config', 'ros_gz_bridge.yaml'),
            'use_sim_time': True,
        }],
    )

    rviz_node = Node(
        package='rviz2',
        executable='rviz2',
        name='rviz2',
        output='screen',
        arguments=['-d', rviz_config],
        condition=IfCondition(use_rviz_arg),
        parameters=[{'use_sim_time': use_sim_time}],
    )

    return LaunchDescription([
        DeclareLaunchArgument('use_sim_time', default_value='true',
                              description='Использовать симулированное время'),
        DeclareLaunchArgument('use_rviz_arg', default_value='false',
                              description='Использовать RViz'),

        gz_resource_path,      
        rsp,                   
        gazebo,                
        spawn_entity,          
        ros_gz_bridge,
        rviz_node,
    ])