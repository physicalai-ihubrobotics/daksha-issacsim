import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration, Command, PythonExpression
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    pkg = get_package_share_directory('daksha_urdf')

    xacro_dir = os.path.join(pkg, 'xacro', 'main_xacro')
    v1_xacro = os.path.join(xacro_dir, 'daksha_ros2.xacro')
    v2_xacro = os.path.join(xacro_dir, 'v2_daksha_ros2.xacro')

    arm_type_arg = DeclareLaunchArgument(
        'arm_type',
        default_value='v1',
        choices=['v1', 'v2'],
        description='Arm version: v1 or v2',
    )

    model_arg = DeclareLaunchArgument(
        'model',
        default_value=PythonExpression([
            "'", v2_xacro, "' if '", LaunchConfiguration('arm_type'),
            "' == 'v2' else '", v1_xacro, "'",
        ]),
        description='Absolute path to robot xacro file (overrides arm_type)',
    )

    robot_description = ParameterValue(
        Command(['xacro ', LaunchConfiguration('model')]),
        value_type=str,
    )

    robot_state_publisher = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        output='screen',
        parameters=[{'robot_description': robot_description}],
    )

    base_to_body_tf = Node(
        package='tf2_ros',
        executable='static_transform_publisher',
        name='base_to_body_tf',
        arguments=['0', '0', '0.195', '0', '0', '0', 'base_link', 'body'],
        output='screen',
    )

    joint_state_publisher_gui = Node(
        package='joint_state_publisher_gui',
        executable='joint_state_publisher_gui',
    )

    rviz_config = os.path.join(pkg, 'config', 'daksha_ros2.rviz')
    rviz_args = ['-d', rviz_config] if os.path.exists(rviz_config) else []

    rviz = Node(
        package='rviz2',
        executable='rviz2',
        arguments=rviz_args,
        output='screen',
    )

    return LaunchDescription([
        arm_type_arg,
        model_arg,
        robot_state_publisher,
        base_to_body_tf,
        joint_state_publisher_gui,
        rviz,
    ])
