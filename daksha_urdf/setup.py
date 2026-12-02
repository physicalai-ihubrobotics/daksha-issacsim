from setuptools import setup
import os
from glob import glob

package_name = 'daksha_urdf'


def walk_data_files(src_dir):
    """Return data_files entries for all files under src_dir, recursively."""
    entries = []
    for dirpath, _, filenames in os.walk(src_dir):
        if filenames:
            install_path = os.path.join('share', package_name, dirpath)
            files = [os.path.join(dirpath, f) for f in filenames]
            entries.append((install_path, files))
    return entries


setup(
    name=package_name,
    version='0.0.0',
    packages=[package_name],
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (os.path.join('share', package_name, 'launch'), glob('launch/*.py')),
        (os.path.join('share', package_name, 'config'), glob('config/*')),
        (os.path.join('share', package_name, 'urdf'), glob('urdf/*')),
        *walk_data_files('meshes'),        # meshes/<part>_meshes/*.stl
        *walk_data_files('xacro'),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='author',
    maintainer_email='todo@todo.com',
    description='The ' + package_name + ' package',
    license='TODO: License declaration',
    entry_points={
        'console_scripts': [
            'mesh_reducer = daksha_urdf.mesh_reducer:main',
        ],
    },
)
