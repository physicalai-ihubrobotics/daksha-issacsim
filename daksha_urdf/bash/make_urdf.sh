#!/bin/bash
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PKG_DIR="$(dirname "$SCRIPT_DIR")"
WS_DIR="$(dirname "$(dirname "$PKG_DIR")")"
XACRO_DIR="$PKG_DIR/xacro/main_xacro"
MESHES_ABS="$PKG_DIR/meshes"

# arm_type -> source xacro
declare -A XACROS=(
    [v1]="$XACRO_DIR/daksha_ros2.xacro"
    [v2]="$XACRO_DIR/v2_daksha_ros2.xacro"
)

source /opt/ros/jazzy/setup.bash

echo "Building package ..."
cd "$WS_DIR"
colcon build --packages-select daksha_urdf 2>&1

source "$WS_DIR/install/setup.bash"

for ARM in v1 v2; do
    XACRO_FILE="${XACROS[$ARM]}"
    OUTPUT_FILE="$PKG_DIR/urdf/daksha_${ARM}.urdf"
    echo "Generating $ARM URDF from $(basename "$XACRO_FILE") ..."
    xacro "$XACRO_FILE" -o "$OUTPUT_FILE"
    sed -i "s|package://daksha_urdf/meshes/|file://$MESHES_ABS/|g" "$OUTPUT_FILE"
    check_urdf "$OUTPUT_FILE" > /dev/null
    echo "Written to $OUTPUT_FILE (mesh paths resolved to file://)"
done
