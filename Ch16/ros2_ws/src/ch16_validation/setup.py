from setuptools import setup

name = 'ch16_validation'
setup(
    name=name, version='0.1.0', packages=[name],
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + name]),
        ('share/' + name, ['package.xml']),
        ('share/' + name + '/launch', ['launch/integrated_mission_v2.launch.py']),
    ],
    install_requires=['setuptools'], tests_require=['pytest'],
    zip_safe=True, maintainer='Ch16 maintainers',
    maintainer_email='maintainer@example.invalid',
    description='Read-only mock validation', license='TODO',
)
