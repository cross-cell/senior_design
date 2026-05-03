# SLAM Toolbox 完整使用指南

**日期**: 2025-01-20  
**系统**: Milk Dragon (Pioneer 3DX + LiDAR + 传感器融合)  
**包**: `ros-humble-slam-toolbox`

---

## 概述

SLAM Toolbox 是 Google Cartographer 算法的改进实现，为 Pioneer 3DX 提供高效的 2D/3D SLAM。

### 核心特性

- ✅ **实时性**: 异步 SLAM，不阻塞导航
- ✅ **精度高**: 环闭合检测，自动漂移修正
- ✅ **轻量**: 比 Cartographer 计算量少
- ✅ **交互**: 支持实时地图编辑和优化
- ✅ **ROS2 原生**: Humble 完全支持

---

## 系统架构

```
┌──────────────────┐
│  LiDAR 扫描      │
│  /scan (10Hz)    │
└────────┬─────────┘
         │
    ┌────▼─────────────────┐
    │  SLAM Toolbox Node   │
    │  • 扫描匹配          │
    │  • 环闭合检测        │
    │  • 地图优化          │
    └────┬──────────────────┘
         │
    ┌────▼──────────────────────┐
    │  输出话题                  │
    │  • /map (OccupancyGrid)   │
    │  • /tf (map -> odom)      │
    │  • /submap_list           │
    └────┬───────────────────────┘
         │
    ┌────▼──────────────────────┐
    │  导航系统 (Nav2)           │
    │  使用地图进行规划         │
    └────────────────────────────┘
```

---

## 快速启动

### 1. 启动定位系统 + LiDAR

```bash
# Terminal 1: 启动三传感器融合定位
source ~/milk_dragon_ws/install/setup.bash
ros2 launch milk_bringup sensor_fusion_enhanced.launch.py \
    ekf_local_enabled:=true \
    ekf_global_enabled:=false \
    use_optimized_ekf:=true
```

### 2. 启动 SLAM Toolbox (建图模式)

```bash
# Terminal 2: 启动 SLAM 建图
source ~/milk_dragon_ws/install/setup.bash
ros2 launch milk_bringup slam_toolbox.launch.py \
    mode:=mapping \
    scan_topic:=/scan \
    use_sim_time:=false
```

### 3. 手动驾驶机器人建图

```bash
# Terminal 3: 启动遥控
source ~/milk_dragon_ws/install/setup.bash
ros2 launch milk_bringup p2os_teleop_joy.launch.py
```

**操作步骤**:
1. 用 Gamepad 驾驶机器人
2. 在环境中来回移动，扫描所有区域
3. 建议路径: 绕圈 → 走廊来回 → 重新经过已扫描区域 (触发环闭合)
4. 完成后停止

### 4. 保存地图

```bash
# Terminal 2 (SLAM) 中按 Ctrl+C 停止 SLAM

# 然后运行保存脚本
./tools/slam_quick_start.sh save_map indoor_lab
```

**输出文件**:
```
/tmp/indoor_lab.serialized  # 二进制地图数据
/tmp/indoor_lab.pgm         # 可视化栅格地图
/tmp/indoor_lab.yaml        # 地图元数据
```

---

## 工作模式

### 模式 1: 建图 (Mapping) - 创建新地图

**用途**: 第一次探索新环境

**启动**:
```bash
ros2 launch milk_bringup slam_toolbox.launch.py mode:=mapping
```

**行为**:
- SLAM 持续扫描和建图
- 实时优化地图质量
- 自动检测并闭合环路

**地图质量提升**:
1. **走完整路径**: 覆盖所有区域
2. **回到起点**: 触发环闭合检测
3. **多次重复**: 访问关键区域多次
4. **避免快速旋转**: 扫描匹配需要足够特征

---

### 模式 2: 定位 (Localization) - 在已知地图上定位

**用途**: 重复使用已有的地图

**启动**:
```bash
ros2 launch milk_bringup slam_toolbox.launch.py \
    mode:=localization \
    map_file:=/tmp/my_map
```

**行为**:
- SLAM 加载预存地图
- 机器人在地图上定位
- 可选: 继续改进地图 (仅当环境变化)

**优势**:
- 更快初始化 (地图已知)
- 更稳定的定位 (利用先验)
- 节省计算资源

---

## 话题和服务

### 发布话题

```yaml
/map:
  type: nav_msgs/OccupancyGrid
  frequency: 1 Hz
  description: 2D 占用栅格地图

/submap_list:
  type: slam_toolbox_msgs/SubmapList
  frequency: 10 Hz
  description: 子地图列表 (用于可视化)

/tf:
  type: tf2_msgs/TFMessage
  frequency: 50 Hz
  description: 变换树 (map -> odom -> base_link)

/slam_toolbox/graph_updates:
  type: slam_toolbox_msgs/LoopClosure
  frequency: varies
  description: 环闭合检测事件
```

### 订阅话题

```yaml
/scan:
  type: sensor_msgs/LaserScan
  description: LiDAR 扫描数据 (必需)

/tf:
  type: tf2_msgs/TFMessage
  description: 输入变换树 (odom -> base_link)
```

### 服务

```yaml
/slam_toolbox/save_map:
  type: slam_toolbox_msgs/SaveMap
  description: 保存当前地图到文件

/slam_toolbox/serialize_map:
  type: slam_toolbox_msgs/SerializePose
  description: 序列化地图数据

/slam_toolbox/clear_queue:
  type: slam_toolbox_msgs/ClearQueue
  description: 清空处理队列

/slam_toolbox/toggle_interactive_mode:
  type: slam_toolbox_msgs/ToggleInteractiveMode
  description: 切换交互模式 (手动编辑地图)
```

---

## 配置参数

### 关键参数调优

#### 1. 地图分辨率 (resolution)

```yaml
resolution: 0.05  # 默认 5cm, 范围 0.01-0.2m
```

- **0.01m (1cm)**: 高精度, 内存大, 计算慢
- **0.05m (5cm)**: 平衡性好 ✓ **推荐**
- **0.1m (10m)**: 低精度, 快速, 内存小

#### 2. 环闭合参数

```yaml
loop_search_max_linear_distance: 4.0   # 最大搜索距离 (m)
loop_search_max_angle: 0.9             # 最大角度差 (rad ~51°)
loop_match_min_chain_size: 10          # 最小闭合链长度
loop_match_min_response_coarse: 0.9    # 粗匹配阈值
loop_match_min_response_fine: 0.1      # 细匹配阈值
```

**优化建议**:
- **小环境**: 增加 `loop_search_max_linear_distance` (5.0)
- **长走廊**: 减少 `loop_match_min_response_coarse` (0.8)
- **快速映射**: 增加 `loop_match_min_chain_size` (15)

#### 3. 扫描匹配参数

```yaml
use_scan_matching: true
distance_variance_penalty: 0.5  # 距离惩罚 (越大越保守)
angle_variance_penalty: 1.0     # 角度惩罚
fine_search_angle_offset: 0.00349  # 细搜索偏移 (~0.2°)
coarse_search_angle_offset: 0.349  # 粗搜索偏移 (~20°)
```

#### 4. 多线程配置

```yaml
use_multi_thread: true
num_threads: 4  # 根据 CPU 核心数调整
```

---

## 常见问题

### 问题 1: 地图漂移明显

**原因**: 扫描匹配不好或环闭合检测不起作用

**解决方案**:
1. 检查 LiDAR 数据质量
   ```bash
   ros2 topic echo /scan | head -20
   ```
2. 减小 `resolution` (更多细节)
3. 降低匹配阈值 (更宽松的匹配)
4. 确保走闭合路径 (完成环)

### 问题 2: 地图有"幽灵"物体或孔洞

**原因**: 扫描噪声或运动模糊

**解决方案**:
1. 提高 LiDAR 采样率
2. 减速驾驶 (避免运动模糊)
3. 增加 `hit_probability` (默认 0.55 → 0.6)

### 问题 3: 环闭合不触发

**原因**: 回到起点时机器人位置估计偏差太大

**解决方案**:
1. 确保行驶路径形成闭合环
2. 降低 `loop_match_min_response_coarse` (0.9 → 0.8)
3. 增加 `loop_search_max_linear_distance` (4.0 → 5.0)
4. 提高定位系统精度 (检查 IMU 标定)

### 问题 4: SLAM 进程崩溃

**原因**: 内存不足或计算过载

**解决方案**:
1. 关闭其他节点释放资源
2. 增加地图分辨率 (0.05 → 0.1)
3. 降低扫描速率 (throttle_scans: 2)
4. 检查系统资源
   ```bash
   top -b | head -15
   ```

---

## 与导航系统集成

### Step 1: 完成建图

```bash
ros2 launch milk_bringup slam_toolbox.launch.py mode:=mapping
# ... 驾驶机器人建图 ...
# 按 Ctrl+C 停止
./tools/slam_quick_start.sh save_map my_map
```

### Step 2: 启动导航系统

```bash
# Terminal 1: 定位 + SLAM (定位模式)
ros2 launch milk_bringup sensor_fusion_enhanced.launch.py
ros2 launch milk_bringup slam_toolbox.launch.py \
    mode:=localization \
    map_file:=/tmp/my_map

# Terminal 2: Nav2 导航
ros2 launch milk_bringup navigation.launch.py

# Terminal 3: 自主控制
ros2 run milk_perception igvc_autonomy_manager

# Terminal 4: RViz 可视化
ros2 launch milk_bringup navigation.launch.py rviz:=true
```

### Step 3: 在 RViz 中发送导航目标

1. 在 RViz 中点 "2D Nav Goal"
2. 点击地图上的目标位置
3. 机器人自动导航到目标

---

## 性能对标

### 资源占用

```
进程          CPU    内存      说明
─────────────────────────────
SLAM Toolbox 15-25% 200-400MB (取决于地图大小)
Nav2 Stack   10-20% 300-500MB
EKF Fusion   5-10%  100-200MB
────────────────────────────
总计         30-55% ~1GB
```

**推荐硬件**:
- CPU: 四核或更强
- 内存: 2GB+ (Ubuntu native)
- 存储: SSD (加快 I/O)

### 地图大小

```
场景          分辨率  地图文件大小
─────────────────────────────
小房间 (50m²)  0.05m  ~2MB
大楼层 (500m²) 0.05m  ~50MB
户外区域 (1km²) 0.1m  ~100MB
```

---

## 最佳实践

### 1. 建图策略

```
✓ DO:
  • 低速驾驶 (< 0.5 m/s)
  • 覆盖整个环境
  • 回到起点形成闭合环
  • 重新访问关键地点
  • 使用特征丰富的环境

✗ DON'T:
  • 快速转向 (> 1 rad/s)
  • 只映射走廊
  • 跳过区域
  • 在光滑表面快速移动
  • 无结构/无特征的环境
```

### 2. 调试工作流

```bash
# 1. 检查 LiDAR 数据
ros2 topic echo /scan | head -5

# 2. 监听地图发布频率
ros2 topic hz /map

# 3. 检查变换树
ros2 tf2_tools.py view_frames

# 4. 查看 SLAM 状态
ros2 node info /slam_toolbox
```

### 3. 地图优化技巧

```yaml
# 对于大环境，启用交互优化
enable_interactive_mode: true

# 在 RViz 中可以:
# 1. 手动调整 submap 位置
# 2. 添加约束
# 3. 优化全局图
```

---

## 与 EKF 定位的结合

### 数据流

```
LiDAR /scan (10Hz)
    ↓
SLAM Toolbox
    ├→ /map (1Hz)
    └→ /tf map→odom (50Hz)
        ↓
    EKF Global (接收 /map 约束)
        ├→ /odometry/global (30Hz)
        └→ /tf map→base_link (50Hz)
```

### 最佳参数组合

```yaml
# ekf_global_optimized.yaml 中
odom0_pose_covariance: [0.02, ...]  # 信任 SLAM 输出
pose0_pose_covariance: [0.1, ...]   # GPS 精度 (当可用时)

# slam_toolbox.yaml 中
loop_match_min_response_coarse: 0.85  # 稍微宽松 (信任 EKF)
enable_interactive_mode: false        # 避免手动干扰
```

---

## 地图持久化

### 保存地图

```bash
./tools/slam_quick_start.sh save_map experiment_1

# 输出文件:
# /tmp/experiment_1.serialized  (SLAM 内部格式)
# /tmp/experiment_1.pgm         (栅格图像)
# /tmp/experiment_1.yaml        (元数据)
```

### 加载地图

```bash
ros2 launch milk_bringup slam_toolbox.launch.py \
    mode:=localization \
    map_file:=/tmp/experiment_1
```

### 导出为标准格式

```bash
# 转换为 PGM (可在其他工具中使用)
convert /tmp/experiment_1.pgm /tmp/experiment_1.png
```

---

## 参考资源

- **官方文档**: https://github.com/SteveMacenski/slam_toolbox
- **ROS Humble 集成**: https://github.com/SteveMacenski/slam_toolbox/tree/humble
- **配置详解**: https://github.com/SteveMacenski/slam_toolbox/wiki/Configuration

---

**最后更新**: 2025-01-20  
**维护者**: Antigravity AI  
**版本**: 1.0 生产就绪
