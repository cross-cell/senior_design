# milk_bringup

Comprehensive robot bringup system for MILK robotics platform with integrated sensor fusion, SLAM, localization, and autonomous navigation.

## Overview

This package provides the central launch and configuration infrastructure for the MILK robot system, including:
- **Sensor Management**: GPS, LiDAR, IMU, depth camera integration
- **Sensor Fusion**: Extended Kalman Filter (EKF) for state estimation
- **Mapping**: SLAM Toolbox for simultaneous localization and mapping
- **Localization**: Adaptive Monte Carlo Localization (AMCL)
- **Navigation**: Nav2 autonomous navigation stack
- **Obstacle Detection**: Real-time obstacle detection from Kinect

## System Architecture

```
┌─────────────────────────────────────────────────┐
│         Robot Hardware Layer                    │
│  (Pioneer P3DX/P3AT, Hokuyo URG, IMU, GPS)     │
└────────────────┬────────────────────────────────┘
                 │
┌─────────────────▼─────────────────────────────────┐
│    Sensor Drivers (witmotion, ublox, urg)         │
└─────────────────┬───────────────────────────────┘
                 │
┌─────────────────▼─────────────────────────────────┐
│    Sensor Fusion (robot_localization EKF)        │
│    • Local state: [x, y, theta, vx, vy]          │
│    • Global state: [x, y, theta] (GPS-aware)     │
└─────────────────┬───────────────────────────────┘
                 │
    ┌────────────┼────────────┐
    │            │            │
    ▼            ▼            ▼
┌─────────┐  ┌──────────┐  ┌──────────┐
│  SLAM   │  │  AMCL    │  │ Obstacle │
│Toolbox  │  │          │  │Detection │
└────┬────┘  └────┬─────┘  └────┬─────┘
     │            │             │
     └────────────┼─────────────┘
                  │
              ┌───▼───────┐
              │   Nav2    │
              │ Navigation│
              └───────────┘
```

## Quick Start

### 1. Basic Sensor Bringup
```bash
# Start all sensors (P2OS driver, GPS, LiDAR, IMU)
ros2 launch milk_bringup sensors_bringup.launch.py

# In another terminal, verify sensor data
ros2 topic list
ros2 topic echo /imu
ros2 topic echo /gps/fix
ros2 topic echo /scan
```

### 2. Sensor Fusion
```bash
# Start sensor fusion (EKF local and global estimation)
ros2 launch milk_bringup sensor_fusion_enhanced.launch.py

# Monitor fused state
ros2 topic echo /odometry/local
ros2 topic echo /odometry/global
```

### 3. SLAM Mapping
```bash
# Start SLAM Toolbox for real-time mapping
ros2 launch milk_bringup slam_toolbox.launch.py

# Teleoperate robot while mapping
ros2 launch p2os_launch p2os_teleop_joy.launch.py

# View map in RViz
rviz2  # Load config: src/milk_bringup/rviz/slam.rviz
```

### 4. Localization (AMCL)
```bash
# Use existing map for localization
ros2 launch milk_bringup nav2.launch.py use_sim_time:=false

# Localization will automatically initialize particles around initial pose
```

### 5. Autonomous Navigation
```bash
# Start navigation with Nav2
ros2 launch milk_bringup nav2.launch.py use_sim_time:=false

# Send navigation goal via RViz
rviz2  # Load config: src/milk_bringup/rviz/nav2.rviz
# Use "Nav2 Goal" tool to set target pose
```

## Launch Files

### Core Launch Files

| Launch File | Purpose | Parameters |
|------------|---------|-----------|
| `sensors_bringup.launch.py` | Start all sensor drivers | `lidar_port`, `imu_port`, `gps_port` |
| `sensor_fusion.launch.py` | Run local EKF state estimation | `ekf_config` |
| `sensor_fusion_enhanced.launch.py` | Run both local and global EKF | `ekf_local_config`, `ekf_global_config` |
| `slam_toolbox.launch.py` | Start SLAM Toolbox mapping | `slam_config`, `use_sim_time` |
| `nav2.launch.py` | Full Nav2 navigation stack | `map_path`, `nav2_config`, `use_sim_time` |
| `nav2_simple.launch.py` | Simplified Nav2 setup | `map_path`, `use_sim_time` |
| `gps.launch.py` | GPS driver only | `gps_port`, `gps_baudrate` |
| `lidar_bringup.launch.py` | LiDAR driver only | `lidar_port` |
| `obstacles_kinect.launch.py` | Kinect depth camera + obstacle detection | `use_rgb`, `use_depth` |

### Supporting Launch Files

- `test_motion.launch.py` - Test robot motion control
- `p2os_teleop_joy.launch.py` - Manual joystick control (p2os_launch)

## Configuration Files

### Sensor Fusion (robot_localization)

**EKF Local** (`config/robot_localization/ekf_local.yaml`):
- Input: IMU, wheel odometry
- Output: Local odometry frame (`/odometry/local`)
- Use for: Local motion planning

**EKF Global** (`config/robot_localization/ekf_global.yaml`):
- Input: Local odometry, GPS
- Output: Global odometry frame (`/odometry/global`)
- Use for: Global localization, drift correction

**Optimized Variants** (`ekf_local_optimized.yaml`, `ekf_global_optimized.yaml`):
- Tuned for faster convergence
- Recommended for real-time operation

### SLAM Configuration

- **SLAM Toolbox** (`config/slam/slam_toolbox.yaml`)
  - Scan matcher parameters
  - Loop closure settings
  - Map resolution
  - See [SLAM_TOOLBOX_GUIDE.md](docs/SLAM_TOOLBOX_GUIDE.md) for tuning

### Navigation (Nav2)

- **Nav2 Parameters** (`config/nav2/nav2_params.yaml`)
  - Planner configuration (BT Navigator)
  - Controller configuration (DWB local planner)
  - Costmap parameters
  - Collision avoidance settings
  - See [NAV2_SETUP_GUIDE.md](docs/NAV2_SETUP_GUIDE.md) for setup

## Topic Structure

### Input Topics

| Topic | Message Type | Source | Purpose |
|-------|-------------|--------|---------|
| `/imu` | sensor_msgs/Imu | witmotion_ros2 | IMU acceleration, angular velocity |
| `/gps/fix` | sensor_msgs/NavSatFix | ublox_gps | GPS position (lat/lon) |
| `/gps/vel` | geometry_msgs/TwistWithCovariance | ublox_gps | GPS velocity |
| `/scan` | sensor_msgs/LaserScan | urg_node2 | LiDAR scans |
| `/odom` | nav_msgs/Odometry | p2os_driver | Wheel odometry |
| `/kinect/depth/points` | sensor_msgs/PointCloud2 | kinect_ros2 | Depth point cloud (optional) |

### Output Topics

| Topic | Message Type | Purpose |
|-------|-------------|---------|
| `/odometry/local` | nav_msgs/Odometry | Local state from EKF (wheel + IMU) |
| `/odometry/global` | nav_msgs/Odometry | Global state from EKF (with GPS correction) |
| `/map` | nav_msgs/OccupancyGrid | Map from SLAM |
| `/amcl_pose` | geometry_msgs/PoseWithCovarianceStamped | Localized pose from AMCL |
| `/cmd_vel` | geometry_msgs/Twist | Velocity command to robot |

## RViz Configurations

Pre-configured RViz files for different tasks:

- `rviz/slam.rviz` - SLAM mapping visualization
- `rviz/nav2.rviz` - Navigation and localization
- `rviz/sensor_fusion.rviz` - Sensor fusion data visualization

Load with: `rviz2 -d src/milk_bringup/rviz/[config].rviz`

## Troubleshooting

### Sensors Not Detected
```bash
# Check available devices
ls -la /dev/ttyUSB* /dev/ttyACM*

# Check device permissions
sudo usermod -a -G dialout $USER  # Add user to dialout group

# Test individual sensors
ros2 launch milk_bringup gps.launch.py
ros2 launch milk_bringup lidar_bringup.launch.py
```

### EKF Not Converging
- Check IMU calibration (witmotion should be level)
- Verify covariance matrices in EKF config
- Ensure wheel odometry is being published
- See [THREE_SENSOR_FUSION_GUIDE.md](docs/THREE_SENSOR_FUSION_GUIDE.md)

### SLAM Mapping Issues
- Check LiDAR scan quality: `ros2 topic echo /scan`
- Reduce movement speed for better matching
- Adjust scan matcher parameters in `slam/slam_toolbox.yaml`
- See [SLAM_TOOLBOX_GUIDE.md](docs/SLAM_TOOLBOX_GUIDE.md)

### Navigation Not Working
- Verify map is loaded: `ros2 topic echo /map`
- Check costmap inflation radius matches robot size
- Ensure initial pose is set correctly
- Test with simple local goals first
- See [NAV2_SETUP_GUIDE.md](docs/NAV2_SETUP_GUIDE.md)

## IGVC 2026 Integration

For IGVC 2026 integration with mapping, localization, and navigation:

### Mapping Phase
1. Use `slam_toolbox.launch.py` to create map
2. Teleoperate or run auto-exploration
3. Export map when environment is fully mapped

### Localization Phase
1. Place robot at known location
2. Start `nav2.launch.py` (AMCL will initialize)
3. Manually nudge robot pose if needed
4. Wait for particle filter to converge

### Navigation Phase
1. Set Nav2 goals via RViz or programmatically
2. Monitor `/cmd_vel` and actual motion
3. Adjust planner params if path quality poor
4. Use obstacle detection for dynamic obstacles

### Performance Tuning
- Reduce EKF process noise for faster response
- Increase costmap inflation for conservative paths
- Use velocity smoother for jerky motion
- Monitor CPU/memory usage: `ros2 topic hz /cmd_vel`

## Architecture Parameters

Key parameters for competition-level performance:

```yaml
# Sensor Fusion (EKF)
ekf_process_noise: 0.01          # Lower = faster response
ekf_measurement_noise_imu: 0.1   # Higher = trust wheel odom more
ekf_measurement_noise_gps: 1.0   # Higher = distrust GPS

# SLAM
scan_matcher_minimum_travel: 0.1  # Meters between scans
minimum_loop_closure_distance: 5  # Meters to attempt loop closure

# Nav2 Local Planner (DWB)
max_vel_trans: 0.5               # Max translation velocity (m/s)
max_vel_theta: 1.0               # Max rotation velocity (rad/s)
max_accel_trans: 0.2             # Max translation accel (m/s²)
```

## Future Enhancements

- [ ] Graph-SLAM for better large-scale mapping
- [ ] Multi-hypothesis tracking for dynamic objects
- [ ] Real-time semantic segmentation
- [ ] GPU-accelerated LiDAR processing
- [ ] Semantic localization using landmarks
- [ ] Path planning with terrain cost maps

## Related Packages

- **p2os_launch** - Robot driver launch files
- **witmotion_ros2** - IMU driver
- **ublox_gps** - GPS driver
- **urg_node2** - LiDAR driver
- **kinect_ros2** - Depth camera driver
- **lidar_obstacle_detection_tracking** - Obstacle detection
- **milk_perception** - Vision processing

## References

- [Nav2 Documentation](https://docs.nav2.org/)
- [SLAM Toolbox](https://github.com/StanleyInnovation/slam_toolbox)
- [robot_localization](http://docs.ros.org/en/humble/p/robot_localization/)
- [ROS2 Navigation Tutorials](https://docs.ros.org/en/humble/Tutorials/Advanced/Monitoring-System-Performance.html)

## Maintainer

MILK project team - Contact for questions or issues

## License

BSD
