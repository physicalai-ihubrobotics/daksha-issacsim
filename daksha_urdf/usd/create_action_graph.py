"""Run inside NVIDIA Isaac Sim (Window > Script Editor) to create the ROS 2 Action Graph
for Daksha (/daksha_final_urdf).
"""

import omni.graph.core as og
import omni.usd

ROBOT_PRIM_PATH = "/daksha_final_urdf"
GRAPH_PATH = "/daksha_final_urdf/ActionGraph"
TOPIC_NAME = "joint_states"
CMD_VEL_TOPIC = "cmd_vel"
WHEEL_JOINTS = ["Left_wheel_joint", "Right_wheel_joint"]
WHEEL_RADIUS = 0.05
WHEEL_DISTANCE = 0.40
DOMAIN_ID = 22

GRIPPER_COUPLER_SCRIPT = '''import omni.graph.core as og
import omni.usd

def compute(db):
    try:
        raw_names = db.inputs.jointNames
        raw_pos = db.inputs.positionCommand
        if raw_names is None or raw_pos is None or len(raw_names) == 0:
            return True

        names = []
        positions = []
        wheel_joints = {"Left_wheel_joint", "Right_wheel_joint"}
        for n, p in zip(raw_names, raw_pos):
            name_str = str(n)
            if name_str in wheel_joints:
                continue
            names.append(name_str)
            positions.append(float(p))

        # Mirror right gripper: right_gripper_left_joint follows right_gripper_right_joint
        if "right_gripper_right_joint" in names:
            idx = names.index("right_gripper_right_joint")
            val = positions[idx]
            if "right_gripper_left_joint" not in names:
                names.append("right_gripper_left_joint")
                positions.append(val)
            else:
                l_idx = names.index("right_gripper_left_joint")
                positions[l_idx] = val

        # Mirror left gripper: left_gripper_right_joint follows left_gripper_left_joint
        if "left_gripper_left_joint" in names:
            idx = names.index("left_gripper_left_joint")
            val = positions[idx]
            if "left_gripper_right_joint" not in names:
                names.append("left_gripper_right_joint")
                positions.append(val)
            else:
                r_idx = names.index("left_gripper_right_joint")
                positions[r_idx] = val

        db.outputs.jointNames = names
        db.outputs.positionCommand = positions
        db.outputs.execOut = og.ExecutionAttributeState.ENABLED
        return True
    except Exception as e:
        print("[gripper_coupler] Error:", e)
        return False
'''


def _resolve_node_type(*candidates):
    for name in candidates:
        if og.get_node_type(name) is not None:
            return name
    raise RuntimeError(f"None of the OmniGraph node types are available: {candidates}")


def create_daksha_action_graph():
    stage = omni.usd.get_context().get_stage()
    if stage.GetPrimAtPath(GRAPH_PATH).IsValid():
        stage.RemovePrim(GRAPH_PATH)

    ros2_ctx_type = _resolve_node_type(
        "isaacsim.ros2.bridge.ROS2Context",
        "omni.isaac.ros2_bridge.ROS2Context",
    )
    ros2_sub_type = _resolve_node_type(
        "isaacsim.ros2.bridge.ROS2SubscribeJointState",
        "omni.isaac.ros2_bridge.ROS2SubscribeJointState",
    )
    art_ctrl_type = _resolve_node_type(
        "isaacsim.core.nodes.IsaacArticulationController",
        "omni.isaac.core_nodes.IsaacArticulationController",
    )
    ros2_twist_type = _resolve_node_type(
        "isaacsim.ros2.bridge.ROS2SubscribeTwist",
        "omni.isaac.ros2_bridge.ROS2SubscribeTwist",
    )
    diff_ctrl_type = _resolve_node_type(
        "isaacsim.robot.wheeled_robots.DifferentialController",
        "omni.isaac.wheeled_robots.DifferentialController",
    )

    keys = og.Controller.Keys
    (graph, nodes, _, _) = og.Controller.edit(
        {"graph_path": GRAPH_PATH, "evaluator_name": "execution"},
        {
            keys.CREATE_NODES: [
                ("on_playback_tick", "omni.graph.action.OnPlaybackTick"),
                ("ros2_context", ros2_ctx_type),
                ("ros2_subscribe_joint_state", ros2_sub_type),
                ("gripper_coupler", "omni.graph.scriptnode.ScriptNode"),
                ("articulation_controller", art_ctrl_type),
                ("ros2_subscribe_twist", ros2_twist_type),
                ("break_linear_vel", "omni.graph.nodes.BreakVector3"),
                ("break_angular_vel", "omni.graph.nodes.BreakVector3"),
                ("differential_controller", diff_ctrl_type),
                ("wheel_articulation_controller", art_ctrl_type),
            ],
            keys.SET_VALUES: [
                ("ros2_context.inputs:domain_id", DOMAIN_ID),
                ("ros2_context.inputs:useDomainIDEnvVar", True),
                ("ros2_subscribe_joint_state.inputs:topicName", TOPIC_NAME),
                ("gripper_coupler.inputs:usePath", False),
                ("gripper_coupler.inputs:script", GRIPPER_COUPLER_SCRIPT),
                ("articulation_controller.inputs:targetPrim", [ROBOT_PRIM_PATH]),
                ("ros2_subscribe_twist.inputs:topicName", CMD_VEL_TOPIC),
                ("differential_controller.inputs:wheelRadius", WHEEL_RADIUS),
                ("differential_controller.inputs:wheelDistance", WHEEL_DISTANCE),
                ("differential_controller.inputs:maxLinearSpeed", 2.0),
                ("differential_controller.inputs:maxAngularSpeed", 4.0),
                ("differential_controller.inputs:maxWheelSpeed", 20.0),
                ("wheel_articulation_controller.inputs:targetPrim", [ROBOT_PRIM_PATH]),
                ("wheel_articulation_controller.inputs:jointNames", WHEEL_JOINTS),
            ],
        },
    )

    script_node = og.Controller.node(f"{GRAPH_PATH}/gripper_coupler")
    og.Controller.create_attribute(
        script_node, "jointNames", og.Type(og.BaseDataType.TOKEN, array_depth=1),
        attr_port=og.AttributePortType.ATTRIBUTE_PORT_TYPE_INPUT,
    )
    og.Controller.create_attribute(
        script_node, "positionCommand", og.Type(og.BaseDataType.DOUBLE, array_depth=1),
        attr_port=og.AttributePortType.ATTRIBUTE_PORT_TYPE_INPUT,
    )
    og.Controller.create_attribute(
        script_node, "jointNames", og.Type(og.BaseDataType.TOKEN, array_depth=1),
        attr_port=og.AttributePortType.ATTRIBUTE_PORT_TYPE_OUTPUT,
    )
    og.Controller.create_attribute(
        script_node, "positionCommand", og.Type(og.BaseDataType.DOUBLE, array_depth=1),
        attr_port=og.AttributePortType.ATTRIBUTE_PORT_TYPE_OUTPUT,
    )

    og.Controller.edit(
        graph,
        {
            keys.CONNECT: [
                (f"{GRAPH_PATH}/on_playback_tick.outputs:tick", f"{GRAPH_PATH}/ros2_subscribe_joint_state.inputs:execIn"),
                (f"{GRAPH_PATH}/ros2_context.outputs:context", f"{GRAPH_PATH}/ros2_subscribe_joint_state.inputs:context"),
                (f"{GRAPH_PATH}/ros2_subscribe_joint_state.outputs:execOut", f"{GRAPH_PATH}/gripper_coupler.inputs:execIn"),
                (f"{GRAPH_PATH}/ros2_subscribe_joint_state.outputs:jointNames", f"{GRAPH_PATH}/gripper_coupler.inputs:jointNames"),
                (f"{GRAPH_PATH}/ros2_subscribe_joint_state.outputs:positionCommand", f"{GRAPH_PATH}/gripper_coupler.inputs:positionCommand"),
                (f"{GRAPH_PATH}/gripper_coupler.outputs:execOut", f"{GRAPH_PATH}/articulation_controller.inputs:execIn"),
                (f"{GRAPH_PATH}/gripper_coupler.outputs:jointNames", f"{GRAPH_PATH}/articulation_controller.inputs:jointNames"),
                (f"{GRAPH_PATH}/gripper_coupler.outputs:positionCommand", f"{GRAPH_PATH}/articulation_controller.inputs:positionCommand"),
                (f"{GRAPH_PATH}/on_playback_tick.outputs:tick", f"{GRAPH_PATH}/ros2_subscribe_twist.inputs:execIn"),
                (f"{GRAPH_PATH}/ros2_context.outputs:context", f"{GRAPH_PATH}/ros2_subscribe_twist.inputs:context"),
                (f"{GRAPH_PATH}/on_playback_tick.outputs:tick", f"{GRAPH_PATH}/differential_controller.inputs:execIn"),
                (f"{GRAPH_PATH}/on_playback_tick.outputs:deltaSeconds", f"{GRAPH_PATH}/differential_controller.inputs:dt"),
                (f"{GRAPH_PATH}/on_playback_tick.outputs:tick", f"{GRAPH_PATH}/wheel_articulation_controller.inputs:execIn"),
                (f"{GRAPH_PATH}/ros2_subscribe_twist.outputs:linearVelocity", f"{GRAPH_PATH}/break_linear_vel.inputs:tuple"),
                (f"{GRAPH_PATH}/ros2_subscribe_twist.outputs:angularVelocity", f"{GRAPH_PATH}/break_angular_vel.inputs:tuple"),
                (f"{GRAPH_PATH}/break_linear_vel.outputs:x", f"{GRAPH_PATH}/differential_controller.inputs:linearVelocity"),
                (f"{GRAPH_PATH}/break_angular_vel.outputs:z", f"{GRAPH_PATH}/differential_controller.inputs:angularVelocity"),
                (f"{GRAPH_PATH}/differential_controller.outputs:velocityCommand", f"{GRAPH_PATH}/wheel_articulation_controller.inputs:velocityCommand"),
            ],
        },
    )
    print(f"Created Action Graph at {GRAPH_PATH} for {ROBOT_PRIM_PATH} (topic: {TOPIC_NAME})")


if __name__ == "__main__":
    create_daksha_action_graph()
