# Daksha — NVIDIA Isaac Sim & ROS 2 Manual Setup Guide

![Isaac Sim](https://img.shields.io/badge/NVIDIA%20Isaac%20Sim-4.x%20%7C%205.x-76B900?style=flat-square&logo=nvidia)
![OpenUSD](https://img.shields.io/badge/OpenUSD-1.0-0066CC?style=flat-square)
![ROS 2](https://img.shields.io/badge/ROS%202-Humble%20%7C%20Jazzy-22314E?style=flat-square&logo=ros)


<p align="center">
  <img src="daksha_urdf/usd/images/wmremove-transformed.png" alt="Daksha Robot in Isaac Sim" width="760"/>
</p>

---

## 1. What Is in This Folder

| File | What It Does |
| :--- | :--- |
| [`daksha_v1.usda`](daksha_urdf/usd/daksha_v1.usda) | The main robot file. Open this in Isaac Sim. |
| [`meshes.usda`](daksha_urdf/usd/meshes.usda) | All 3D visual and collision meshes used by `daksha_v1.usda`. |
| [`action_graph_script.py`](daksha_urdf/usd/action_graph_script.py) | Python script used by the **Script Node** inside the Action Graph to pass joint commands and mirror the gripper fingers. |
| [`create_action_graph.py`](daksha_urdf/usd/create_action_graph.py) | Script Editor helper to automatically create the combined Action Graph (arms/grippers + differential-drive navigation) at `/daksha_final_urdf/ActionGraph`. |

> **Important:** Keep `daksha_v1.usda` and `meshes.usda` in the **same folder** (`daksha_urdf/usd/`) so Isaac Sim can find all robot meshes.

---

## 2. Before You Start (Prerequisites)

1. **NVIDIA Isaac Sim** (`4.x` or `5.x`)
2. **ROS 2** (`Humble` or `Jazzy`)
3. **Enable the ROS 2 Bridge in Isaac Sim:**
   - Open Isaac Sim.
   - In the top menu, click **Window > Extensions**.
   - Search for `ros2.bridge` (`isaacsim.ros2.bridge` or `omni.isaac.ros2_bridge`).
   - Turn **Enabled** ON (and check **Autoload** so it stays enabled next time).

---

## 3. Load Daksha into Isaac Sim

1. In Isaac Sim, click **File > Open** and select `daksha_urdf/usd/daksha_v1.usda`.
   - In the **Stage** panel (top-right), you will see `/daksha_final_urdf`.
2. Add a floor so the robot does not fall:
   - Click **Create > Physics > Ground Plane**.
3. Click **Play** (on the left toolbar) to make sure the robot stands on the floor, then click **Stop**.

---

## 4. Build the Action Graph Manually (Step-by-Step)

### What This Action Graph Does
This Action Graph **connects ROS 2 to Daksha's physics joints in Isaac Sim** so that any ROS 2 node (MoveIt, teleoperation, or `ros2 topic pub`) publishing `sensor_msgs/msg/JointState` messages on `joint_states` moves the simulated robot in real time:

1. **On Playback Tick** — Runs the graph on every simulation frame while **Play** is active.
2. **ROS2 Context** — Connects Isaac Sim to your ROS 2 network (`Domain Id = 22` / `ROS_DOMAIN_ID`).
3. **ROS2 Subscribe Joint State** — Subscribes to `joint_states` and extracts the incoming **Joint Names** and **Position Command** arrays.
4. **Script Node (`gripper_coupler`)** — Skips empty startup messages and automatically mirrors each gripper's paired finger (`right_gripper_left_joint` follows `right_gripper_right_joint`; `left_gripper_right_joint` follows `left_gripper_left_joint`), so ROS 2 controllers only need to command one joint per gripper.
5. **Articulation Controller** — Applies the final joint targets to Daksha's physics articulation (`/daksha_final_urdf` or `/daksha`).

<p align="center">
  <img src="daksha_urdf/usd/images/action_graph.png" alt="Isaac Sim ROS 2 Action Graph" width="760"/>
</p>

### Step 1: Open the Action Graph Window
1. In the top menu, click **Window > Visual Scripting > Action Graph**.
2. Click **New Action Graph** (this creates `/ActionGraph` in your stage).

### Step 2: Add the 5 Nodes
Use the search bar on the left side of the Action Graph window to search for and drag each of these 5 nodes onto the canvas (from left to right):

1. **On Playback Tick**
2. **ROS2 Context**
3. **ROS2 Subscribe Joint State**
4. **Script Node**
5. **Articulation Controller**

### Step 3: Configure Each Node
Click a node on the canvas, then edit its settings in the **Property** panel (bottom-right):

1. **On Playback Tick**
   - No changes needed.

2. **ROS2 Context** (`isaacsim.ros2.bridge.ROS2Context`)
   - Set **Domain Id** (`inputs:domain_id`) to `22` (or your ROS 2 domain ID).
   - Check **Use Domain ID Env Var** (`inputs:useDomainIDEnvVar` = `True`) so it also respects `ROS_DOMAIN_ID`.

3. **ROS2 Subscribe Joint State** (`isaacsim.ros2.bridge.ROS2SubscribeJointState`)
   - Set **Topic Name** (`inputs:topicName`) to: `joint_states`

4. **Script Node** *(adds custom inputs/outputs and runs the gripper-coupler Python code)*
   - In the **Property** panel, click **+ Add Attribute** 4 times to create these exact ports (names are case-sensitive):
     - **Input:** Name = `jointNames`, Type = `token[]` (Token Array)
     - **Input:** Name = `positionCommand`, Type = `double[]` (Double Array)
     - **Output:** Name = `jointNames`, Type = `token[]` (Token Array)
     - **Output:** Name = `positionCommand`, Type = `double[]` (Double Array)
   - Choose **one** of these ways to add the Python code:
     - **Option A (Inline Script — Easiest):** Leave **Use Script File** unchecked and paste the code below into **Inline Script**.
     - **Option B (Script File):** Check **Use Script File** and set **Script File Path** to the full path of [`daksha_urdf/usd/action_graph_script.py`](daksha_urdf/usd/action_graph_script.py).

   **Script Node Code (`gripper_coupler`):**
   ```python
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
   ```

   **What this code does:**
   - **Guards against empty messages:** If no ROS 2 `JointState` has arrived yet (`len(raw_names) == 0`), it returns early without triggering `Articulation Controller`, preventing warnings/errors on startup.
   - **Mirrors gripper fingers automatically:** When you command `right_gripper_right_joint`, it automatically adds/updates `right_gripper_left_joint` with the same value (and likewise `left_gripper_right_joint` follows `left_gripper_left_joint`), so you only need to publish one joint per gripper.
   - **Triggers downstream execution:** Sets `db.outputs.execOut = og.ExecutionAttributeState.ENABLED` and passes the updated `jointNames` and `positionCommand` arrays to **Articulation Controller**.

5. **Articulation Controller** (`isaacsim.core.nodes.IsaacArticulationController`)
   - Next to **Target Prim** (`inputs:targetPrim`), click **Add Target** and select `/daksha_final_urdf` (or `/daksha` if you placed Daksha under `/daksha` in your stage).

### Step 4: Connect the Nodes (Draw Wires)
Drag a wire from each **output pin (right side)** to the matching **input pin (left side)**:

1. **On Playback Tick** → **ROS2 Subscribe Joint State**
   - `Tick` ➔ `Exec In`

2. **ROS2 Context** → **ROS2 Subscribe Joint State**
   - `Context` ➔ `Context`

3. **ROS2 Subscribe Joint State** → **Script Node**
   - `Exec Out` ➔ `Exec In`
   - `Joint Names` ➔ `jointNames`
   - `Position Command` ➔ `positionCommand`

4. **Script Node** → **Articulation Controller**
   - `Exec Out` ➔ `Exec In`
   - `jointNames` ➔ `Joint Names`
   - `positionCommand` ➔ `Position Command`

### Step 5: Add Navigation (`cmd_vel`) to the Same Action Graph
To drive the base in the same Action Graph alongside the arms/grippers:

1. **Add these 5 nodes** from the left **Nodes** panel:
   - **ROS2 Subscribe Twist** (`isaacsim.ros2.bridge.ROS2SubscribeTwist`) — set **Topic Name** to `cmd_vel`.
   - **Break 3-Vector** (`omni.graph.nodes.BreakVector3`) ×2 — one for linear velocity, one for angular velocity.
   - **Differential Controller** (`isaacsim.robot.wheeled_robots.DifferentialController`) — set `wheelRadius` = `0.05`, `wheelDistance` = `0.4`, `maxLinearSpeed` = `2.0`, `maxAngularSpeed` = `4.0`, `maxWheelSpeed` = `20.0`.
   - **Articulation Controller** (`wheel_articulation_controller`) — set **Target Prim** to `/daksha_final_urdf` and **Joint Names** to `["Left_wheel_joint", "Right_wheel_joint"]`.

2. **Connect the navigation nodes**:
   - `On Playback Tick` (**Tick**) ➔ `ROS2 Subscribe Twist` (**Exec In**)
   - `On Playback Tick` (**Tick**) ➔ `Differential Controller` (**Exec In**)
   - `On Playback Tick` (**Delta Seconds**) ➔ `Differential Controller` (**dt**)
   - `On Playback Tick` (**Tick**) ➔ `wheel_articulation_controller` (**Exec In**)
   - `ROS2 Context` (**Context**) ➔ `ROS2 Subscribe Twist` (**Context**)
   - `ROS2 Subscribe Twist` (**Linear Velocity**) ➔ `Break 3-Vector #1` (**Tuple**) ➔ (**X**) ➔ `Differential Controller` (**Desired Linear Velocity**)
   - `ROS2 Subscribe Twist` (**Angular Velocity**) ➔ `Break 3-Vector #2` (**Tuple**) ➔ (**Z**) ➔ `Differential Controller` (**Desired Angular Velocity**)
   - `Differential Controller` (**Velocity Command**) ➔ `wheel_articulation_controller` (**Velocity Command**)

> **Quick Option:** You can also run [`daksha_urdf/usd/create_action_graph.py`](daksha_urdf/usd/create_action_graph.py) inside **Window > Script Editor** to build this entire combined graph automatically (it filters `Left_wheel_joint` and `Right_wheel_joint` out of `/joint_states` so they are only driven by `/cmd_vel`).

<p align="center">
  <img src="daksha_urdf/usd/images/action_graph_navigation.jpg" alt="Isaac Sim ROS 2 Action Graph with Navigation" width="760"/>
</p>

### Step 6: Save Your Scene
Click **File > Save** so your Action Graph is saved with the stage.

---

## 5. Test It with ROS 2

1. Click **Play** in Isaac Sim.
2. Open a terminal, source ROS 2, and send a test command:

```bash
source /opt/ros/humble/setup.bash   # or jazzy

ros2 topic pub --once /joint_states sensor_msgs/msg/JointState "{
  name: ['right_j1', 'right_j2', 'right_gripper_right_joint'],
  position: [0.5, -0.5, 0.02]
}"
```

**What you should see:**
- Daksha's right arm moves (`right_j1` = `0.5 rad`, `right_j2` = `-0.5 rad`).
- Both right gripper fingers move together (`right_gripper_right_joint` = `0.02 m`, and the Script Node automatically sets `right_gripper_left_joint` = `0.02 m`).

3. **Test navigation (`/cmd_vel`):**

```bash
export ROS_DOMAIN_ID=22
ros2 topic pub -r 10 /cmd_vel geometry_msgs/msg/Twist "{linear: {x: 0.5}, angular: {z: 0.0}}"
```

---

## 6. Joint Names Reference

| Part | Joint Names |
| :--- | :--- |
| **Wheels** | `Right_wheel_joint`, `Left_wheel_joint` |
| **Brake** | `emergancy_brake_joint` |
| **Right Arm** | `right_j1`, `right_j2`, `right_j3`, `right_j4`, `right_j5`, `right_j6`, `right_j7` |
| **Left Arm** | `left_j1`, `left_j2`, `left_j3`, `left_j4`, `left_j5`, `left_j6`, `left_j7` |
| **Right Gripper** | `right_right_finger_j` *(mirrors to `right_left_finger_j`)* |
| **Left Gripper** | `left_left_finger_j` *(mirrors to `left_right_finger_j`)* |

---

## 7. Common Issues & Fixes

| Problem | How to Fix |
| :--- | :--- |
| **Robot has no 3D meshes** | Make sure `meshes.usda` is in the same folder as `daksha_v1.usda`. |
| **Cannot find `ROS2` nodes in Action Graph** | Enable `isaacsim.ros2.bridge` (or `omni.isaac.ros2_bridge`) in **Window > Extensions**. |
| **Robot does not move when publishing** | 1. Make sure **Play** is pressed in Isaac Sim.<br>2. Check **Articulation Controller > Target Prim** is set to `/daksha_final_urdf` (or `/daksha`).<br>3. Check `Topic Name` is `joint_states`.<br>4. Make sure `ROS_DOMAIN_ID` (e.g. `22`) matches between Isaac Sim and your terminal. |
| **Script Node shows a file error** | Use the full absolute path to `action_graph_script.py`, or paste the code into **Inline Script** instead. |
