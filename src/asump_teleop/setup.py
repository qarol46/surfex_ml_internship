from setuptools import find_packages, setup

package_name = 'asump_teleop'

setup(
    name=package_name,
    version='0.1.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='User',
    maintainer_email='user@example.com',
    description='Keyboard teleoperation for asump robot: driving and synchronized brush control',
    license='Apache License 2.0',
    entry_points={
        'console_scripts': [
            'teleop_keyboard = asump_teleop.teleop_keyboard:main',
        ],
    },
)
