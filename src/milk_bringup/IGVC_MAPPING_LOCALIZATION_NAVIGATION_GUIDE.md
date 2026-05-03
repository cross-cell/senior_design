# IGVC 2026 Mapping/Localization/Navigation Optimization Guide

**Date**: January 27, 2026  
**Status**: Complete pre-competition optimization package

---

## 📋 What Has Been Pre-Optimized

### 1. **SLAM Configuration** ✅
**File**: `config/slam/slam_toolbox_igvc.yaml`

**IGVC-Specific Optimizations**:
- **Conservative loop closure** (prevent map corruption)
  - `loop_match_min_response_coarse: 0.95` (very strict, only high-confidence closures)
  - `loop_match_max_variance_coeff: 2.0` (stricter variance requirement)
  - `loop_match_min_chain_size: 15` (require longer consecutive good matches)

- **Outdoor course tuning**
  - `loop_search_max_linear_distance: 6.0m` (suitable for large outdoor courses)
  - `resolution: 0.05m` (matches Nav2 costmap resolution)
  - `correlation_search_space_dimension: 0.5` (precise scan matching)

- **Performance optimization**
  - `number_of_threads: 4` (multi-core processing)
  - `minimum_time_between_scans: 0.1s` (100ms between matches, real-time capable)
  - `scan_buffer_size: 10` (memory efficient)

**When to use**: Call with `mode: mapping`
```bash
ros2 launch milk_bringup igvc_full_stack.launch.py mode:=mapping
```

**Tuning for your specific course**:
- **If map has holes/gaps**: Decrease `loop_match_min_response_coarse` to 0.9
- **If false loop closures appear**: Increase to 0.97 or higher
- **If mapping is slow**: Increase `throttle_scans` to 2-3 (process every 2-3rd scan)

---

### 2. **Nav2 Planner & Controller** ✅
**File**: `config/nav2/nav2_igvc.yaml`

**IGVC-Specific Optimizations**:

#### A. **Global Planner (Dijkstra)**
- `tolerance: 0.25m` - Tight tolerance for IGVC precision
- `use_astar: true` - Fast, efficient pathfinding
- `allow_unknown: true` - Navigate through unmapped areas
- `cost_travel_multiplier: 2.0` - Prefer safer routes

#### B. **Local Controller (DWB)**
- **Speed Limits** (conservative for safety)
  - `max_vel_x: 0.4 m/s` (reduced from 0.5)
  - `max_vel_theta: 1.2 rad/s` (reduced from 1.57)
  - Why: Stability on outdoor terrain, quick reaction to obstacles

- **Trajectory Evaluation** (obstacle avoidance focus)
  - `occdist_scale: 32.0` (strong obstacle avoidance)
  - `path_distance_bias: 32.0` (follow the global path)
  - `goal_distance_bias: 24.0` (reach waypoints)

- **Look-ahead Time**
  - `sim_time: 2.0s` (2-second prediction horizon)
  - `sim_granularity: 0.025m` (fine-grained trajectory sampling)
  - `vx_samples: 20` (20 velocity options to evaluate)

- **Goal Precision**
  - `xy_goal_tolerance: 0.15m` (15cm acceptable error)
  - `theta_goal_tolerance: 0.1 rad` (~5.7°)
  - Why: IGVC points require precision delivery

#### C. **Costmap Configuration**
- **Global costmap**: 2Hz updates (sufficient for slow navigation)
- **Local costmap**: 5Hz updates (rapid obstacle detection)
- **Inflation radius**: 0.5m safety margin around obstacles
- **Max obstacle range**: 2.5m (focus on relevant obstacles)

**When to use**:
```bash
# For navigation with pre-built map
ros2 launch milk_bringup igvc_full_stack.launch.py \
  mode:=navigation \
  map_path:=/path/to/map.yaml
```

---

### 3. **Sensor Fusion (EKF Local + Global)** ✅
**Files**: 
- `config/robot_localization/ekf_local.yaml` (existing, still good)
- `config/robot_localization/ekf_global_igvc.yaml` (NEW - GPS integration)

**What's New in ekf_global_igvc.yaml**:

#### A. **Sensor Inputs**
1. **Wheel Odometry** (`/pose` at ~10 Hz)
   - Input: x, y position only
   - Drift over long distances but stable short-term
   
2. **IMU** (`/imu/data` at ~100 Hz)
   - Input: yaw angle + yaw rate
   - Keeps heading accurate
   
3. **GPS** (`/gps/fix` at 1-10 Hz) ← NEW!
   - Input: x, y global position
   - Corrects long-term drift

#### B. **Covariance Tuning** (CRITICAL for IGVC)
```yaml
# GPS accuracy assumptions (adjust based on your receiver):
pose0_pose_covariance_x: 0.25        # For RTK GPS (0.5m std dev)
pose0_pose_covariance_y: 0.25        # ← Adjust this!
```

**RTK GPS (u-blox ZED-F9P with corrections)**: Use `0.25`
**Standard GPS**: Use `2.0-4.0` (1.4-2.0m std dev)
**GPS-denied areas**: Increase to `99999.0` (essentially ignore)

#### C. **State Fusion Frequency**
- **Local EKF**: 50 Hz (wheel odometry + IMU, always on)
- **Global EKF**: 30 Hz (adds GPS correction)
- Result: `/odometry/global` topic with GPS-corrected position

**When to use**:
```bash
# Automatically runs with GPS correction
ros2 launch milk_bringup igvc_full_stack.launch.py use_gps:=true
```

**Verify GPS integration**:
```bash
# Check if GPS is being fused
ros2 topic echo /odometry/global | head -20

# Monitor GPS input
ros2 topic echo /gps/fix | head -10

# Check covariances
ros2 topic hz /odometry/global  # Should be ~30 Hz
```

---

## 🎯 Quick Decision Tree

### Scenario 1: **Before Competition (Site Mapping)**
```bash
# Step 1: Drive course with SLAM mapping
ros2 launch milk_bringup igvc_full_stack.launch.py \
  mode:=mapping \
  use_gps:=true

# Step 2: Save the map
ros2 run nav2_map_server map_saver_cli -f my_igvc_course

# Step 3: Visualize map in RViz
# Topic to watch: /map (should show complete course)
```

### Scenario 2: **Testing Navigation**
```bash
# Once you have a map, test navigation
ros2 launch milk_bringup igvc_full_stack.launch.py \
  mode:=navigation \
  map_path:=/path/to/my_igvc_course.yaml \
  use_gps:=true

# In RViz: Click "Nav2 Simple Goal" to send goal points
```

### Scenario 3: **GPS-Denied Areas (Tunnels)**
```bash
# If course has GPS-denied sections, disable GPS fusion temporarily
ros2 launch milk_bringup igvc_full_stack.launch.py \
  mode:=navigation \
  map_path:=/path/to/my_igvc_course.yaml \
  use_gps:=false

# Robot will rely on SLAM + local odometry in tunnel
```

---

## 🔧 Parameter Tuning Guide

### If Navigation is Too Slow

**Edit**: `config/nav2/nav2_igvc.yaml`

```yaml
FollowPath:
  max_vel_x: 0.5        # ← Increase from 0.4
  acc_lim_x: 2.0        # ← Increase from 1.5
  xy_goal_tolerance: 0.2   # ← Relax from 0.15
```

### If Robot Oscillates or Overshoots

```yaml
FollowPath:
  max_vel_x: 0.3        # ← Decrease from 0.4
  occdist_scale: 40.0   # ← Increase (more conservative)
  path_distance_bias: 40.0  # ← Increase
```

### If SLAM Map Has Holes or Gaps

**Edit**: `config/slam/slam_toolbox_igvc.yaml`

```yaml
loop_match_min_response_coarse: 0.90  # ← Decrease from 0.95
correlation_search_space_dimension: 0.7  # ← Increase from 0.5
```

### If SLAM Creates False Loop Closures (Map Corruption)

```yaml
loop_match_min_response_coarse: 0.97  # ← Increase from 0.95
loop_match_min_chain_size: 20         # ← Increase from 15
```

### If GPS Position Jumps Too Much

**Edit**: `config/robot_localization/ekf_global_igvc.yaml`

```yaml
pose0_pose_covariance_x: 4.0   # ← Increase from 0.25
pose0_pose_covariance_y: 4.0   # ← Increase from 0.25
# (This trusts GPS less, relies more on odometry)
```

---

## 📊 Performance Targets for IGVC

| Metric | Target | How to Check |
|--------|--------|-------------|
| **Mapping speed** | 0.3-0.5 m/s | `rostopic hz /scan` while driving |
| **Map update rate** | 2 Hz | Monitor `/map` topic |
| **Localization drift** | < 2% of distance | GPS comparison after 100m drive |
| **Navigation goal accuracy** | ±0.15m | Send goals and measure final position |
| **Path following latency** | < 200ms | Monitor `/cmd_vel` response delay |
| **Obstacle detection** | 2.5m range | Check `/local_costmap` in RViz |

---

## 🚀 Pre-Competition Testing Checklist

### Week 1: Pre-Site (Lab Testing)
- [ ] Build all packages: `colcon build`
- [ ] Test SLAM on recorded rosbag
- [ ] Verify Nav2 with pre-made test map
- [ ] Check EKF fusion with simulated GPS
- [ ] Validate all sensors reporting correctly

### Week 2: Site Arrival (Course Mapping)
- [ ] Drive course with SLAM to create map
- [ ] Verify map completeness (no gaps)
- [ ] Check for loop closure errors (false closures)
- [ ] Save map: `map_saver_cli`

### Week 3: Localization (Parameter Tuning)
- [ ] Enable GPS fusion with actual position fix
- [ ] Test localization with saved map
- [ ] Tune GPS covariance if needed
- [ ] Verify `/odometry/global` topic quality

### Week 4: Navigation (Integration Testing)
- [ ] Send nav goals to all course waypoints
- [ ] Test recovery behaviors (stuck detection)
- [ ] Measure goal accuracy (±0.15m)
- [ ] Optimize speed if robot is too slow

### Competition Day
- [ ] Load final map
- [ ] Enable GPS if course is clear
- [ ] Start autonomous navigation
- [ ] Monitor `/odometry/global` and `/map` topics

---

## 📁 New Files Created

| File | Purpose | When to Use |
|------|---------|------------|
| `config/slam/slam_toolbox_igvc.yaml` | Conservative SLAM for outdoor courses | Default for IGVC |
| `config/nav2/nav2_igvc.yaml` | Optimized planner/controller | Default for IGVC |
| `config/robot_localization/ekf_global_igvc.yaml` | GPS-fused global odometry | When GPS available |
| `launch/igvc_full_stack.launch.py` | All-in-one IGVC launch | Recommended start point |

---

## 🎓 Understanding the IGVC Stack

```
IGVC 2026 Full Stack
├── Sensor Input (URG LiDAR + GPS + IMU + Wheel Odometry)
│
├── 1. SLAM Toolbox (Creates/maintains map)
│   │  Input: LiDAR scans, odometry
│   │  Output: /map (grid map), /tf (map->odom)
│   │  Role: Global reference frame
│   │
│   └─→ 2a. EKF Local (Fusion without GPS)
│          Input: Wheel odometry + IMU
│          Output: /odometry/local (high-frequency)
│          Role: Stable local navigation
│
├─→ 2b. EKF Global (Fusion with GPS) ← NEW!
│      Input: Odometry + GPS + IMU
│      Output: /odometry/global (drift-corrected)
│      Role: Long-distance accuracy
│
├─→ 3. Nav2 Planner (Global path planning)
│      Input: /map, /odometry/global, /goal
│      Output: /plan (global path)
│      Role: Waypoint-to-waypoint routing
│
└─→ 4. DWB Controller (Local path execution)
       Input: /plan, /odometry/local, /scan
       Output: /cmd_vel (robot commands)
       Role: Obstacle avoidance + goal reaching
```

---

## 🆘 Troubleshooting

### Q: "Map looks corrupted - has false loops"
**A**: Increase `loop_match_min_response_coarse` from 0.95 → 0.97

### Q: "Robot can't find GPS, stays stationary"
**A**: Check `/gps/fix` topic exists:
```bash
ros2 topic echo /gps/fix | head -5
# If nothing: check GPS driver is running
```

### Q: "Navigation is way too slow"
**A**: Increase `max_vel_x` in nav2_igvc.yaml from 0.4 → 0.5

### Q: "Robot overshoots goals"
**A**: Decrease `max_vel_x` from 0.4 → 0.3, or increase `xy_goal_tolerance`

### Q: "EKF position drifts from GPS"
**A**: Check GPS covariance values:
- For RTK: keep `pose0_pose_covariance_x: 0.25`
- For standard GPS: change to `2.0` or higher

---

## 📞 Configuration Support

All configuration files have inline comments explaining parameters. For deeper understanding:

1. **SLAM**: See `docs/SLAM_TOOLBOX_GUIDE.md`
2. **Nav2**: See `docs/NAV2_SETUP_GUIDE.md`
3. **Sensor Fusion**: See `docs/THREE_SENSOR_FUSION_GUIDE.md`

---

## ✅ Summary

You now have:
- ✅ **slam_toolbox_igvc.yaml** - Conservative outdoor SLAM mapping
- ✅ **nav2_igvc.yaml** - Optimized planner/controller for IGVC courses
- ✅ **ekf_global_igvc.yaml** - GPS-corrected global odometry
- ✅ **igvc_full_stack.launch.py** - All-in-one launcher combining all systems
- ✅ **This guide** - Quick reference for tuning and troubleshooting

**Ready for IGVC 2026!** 🚀
