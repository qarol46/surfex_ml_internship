import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, OpaqueFunction
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def launch_setup(context, *args, **kwargs):

    use_rear_str = LaunchConfiguration('use_rear_camera').perform(context)
    use_rear_camera = use_rear_str.lower() == 'true'

    loc_str = LaunchConfiguration('localization').perform(context)
    localization = loc_str.lower() == 'true'
    database_path = LaunchConfiguration('database_path').perform(context)

    asump_localization_dir = get_package_share_directory('asump_localization')

    rviz_config_file = os.path.join(asump_localization_dir, 'config', 'demo_robot_mapping.rviz')

    rtabmap_params_file = os.path.join(
        asump_localization_dir, 'config',
        'rtabmap_params.yaml' if use_rear_camera else 'rtabmap_params_1cam.yaml'
    )

    overrides = {
        'use_sim_time': True,
    }

    loc_overrides = {
        'use_sim_time': True,
        'Mem/IncrementalMemory': 'False',
        'Mem/InitWMWithAllNodes': 'True',
    }

    nodes = []

    rgbd_sync_front = Node(
        package='rtabmap_sync',
        executable='rgbd_sync',
        name='rgbd_sync_front',
        output='screen',
        parameters=[
            rtabmap_params_file,
            overrides,
            {'approx_sync_max_interval': 0.05},
        ],
        remappings=[
            ('rgb/image', '/face_camera/image'),
            ('depth/image', '/face_camera/depth_image'),
            ('rgb/camera_info', '/face_camera/camera_info'),
            ('rgbd_image', '/front_camera/rgbd_image'),
        ],
    )
    nodes.append(rgbd_sync_front)

    nodes.append(Node(
        package='rtabmap_util',
        executable='point_cloud_xyzrgb',
        name='point_cloud_xyzrgb_front',
        output='screen',
        parameters=[rtabmap_params_file, overrides],
        remappings=[
            ('rgb/image', '/face_camera/image'),
            ('depth/image', '/face_camera/depth_image'),
            ('rgb/camera_info', '/face_camera/camera_info'),
            ('cloud', '/front_camera/voxel_cloud'),
        ],
    ))
    nodes.append(Node(
        package='rtabmap_util',
        executable='obstacles_detection',
        name='obstacles_detection_front',
        output='screen',
        parameters=[rtabmap_params_file, overrides],
        remappings=[
            ('cloud', '/front_camera/voxel_cloud'),
            ('obstacles', '/front_camera/obstacles'),
            ('ground', '/front_camera/ground'),
        ],
    ))

    if use_rear_camera:
        nodes.append(Node(
            package='rtabmap_sync',
            executable='rgbd_sync',
            name='rgbd_sync_rear',
            output='screen',
            parameters=[
                rtabmap_params_file,
                overrides,
                {'approx_sync_max_interval': 0.05},
            ],
            remappings=[
                ('rgb/image', '/back_camera/image'),
                ('depth/image', '/back_camera/depth_image'),
                ('rgb/camera_info', '/back_camera/camera_info'),
                ('rgbd_image', '/rear_camera/rgbd_image'),
            ],
        ))
        nodes.append(Node(
            package='rtabmap_util',
            executable='point_cloud_xyzrgb',
            name='point_cloud_xyzrgb_rear',
            output='screen',
            parameters=[rtabmap_params_file, overrides],
            remappings=[
                ('rgb/image', '/back_camera/image'),
                ('depth/image', '/back_camera/depth_image'),
                ('rgb/camera_info', '/back_camera/camera_info'),
                ('cloud', '/rear_camera/voxel_cloud'),
            ],
        ))
        nodes.append(Node(
            package='rtabmap_util',
            executable='obstacles_detection',
            name='obstacles_detection_rear',
            output='screen',
            parameters=[rtabmap_params_file, overrides],
            remappings=[
                ('cloud', '/rear_camera/voxel_cloud'),
                ('obstacles', '/rear_camera/obstacles'),
                ('ground', '/rear_camera/ground'),
            ],
        ))

        nodes.append(Node(
            package='rtabmap_sync',
            executable='rgbdx_sync',
            name='rgbdx_sync',
            output='screen',
            parameters=[
                overrides,
                {
                    'rgbd_cameras': 2,
                    'approx_sync': True,
                    'sync_queue_size': 10,
                },
            ],
            remappings=[
                ('rgbd_image0', '/front_camera/rgbd_image'),
                ('rgbd_image1', '/rear_camera/rgbd_image'),
                ('rgbd_images', '/rgbd_images'),
            ],
        ))

    nodes.append(Node(
        package='asump_localization',
        executable='lidar_odometry_node',
        name='lidar_odometry_node',
        output='screen',
        parameters=[{
            'odom_frame_id': 'odom',
            'base_frame_id': 'base_footprint',
        }],
    ))

    if use_rear_camera:
        rtabmap_remappings = [('rgbd_images', '/rgbd_images')]
    else:
        rtabmap_remappings = [('rgbd_image', '/front_camera/rgbd_image')]
    rtabmap_remappings += [
        ('scan', '/scan'),
        ('odom', '/lidar_odometry'),
    ]

    rtabmap_args = [] if localization else ['-d']

    rtabmap_params = [rtabmap_params_file,
                      loc_overrides if localization else overrides,
                      {'database_path': database_path}]

    nodes.append(Node(
        package='rtabmap_slam',
        executable='rtabmap',
        output='screen',
        parameters=rtabmap_params,
        remappings=rtabmap_remappings,
        arguments=rtabmap_args,
    ))

    if localization:
        nodes.append(Node(
            package='asump_localization',
            executable='pose_initializer_node',
            name='pose_initializer',
            output='screen',
            parameters=[{
                'use_sim_time': True,
                'output_pose_topic': '/initialpose',
                'search_radius': 3.0,
                'num_particles': 3000,
                'map_from_file': True,
                'map_file': os.path.join(asump_localization_dir, 'maps', 'asump_map.yaml'),
                'auto_initialize': True,
                'auto_area': 'charger',
            }],
        ))

    nodes.append(Node(
        package='rviz2',
        executable='rviz2',
        name='rviz2',
        arguments=['-d', rviz_config_file],
    ))

    return nodes


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument(
            'use_sim_time',
            default_value='true',
            description='Use simulation clock if true'
        ),
        DeclareLaunchArgument(
            'use_rear_camera',
            default_value='true',
            description='Use rear-facing depth camera if true (2-camera SLAM)'
        ),
        DeclareLaunchArgument(
            'localization',
            default_value='false',
            description='true = localization on existing map (no -d, no new nodes)'
        ),
        DeclareLaunchArgument(
            'database_path',
            default_value=os.path.expanduser('~/.ros/rtabmap.db'),
            description='rtabmap database file (per-floor DBs for multi-floor)'
        ),
        OpaqueFunction(function=launch_setup)
    ])
