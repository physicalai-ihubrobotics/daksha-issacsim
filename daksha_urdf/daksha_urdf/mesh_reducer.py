"""Reduce the triangle count (and file size) of STL meshes in daksha_urdf/meshes/<part>_meshes.

Runs once and exits:

    ros2 run daksha_urdf mesh_reducer
    ros2 run daksha_urdf mesh_reducer --ros-args -p ratio:=0.5 \
        -p meshes:="['right_link_8.stl','right_link_7.stl']"

Parameters
  meshes      STL file names inside mesh_dir (default: the four caster wheels)
  ratio       fraction of triangles to keep, 0 < ratio < 1 (default 0.25)
  mesh_dir    folder with the STLs (default: the source folder
              src/daksha_urdf/meshes/base_meshes, where the caster wheels are)
  backup_dir  where originals are copied once (default: src/daksha_urdf/mesh_originals
              with the default mesh_dir, else <mesh_dir>/../mesh_originals)

Each original is copied to backup_dir the first time, and every run reduces from that
backup. Running it again with another ratio does not reduce an already reduced mesh.
File names do not change, so the URDF/xacro need no edits. Rebuild daksha_urdf afterwards
so the installed copies are updated.

Uses MeshLab's quadric edge collapse (pymeshlab), after removing duplicate and zero-area
faces. Needs: pip install pymeshlab
"""

import os
import shutil

import rclpy
from rclpy.node import Node

DEFAULT_MESHES = [
    'FR_C_wheel.stl',
    'FL_C_wheel.stl',
    'BR_C_wheel.stl',
    'BL_C_wheel.stl',
]


def package_src_dir():
    """Find src/daksha_urdf from the installed package location."""
    try:
        from ament_index_python.packages import get_package_share_directory
        share = get_package_share_directory('daksha_urdf')
        # <ws>/install/daksha_urdf/share/daksha_urdf -> <ws>
        ws = os.path.abspath(os.path.join(share, '..', '..', '..', '..'))
        src = os.path.join(ws, 'src', 'daksha_urdf')
        if os.path.isdir(src):
            return src
    except Exception:
        pass
    here = os.path.dirname(os.path.abspath(__file__))
    return os.path.abspath(os.path.join(here, '..'))


def default_mesh_dir():
    """src/daksha_urdf/meshes/base_meshes (the default meshes are the caster wheels)."""
    return os.path.join(package_src_dir(), 'meshes', 'base_meshes')


def mb(path):
    return os.path.getsize(path) / (1024 * 1024)


class MeshReducer(Node):

    def __init__(self):
        super().__init__('mesh_reducer')
        self.declare_parameter('meshes', DEFAULT_MESHES)
        self.declare_parameter('ratio', 0.25)
        self.declare_parameter('mesh_dir', '')
        self.declare_parameter('backup_dir', '')

    def run(self):
        try:
            import pymeshlab
        except ImportError as e:
            self.get_logger().error(f'{e}. Install with: pip install pymeshlab')
            return False

        meshes = list(self.get_parameter('meshes').value)
        ratio = float(self.get_parameter('ratio').value)
        mesh_dir = self.get_parameter('mesh_dir').value
        backup_dir = self.get_parameter('backup_dir').value
        if not mesh_dir:
            mesh_dir = default_mesh_dir()
            backup_dir = backup_dir or os.path.join(package_src_dir(), 'mesh_originals')
        backup_dir = backup_dir or os.path.join(os.path.dirname(mesh_dir), 'mesh_originals')

        if not 0.0 < ratio < 1.0:
            self.get_logger().error(f'ratio must be between 0 and 1, got {ratio}')
            return False
        if not os.path.isdir(mesh_dir):
            self.get_logger().error(f'mesh_dir not found: {mesh_dir}')
            return False
        os.makedirs(backup_dir, exist_ok=True)
        self.get_logger().info(
            f'mesh_dir={mesh_dir} backup_dir={backup_dir} keep {ratio:.0%} of triangles')

        ok = True
        for name in meshes:
            target = os.path.join(mesh_dir, name)
            original = os.path.join(backup_dir, name)
            if not os.path.exists(original):
                if not os.path.exists(target):
                    self.get_logger().error(f'{name}: not found in {mesh_dir}')
                    ok = False
                    continue
                shutil.copy2(target, original)

            ms = pymeshlab.MeshSet()
            ms.load_new_mesh(original)
            ms.meshing_remove_duplicate_vertices()
            ms.meshing_remove_duplicate_faces()
            ms.meshing_remove_null_faces()
            faces_in = ms.current_mesh().face_number()
            ms.meshing_decimation_quadric_edge_collapse(
                targetfacenum=max(4, int(faces_in * ratio)),
                qualitythr=0.5,
                preserveboundary=True,
                boundaryweight=2.0,
                preservenormal=True,
                optimalplacement=True,
                planarquadric=True,
                autoclean=True)
            faces_out = ms.current_mesh().face_number()
            ms.save_current_mesh(target, binary=True)

            self.get_logger().info(
                f'{name}: {faces_in} -> {faces_out} triangles, '
                f'{mb(original):.1f} MB -> {mb(target):.1f} MB')
        return ok


def main(args=None):
    rclpy.init(args=args)
    node = MeshReducer()
    ok = node.run()
    node.destroy_node()
    rclpy.shutdown()
    raise SystemExit(0 if ok else 1)


if __name__ == '__main__':
    main()
