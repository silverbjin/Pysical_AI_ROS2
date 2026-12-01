from setuptools import setup
name = 'ch16_metrics'
setup(name=name, version='0.1.0', packages=[name],
      data_files=[('share/ament_index/resource_index/packages', ['resource/'+name]),
                  ('share/'+name, ['package.xml'])],
      install_requires=['setuptools'], zip_safe=False, tests_require=['pytest'],
      maintainer='Ch16 maintainers', maintainer_email='maintainer@example.invalid',
      description='Passive mission metrics', license='TODO',
      entry_points={'console_scripts':['metric_logger = ch16_metrics.metric_logger:main']})
