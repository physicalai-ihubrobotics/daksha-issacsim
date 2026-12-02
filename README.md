# Daksha — NVIDIA Isaac Sim & ROS 2 Robot Description

![NVIDIA Isaac Sim](https://img.shields.io/badge/NVIDIA%20Isaac%20Sim-4.x%20%7C%205.x-76B900?style=flat-square&logo=nvidia)
![OpenUSD](https://img.shields.io/badge/OpenUSD-1.0-0066CC?style=flat-square)
![ROS 2](https://img.shields.io/badge/ROS%202-Humble%20%7C%20Jazzy-22314E?style=flat-square&logo=ros)

Robot description, OpenUSD assets, and ROS 2 bridge configuration for **Daksha**, a dual-arm mobile manipulator designed for simulation and control in **NVIDIA Isaac Sim** and **ROS 2**.

<p align="center">
  <img src="daksha_urdf/usd/images/wmremove-transformed.png" alt="Daksha Robot in NVIDIA Isaac Sim" width="760"/>
</p>

---

## Repository Structure

| Path | Description |
| :--- | :--- |
| [`daksha_urdf/usd/`](daksha_urdf/usd/) | Isaac Sim OpenUSD scene (`daksha_v1.usda`, `meshes.usda`), ROS 2 Action Graph scripts (`create_action_graph.py`, `action_graph_script.py`), preview assets, and the [Isaac Sim Manual Setup Guide](daksha_urdf/usd/README.md). |
| [`daksha_urdf/urdf/`](daksha_urdf/urdf/) | Generated URDF descriptions (`daksha_v1.urdf`, `daksha_v2.urdf`) and modular USD export (`daksha_v1/`). |
| [`daksha_urdf/xacro/`](daksha_urdf/xacro/) | Modular Xacro definitions for base, body, head, sensors, `v1`/`v2` arms and grippers, and `ros2_control`. |
| [`daksha_urdf/meshes/`](daksha_urdf/meshes/) | STL meshes for base, body, head, sensors, and `v1`/`v2` arms and grippers. |
| [`daksha_urdf/launch/`](daksha_urdf/launch/) | ROS 2 launch files (`daksha_ros2.launch.py`, `base_only.launch.py`, `torso_only.launch.py`). |
| [`daksha_urdf/config/`](daksha_urdf/config/) | RViz2 configurations and `ros2_control` YAML files. |
| [`daksha_urdf/bash/`](daksha_urdf/bash/) | Helper shell scripts (`make_urdf.sh`, `publish_urdf.sh`) for URDF generation and publishing. |

---

## NVIDIA Isaac Sim Quick Start

### Prerequisites
- **NVIDIA Isaac Sim** (`4.x` or `5.x`)
- **ROS 2** (`Humble` or `Jazzy`)
- Enable the ROS 2 Bridge extension in Isaac Sim (**Window > Extensions** → enable `isaacsim.ros2.bridge` / `omni.isaac.ros2_bridge`).

### Setup Options

1. **Open the USD Asset:** Open [`daksha_urdf/usd/daksha_v1.usda`](daksha_urdf/usd/daksha_v1.usda) in Isaac Sim. Keep [`meshes.usda`](daksha_urdf/usd/meshes.usda) in the same directory so all visual and collision meshes resolve correctly.
2. **Configure the ROS 2 Action Graph:**
   - **Manual walkthrough (Recommended):** Follow the full step-by-step instructions and joint reference in [`daksha_urdf/usd/README.md`](daksha_urdf/usd/README.md).
   - **Automated script:** Run [`daksha_urdf/usd/create_action_graph.py`](daksha_urdf/usd/create_action_graph.py) inside Isaac Sim (**Window > Script Editor**) to build `/ActionGraph` for `/daksha_final_urdf` (subscribes to `/joint_command` and attaches [`action_graph_script.py`](daksha_urdf/usd/action_graph_script.py) for gripper finger mirroring; update `SCRIPT_PATH` in `create_action_graph.py` when running directly from Script Editor).

<p align="center">
  <img src="daksha_urdf/usd/images/action_graph.png" alt="Isaac Sim ROS 2 Action Graph" width="760"/>
</p>

---

## ROS 2 Quick Start

Place `daksha_urdf` in the `src/` directory of your ROS 2 workspace, build, and source:

```bash
colcon build --packages-select daksha_urdf
source install/setup.bash
```

Launch the full robot visualization in RViz2 (`arm_type` accepts `v1` or `v2`):

```bash
ros2 launch daksha_urdf daksha_ros2.launch.py arm_type:=v1
```

Launch individual subsystems:

```bash
ros2 launch daksha_urdf base_only.launch.py
ros2 launch daksha_urdf torso_only.launch.py
```

---

## Documentation

- **Isaac Sim USD & ROS 2 Action Graph Guide:** [`daksha_urdf/usd/README.md`](daksha_urdf/usd/README.md)
