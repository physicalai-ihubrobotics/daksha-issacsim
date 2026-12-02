"""Run inside NVIDIA Isaac Sim (Window > Script Editor) to create the ROS 2 Action Graph
for Daksha (/daksha_final_urdf).
"""

import os
import omni.graph.core as og

ROBOT_PRIM_PATH = "/daksha_final_urdf"
GRAPH_PATH = "/ActionGraph"
TOPIC_NAME = "/joint_command"
SCRIPT_PATH = (
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "action_graph_script.py")
    if "__file__" in globals()
    else "/path/to/usd/action_graph_script.py"
)


def _resolve_node_type(*candidates):
    for name in candidates:
        if og.get_node_type(name) is not None:
            return name
    raise RuntimeError(f"None of the OmniGraph node types are available: {candidates}")


def create_daksha_action_graph():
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

    keys = og.Controller.Keys
    (graph, nodes, _, _) = og.Controller.edit(
        {"graph_path": GRAPH_PATH, "evaluator_name": "execution"},
        {
            keys.CREATE_NODES: [
                ("OnPlaybackTick", "omni.graph.action.OnPlaybackTick"),
                ("ROS2Context", ros2_ctx_type),
                ("ROS2SubscribeJointState", ros2_sub_type),
                ("ScriptNode", "omni.graph.scriptnode.ScriptNode"),
                ("ArticulationController", art_ctrl_type),
            ],
            keys.SET_VALUES: [
                ("ROS2SubscribeJointState.inputs:topicName", TOPIC_NAME),
                ("ScriptNode.inputs:usePath", True),
                ("ScriptNode.inputs:scriptPath", SCRIPT_PATH),
                ("ArticulationController.inputs:targetPrim", [ROBOT_PRIM_PATH]),
            ],
        },
    )

    # Add custom JointNames / PositionCommand attributes on the Script Node
    script_node = og.Controller.node(f"{GRAPH_PATH}/ScriptNode")
    og.Controller.create_attribute(
        script_node, "JointNames", og.Type(og.BaseDataType.TOKEN, array_depth=1),
        attr_port=og.AttributePortType.ATTRIBUTE_PORT_TYPE_INPUT,
    )
    og.Controller.create_attribute(
        script_node, "PositionCommand", og.Type(og.BaseDataType.DOUBLE, array_depth=1),
        attr_port=og.AttributePortType.ATTRIBUTE_PORT_TYPE_INPUT,
    )
    og.Controller.create_attribute(
        script_node, "JointNames", og.Type(og.BaseDataType.TOKEN, array_depth=1),
        attr_port=og.AttributePortType.ATTRIBUTE_PORT_TYPE_OUTPUT,
    )
    og.Controller.create_attribute(
        script_node, "PositionCommand", og.Type(og.BaseDataType.DOUBLE, array_depth=1),
        attr_port=og.AttributePortType.ATTRIBUTE_PORT_TYPE_OUTPUT,
    )

    # Wire all execution and data connections
    og.Controller.edit(
        graph,
        {
            keys.CONNECT: [
                ("OnPlaybackTick.outputs:tick", "ROS2SubscribeJointState.inputs:execIn"),
                ("ROS2Context.outputs:context", "ROS2SubscribeJointState.inputs:context"),
                ("ROS2SubscribeJointState.outputs:execOut", "ScriptNode.inputs:execIn"),
                ("ROS2SubscribeJointState.outputs:jointNames", "ScriptNode.inputs:JointNames"),
                ("ROS2SubscribeJointState.outputs:positionCommand", "ScriptNode.inputs:PositionCommand"),
                ("ScriptNode.outputs:execOut", "ArticulationController.inputs:execIn"),
                ("ScriptNode.outputs:JointNames", "ArticulationController.inputs:jointNames"),
                ("ScriptNode.outputs:PositionCommand", "ArticulationController.inputs:positionCommand"),
            ],
        },
    )
    print(f"Created Action Graph at {GRAPH_PATH} for {ROBOT_PRIM_PATH} (topic: {TOPIC_NAME})")


if __name__ == "__main__":
    create_daksha_action_graph()
