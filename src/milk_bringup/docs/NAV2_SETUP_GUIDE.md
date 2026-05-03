# Nav2 Stack 安装和配置指南

**当前状态**: 准备安装  
**目标**: 为 Pioneer 3DX 平台集成 ROS 2 导航栈  
**依赖**: SLAM Toolbox ✓ 已完成

---

## 概述

Nav2 (ROS 2 导航系统) 是 ROS 导航功能的官方实现。它提供:

- 全局路径规划 (NavFn, Theta*)
- 局部路径跟踪 (DWB, TEB)
- 动态障碍物避免
- 行为树任务编排
- 与 SLAM 的无缝集成

### 架构

```
┌─────────────────────────────────────────┐
│          应用层 (自主行为)              │
│  - 自主任务管理器                       │
│  - 行为树任务编排                       │
└────────────────┬────────────────────────┘
                 │
┌────────────────▼────────────────────────┐
│      Nav2 导航栈 (ROS 2 Humble)        │
│  ┌─────────────┐   ┌────────────────┐  │
│  │  规划器     │   │   控制器       │  │
│  │ - NavFn     │   │ - DWB Local    │  │
│  │ - Theta*    │   │ - TEB          │  │
│  └─────────────┘   └────────────────┘  │
│  ┌──────────────────────────────────┐  │
│  │   全局/局部代价地图             │  │
│  │  - SLAM 地图 + 传感器信息        │  │
│  └──────────────────────────────────┘  │
└────────────────┬────────────────────────┘
                 │
┌────────────────▼────────────────────────┐
│      定位和映射 (SLAM + EKF)           │
│  - SLAM Toolbox (SLAM)                 │
│  - EKF Fusion (定位优化)                │
└────────────────┬────────────────────────┘
                 │
┌────────────────▼────────────────────────┐
│        硬件层 (传感器和驱动)            │
│  - LiDAR (/scan)                       │
│  - IMU (/imu)                          │
│  - GPS (/fix)                          │
│  - p2os_driver (驱动)                  │
└─────────────────────────────────────────┘
```

---

## 安装步骤

### Step 1: 安装 Nav2 主包

```bash
sudo apt update
sudo apt install -y \
    ros-humble-navigation2 \
    ros-humble-nav2-bringup \
    ros-humble-nav2-map-server \
    ros-humble-nav2-amcl \
    ros-humble-nav2-planner \
    ros-humble-nav2-controller \
    ros-humble-nav2-costmap-2d \
    ros-humble-nav2-navfn-planner \
    ros-humble-nav2-dwb-controller
```

### Step 2: 验证安装

```bash
# 检查版本
ros2 pkg list | grep -i nav2

# 测试导入
source /opt/ros/humble/setup.bash
python3 -c "import nav2_msgs; print('Nav2 msgs OK')"
```

### Step 3: 准备工作空间

```bash
cd ~/milk_dragon_ws

# 创建必要目录
mkdir -p src/milk_bringup/config/nav2
mkdir -p src/milk_bringup/launch/nav2

# 验证目录
ls -la src/milk_bringup/config/
```

---

## 核心概念

### 1. 全局规划器 (Global Planner)

**作用**: 从起点规划到目标的完整路径

```
┌──────────────────┐
│   目标位置       │
│  (Goal Pose)     │
└────────┬─────────┘
         │
┌────────▼─────────────────────────────┐
│  全局规划器 (NavFn/Theta*)           │
│  - 计算成本地图中的最短路径          │
│  - Dijkstra / A* 搜索算法            │
│  - 输出: 稀疏路径点                  │
└────────┬─────────────────────────────┘
         │
┌────────▼─────────────────────────────┐
│  全局规划路径 (/plan)                │
│  ~ 每秒更新一次                      │
└──────────────────────────────────────┘
```

**推荐配置** (Pioneer):
```yaml
planner_server:
  plugins: ["GridBased"]
  GridBased:
    plugin: nav2_navfn_planner/NavfnPlanner
    tolerance: 0.5
    use_astar: true
    allow_unknown: true
```

### 2. 局部控制器 (Local Controller)

**作用**: 实时跟踪全局规划路径，避开动态障碍物

```
┌──────────────────────┐
│   全局规划路径       │
│  (Global Path)       │
└────────┬─────────────┘
         │
┌────────▼──────────────────────────────┐
│  局部控制器 (DWB/TEB)                 │
│  - 评估前方局部轨迹                   │
│  - 动态窗口 1m x 1m                   │
│  - 避开实时障碍物                     │
│  - 计算最优速度命令                   │
└────────┬──────────────────────────────┘
         │
┌────────▼──────────────────────────────┐
│   速度命令 (/cmd_vel)                 │
│  ~ 10Hz 发布                          │
└───────────────────────────────────────┘
```

**推荐配置** (Pioneer 3DX):
```yaml
controller_server:
  plugins: ["FollowPath"]
  FollowPath:
    plugin: dwb_core/DWBLocalPlanner
    debug_trajectory_details: true
    min_vel_x: 0.0
    max_vel_x: 0.5         # Pioneer 最大线速度
    max_vel_y: 0.0         # 非全向
    max_vel_theta: 1.57    # 最大角速度
    min_speed_xy: 0.05
    min_speed_theta: 0.1
```

### 3. 代价地图 (Costmap)

**层级关系**:
```
┌─────────────────────────────┐
│   全局代价地图              │
│  (Global Costmap)           │
│  - SLAM 生成的占用栅格      │
│  - 膨胀障碍物区域           │
│  范围: 50m x 50m, 5cm 分辨率
└──────────────┬──────────────┘
               │
┌──────────────▼──────────────┐
│   局部代价地图              │
│  (Local Costmap)            │
│  - 以机器人为中心           │
│  - 融合实时传感器数据       │
│  - 范围: 2.5m x 2.5m       │
└────────────────────────────┘
```

---

## 配置文件结构

### 推荐目录布局

```
src/milk_bringup/config/nav2/
├── nav2_params.yaml          # 主配置文件
├── costmap_filters/           # (可选) 代价地图过滤
│   ├── speed_filter.yaml
│   └── keepout_filter.yaml
└── behavior_trees/           # (可选) 自定义行为树
    └── navigate_w_replanning.xml
```

---

## 最小化配置模板

### nav2_params.yaml

```yaml
/**:
  ros__parameters:
    use_sim_time: false

    # 导航框架配置
    map_frame: "map"
    odom_frame: "odom"
    base_frame: "base_link"
    scan_frame: "laser_frame"

    # ============================================
    # 全局规划器 (NavFn)
    # ============================================
    planner_server:
      ros__parameters:
        expected_planner_frequency: 20.0
        use_sim_time: false
        
        plugins: ["GridBased"]
        GridBased:
          plugin: nav2_navfn_planner/NavfnPlanner
          tolerance: 0.5
          use_astar: true
          allow_unknown: true

    # ============================================
    # 局部控制器 (DWB)
    # ============================================
    controller_server:
      ros__parameters:
        expected_controller_frequency: 10.0
        use_sim_time: false
        
        plugins: ["FollowPath"]
        
        FollowPath:
          plugin: dwb_core/DWBLocalPlanner
          debug_trajectory_details: true
          
          # 速度限制 (Pioneer 3DX)
          min_vel_x: 0.0
          max_vel_x: 0.5
          max_vel_y: 0.0
          max_vel_theta: 1.57
          
          # 最小速度
          min_speed_xy: 0.05
          min_speed_theta: 0.1
          
          # 轨迹评估权重
          goal_distance_bias: 32.0
          path_distance_bias: 32.0
          occdist_scale: 24.0
          
    # ============================================
    # 全局代价地图
    # ============================================
    global_costmap:
      global_costmap:
        ros__parameters:
          update_frequency: 1.0
          publish_frequency: 1.0
          
          global_frame: "map"
          robot_base_frame: "base_link"
          use_sim_time: false
          
          # 尺寸: 50m x 50m, 5cm 分辨率
          width: 1000
          height: 1000
          resolution: 0.05
          
          # 插件 (栅格层 + 静态层)
          plugins: ["static_layer", "inflation_layer"]
          
          # 静态 SLAM 地图层
          static_layer:
            plugin: nav2_costmap_2d/StaticLayer
            map_subscribe_transient_local: true
          
          # 膨胀层 (给障碍物周围加安全边距)
          inflation_layer:
            plugin: nav2_costmap_2d/InflationLayer
            cost_scaling_factor: 3.0
            inflation_radius: 0.5    # 50cm 安全距离
          
    # ============================================
    # 局部代价地图
    # ============================================
    local_costmap:
      local_costmap:
        ros__parameters:
          update_frequency: 5.0
          publish_frequency: 2.0
          
          global_frame: "odom"
          robot_base_frame: "base_link"
          use_sim_time: false
          
          # 尺寸: 2.5m x 2.5m, 5cm 分辨率
          width: 50
          height: 50
          resolution: 0.05
          
          plugins: ["voxel_layer", "inflation_layer"]
          
          voxel_layer:
            plugin: nav2_costmap_2d/VoxelLayer
            enabled: true
            publish_voxel_map: false
            origin_z: 0.0
            z_resolution: 0.05
            z_voxels: 16
            max_obstacle_height: 2.0
            mark_threshold: 0
            observation_sources: scan
            scan:
              topic: /scan
              max_obstacle_height: 2.0
              clearing_marking_enabled: true
              marking_enabled: true
              data_type: "LaserScan"
              raytrace_max_range: 3.0
              raytrace_min_range: 0.0
              obstacle_max_range: 2.5
              obstacle_min_range: 0.0
              expected_update_rate: 10.0
              observation_persistence: 0.0
          
          inflation_layer:
            plugin: nav2_costmap_2d/InflationLayer
            cost_scaling_factor: 3.0
            inflation_radius: 0.3    # 局部 30cm 安全距离

    # ============================================
    # BT 导航器 (行为树)
    # ============================================
    bt_navigator:
      ros__parameters:
        use_sim_time: false
        bt_xml_filename: "navigate_w_replanning_new.xml"

    # ============================================
    # 生命周期管理器
    # ============================================
    lifecycle_nodes: [
      "planner_server",
      "controller_server",
      "bt_navigator",
      "map_server"
    ]
```

---

## 与 SLAM 的集成

### 启动顺序

```
1. sensor_fusion_enhanced (EKF, TF 树)
        ↓
2. slam_toolbox (建图或定位)
        ↓
3. map_server (发布静态地图)
        ↓
4. nav2_bringup (导航栈)
        ↓
5. 应用层 (自主控制)
```

### 话题映射

```yaml
# SLAM 输出 → Nav2 输入
/slam_toolbox/map        →  /map          (地图源)
/slam_toolbox/tf         →  /tf           (变换树)

# Nav2 输出 → 驱动输入
/cmd_vel (Nav2)          →  /cmd_vel_p2os (p2os_driver)
```

---

## 启动文件示例

### nav2.launch.py

```python
import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node, PushRosNamespace
from launch.substitutions import LaunchConfiguration
from launch.actions import DeclareLaunchArgument

def generate_launch_description():
    pkg_dir = get_package_share_directory('milk_bringup')
    params_file = os.path.join(pkg_dir, 'config', 'nav2', 'nav2_params.yaml')
    
    # 声明参数
    use_rviz = LaunchConfiguration('rviz', default='true')
    
    return LaunchDescription([
        DeclareLaunchArgument('rviz', default_value='false'),
        
        # 启动 Nav2
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(
                '/opt/ros/humble/share/nav2_bringup/launch/bringup_launch.py'
            ),
            launch_arguments={
                'params_file': params_file,
                'use_sim_time': 'false',
                'use_rviz': use_rviz,
            }.items()
        ),
    ])
```

---

## 快速测试步骤

### 1. 完成 SLAM 建图

```bash
# Terminal 1
ros2 launch milk_bringup sensor_fusion_enhanced.launch.py
ros2 launch milk_bringup slam_toolbox.launch.py mode:=mapping

# Terminal 2: 手动驾驶机器人
ros2 launch milk_bringup p2os_teleop_joy.launch.py

# Terminal 3: 保存地图
./tools/slam_quick_start.sh save_map nav_test_map
```

### 2. 启动 Nav2

```bash
# Terminal 1: SLAM (定位模式)
ros2 launch milk_bringup slam_toolbox.launch.py \
    mode:=localization \
    map_file:=/tmp/nav_test_map

# Terminal 2: Nav2
ros2 launch nav2_bringup bringup_launch.py \
    params_file:=src/milk_bringup/config/nav2/nav2_params.yaml
```

### 3. 测试导航

```bash
# Terminal 3: 发送导航目标
ros2 action send_goal nav2_msgs/action/NavigateToPose \
    nav2_msgs/NavigateToPose \
    "{pose: {header: {frame_id: 'map'}, \
             pose: {position: {x: 2.0, y: 0.0, z: 0.0}}}}"
```

---

## 常见问题

### Q1: Nav2 无法找到路径

**原因**: 
- 全局地图不完整
- 目标点在障碍物中
- 规划器超时

**解决**:
```bash
# 检查地图
ros2 topic echo /map | head -20

# 检查目标点有效性
ros2 service call /plan_to_pose...

# 增加规划器超时时间
# 在 nav2_params.yaml 中:
planner_server:
  ros__parameters:
    expected_planner_frequency: 10.0  # 降低频率
```

### Q2: 机器人卡在局部最小值

**原因**: 局部控制器无法越过小障碍物

**解决**:
```yaml
# 增加 DWB 的激进程度
FollowPath:
  goal_distance_bias: 50.0      # 更激进的目标寻求
  path_distance_bias: 50.0
  occdist_scale: 30.0           # 增加障碍物规避权重
```

### Q3: 导航速度太慢

**原因**: 控制器频率低或保守参数

**解决**:
```yaml
# 增加控制器频率
controller_server:
  ros__parameters:
    expected_controller_frequency: 20.0  # 20Hz

# 增加速度限制
FollowPath:
  max_vel_x: 0.8    # 提高最大速度
```

---

## 性能优化

### CPU 优化

```yaml
# 降低更新频率以减轻 CPU 负载
global_costmap:
  global_costmap:
    ros__parameters:
      update_frequency: 0.5    # 从 1.0 降低到 0.5
      publish_frequency: 0.5

local_costmap:
  local_costmap:
    ros__parameters:
      update_frequency: 2.0    # 从 5.0 降低到 2.0
      publish_frequency: 1.0
```

### 内存优化

```yaml
# 减小代价地图尺寸
global_costmap:
  global_costmap:
    ros__parameters:
      width: 500      # 从 1000 降低到 500 (25m x 25m)
      height: 500
      resolution: 0.1 # 从 0.05 升高到 0.1 (10cm)
```

---

## 下一步

1. **安装 Nav2**: `sudo apt install ros-humble-navigation2`
2. **创建配置**: 复制模板到 `src/milk_bringup/config/nav2/nav2_params.yaml`
3. **构建**: `colcon build --packages-select milk_bringup`
4. **测试**: 按照"快速测试步骤"执行
5. **调优**: 根据实际性能调整参数

---

**推荐阅读**:
- https://github.com/ros-planning/navigation2/tree/humble
- https://navigation.ros.org/
- https://docs.nav2.org/

**完成时间估计**: 2-3 小时 (安装 + 配置 + 基础测试)

