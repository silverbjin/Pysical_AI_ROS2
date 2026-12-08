# W06 final scoped review

R01 actual build and rosdep PASS. Command odometry teaching demo x=.06238105263m, expired velocity zero; not ground truth. Actual mapping: IMU112, scans11 with 360 rays, stabilized6, odom33, SLAM active, map-to-base TF, 68x68 map 1705 known cells, real Gazebo/RViz GUI. Official CLI saved PGM4637 bytes plus YAML, rc0. Original service FAIL255, full exploration/reload/navigation NOT_RUN. Two observed Python termination errors corrected and focused actual lifecycle R02 rc=1; no repeated map run. Gazebo escalation RED from R01 retained, sampled graph/active empty.

R02 demo passed rc0; sim_odometry failed due to introduced nested guard indentation. R03 corrects that regression, AST parses all chapter package Python sources before build, rechecks only the sim_odometry actual installed lifecycle: rc=0. R01 Gazebo map evidence reused. All failed receipts retained.
