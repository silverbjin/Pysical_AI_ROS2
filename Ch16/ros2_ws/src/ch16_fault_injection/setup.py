from setuptools import setup
name='ch16_fault_injection'
setup(name=name,version='0.1.0',packages=[name],
      data_files=[('share/ament_index/resource_index/packages',['resource/'+name]),('share/'+name,['package.xml'])],
      install_requires=['setuptools'],maintainer='Ch16 maintainers',maintainer_email='maintainer@example.invalid',
      description='Isolated simulation scan relay',license='TODO',
      entry_points={'console_scripts':['fault_injector=ch16_fault_injection.fault_injector:main']})
