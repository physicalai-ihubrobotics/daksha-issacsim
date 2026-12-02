#!/bin/bash
set -e

source /opt/ros/jazzy/setup.bash
WS_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
[ -f "$WS_DIR/install/setup.bash" ] && source "$WS_DIR/install/setup.bash"

if [ -n "$1" ]; then
  URDF_PATH="$1"
else
  echo "Paste or type the path to your URDF file:"
  read -r URDF_PATH
  URDF_PATH="$(echo "$URDF_PATH" | xargs)"
fi

if [ ! -f "$URDF_PATH" ]; then
  echo "Error: file not found: $URDF_PATH"
  exit 1
fi

if [[ "$URDF_PATH" == *.xacro ]]; then
  echo "Processing xacro ..."
  TMP=$(mktemp --suffix=.urdf)
  python3 -c "
import xml.parsers.expat, sys
sys.argv = ['xacro', '$URDF_PATH', '-o', '$TMP']
import xacro; xacro.main()
"
  URDF_PATH="$TMP"
fi

echo "Publishing: $URDF_PATH"
PARAMS_FILE=$(mktemp --suffix=.yaml)
# robot_state_publisher cannot receive URDF inline via --ros-args because
# the XML declaration "<?xml" confuses the ROS2 argument parser; use a params file instead.
python3 -c "
import yaml, sys
with open('$URDF_PATH') as f:
    desc = f.read()
with open('$PARAMS_FILE', 'w') as f:
    yaml.dump({'robot_state_publisher': {'ros__parameters': {'robot_description': desc}}}, f)
"
ros2 run robot_state_publisher robot_state_publisher \
  --ros-args --params-file "$PARAMS_FILE"
