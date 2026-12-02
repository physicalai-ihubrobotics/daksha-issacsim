import omni.graph.core as og


def compute(db):
    try:
        raw_names = db.inputs.jointNames
        raw_pos = db.inputs.positionCommand
        if raw_names is None or raw_pos is None or len(raw_names) == 0:
            return True

        names = [str(x) for x in raw_names]
        positions = [float(x) for x in raw_pos]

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
