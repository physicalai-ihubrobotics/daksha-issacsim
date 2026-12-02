import omni.graph.core as og

# (leader_joint, follower_joint, scale) matching daksha_v1.urdf / daksha_v1.usda mimic pairs
_GRIPPER_MIRROR_PAIRS = (
    ("right_right_finger_j", "right_left_finger_j", -1.0),
    ("left_left_finger_j", "left_right_finger_j", -1.0),
)


def compute(db):
    """Forward incoming JointState commands and mirror paired gripper finger joints."""
    try:
        raw_names = db.inputs.jointNames
        raw_pos = db.inputs.positionCommand
        if raw_names is None or raw_pos is None or len(raw_names) == 0:
            return True

        names = [str(x) for x in raw_names]
        positions = [float(x) for x in raw_pos]

        for leader, follower, scale in _GRIPPER_MIRROR_PAIRS:
            if leader not in names:
                continue
            mirrored = scale * positions[names.index(leader)]
            if follower in names:
                positions[names.index(follower)] = mirrored
            else:
                names.append(follower)
                positions.append(mirrored)

        db.outputs.jointNames = names
        db.outputs.positionCommand = positions
        db.outputs.execOut = og.ExecutionAttributeState.ENABLED
        return True
    except Exception as e:
        print("[gripper_coupler] Error:", e)
        return False
