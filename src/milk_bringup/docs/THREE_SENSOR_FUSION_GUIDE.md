# 三传感器融合 (IMU + 里程计 + GPS) 使用指南

## 概述

该系统支持两种融合模式：

### 1. **本地融合 (Local Fusion)** - 两传感器
- **传感器**: IMU (WitMotion) + 里程计 (Pioneer)
- **更新频率**: 50 Hz
- **输出**: `/odometry/local`
- **适用场景**: 室内测试、GPS信号弱的环境
- **优势**: 高频率、响应快、不依赖GPS

### 2. **全局融合 (Global Fusion)** - 三传感器  
- **传感器**: IMU (WitMotion) + 里程计 (Pioneer) + GPS (U-Blox ZED-F9P)
- **更新频率**: 30 Hz (全局), 50 Hz (本地)
- **输出**: `/odometry/local` + `/odometry/global`
- **适用场景**: 户外导航、长程无漂移定位
- **优势**: 绝对位置参考、长时间稳定性好

---

## 传感器配置

### IMU (WitMotion 9轴)
```yaml
设备: /dev/witmotion
波特率: 115200
更新频率: 50 Hz
输出主题: /witmotion/imu
```

### 里程计 (Pioneer 3DX)
```yaml
设备: /dev/pioneer (udev -> /dev/ttyUSB1)
波特率: 57600
输出主题: /pose
```

### GPS (U-Blox ZED-F9P)
```yaml
设备: /dev/ttyACM0
波特率: 460800
更新频率: 10 Hz
输出主题: /fix (raw GPS), /odometry/gps (converted)
```

---

## 启动命令

### 方案 A: 仅本地融合 (推荐室内测试)
```bash
source install/setup.bash

# 使用默认配置 (ekf_local.yaml)
ros2 launch milk_bringup sensor_fusion_enhanced.launch.py \
    ekf_local_enabled:=true \
    ekf_global_enabled:=false

# 或使用优化配置 (ekf_local_optimized.yaml)
ros2 launch milk_bringup sensor_fusion_enhanced.launch.py \
    ekf_local_enabled:=true \
    ekf_global_enabled:=false \
    use_optimized_ekf:=true
```

### 方案 B: 三传感器融合 (室外GPS可用)
```bash
# 使用默认配置
ros2 launch milk_bringup sensor_fusion_enhanced.launch.py \
    ekf_local_enabled:=true \
    ekf_global_enabled:=true \
    gps_enabled:=true

# 使用优化配置 (推荐)
ros2 launch milk_bringup sensor_fusion_enhanced.launch.py \
    ekf_local_enabled:=true \
    ekf_global_enabled:=true \
    gps_enabled:=true \
    use_optimized_ekf:=true
```

### 方案 C: 仅GPS (户外快速测试)
```bash
ros2 launch milk_bringup sensor_fusion_enhanced.launch.py \
    ekf_local_enabled:=false \
    ekf_global_enabled:=true \
    gps_enabled:=true
```

---

## 配置文件说明

### 本地EKF配置

#### 默认配置: `ekf_local.yaml`
- 基础配置，通用参数
- 适合快速测试

#### 优化配置: `ekf_local_optimized.yaml` ⭐
- **Pioneer特化**参数调优
- 位置协方差: 0.02 (高度信任里程计)
- 偏航协方差: 0.03 (中等信任)
- 过程噪声优化 (0.02 位置, 0.01-0.03 方向)
- **推荐生产环境使用**

配置关键参数:
```yaml
frequency: 50.0                    # 50Hz本地融合
two_d_mode: true                   # 2D模式
odom0: /pose                       # Pioneer里程计
imu0: /witmotion/imu               # WitMotion IMU
odom0_pose_use_msg_covariance: true  # 使用传感器协方差
```

### 全局EKF配置

#### 默认配置: `ekf_global.yaml`
- GPS集成但配置不完整
- pose0 (GPS) 已注释，待GPS话题验证

#### 优化配置: `ekf_global_optimized.yaml` ⭐
- **完整三传感器融合**
- IMU + 里程计 + GPS
- GPS位置协方差: 25.0 (标准GPS精度)
- **推荐GPS户外测试**

配置关键参数:
```yaml
frequency: 30.0                    # 30Hz全局融合
map_frame: map                     # 全局坐标系
odom0: /odometry/local             # 本地EKF输出
imu0: /witmotion/imu               # IMU方向参考
pose0: /odometry/gps               # GPS位置约束
```

### GPS配置: `ublox_config.yaml`
```yaml
magnetic_declination_radians: 0.0  # ⚠️ 需要更新为你的位置
broadcast_utm_transform: true      # 发布UTM坐标变换
publish_filtered_gps: true         # 发布过滤的GPS数据
```

⚠️ **重要**: 更新磁偏角 (magnetic declination)
- 地址: https://www.ngdc.noaa.gov/geomag-web/
- 美国东部: -0.1745 (-10°)
- 美国西部: 0.1921 (+11°)

---

## 验证融合状态

### 检查话题发布
```bash
# 查看可用话题
ros2 topic list

# 关键话题:
/witmotion/imu                # IMU数据 (50Hz)
/pose                         # Pioneer里程计 (50Hz)
/fix                          # GPS原始数据 (10Hz, GPS启用时)
/odometry/local               # 本地融合输出 (50Hz)
/odometry/global              # 全局融合输出 (30Hz, GPS启用时)
/odometry/gps                 # GPS转换输出 (30Hz, GPS启用时)
```

### 监听融合输出
```bash
# 本地融合 (IMU + 里程计)
ros2 topic echo /odometry/local

# 全局融合 (IMU + 里程计 + GPS)
ros2 topic echo /odometry/global

# GPS数据
ros2 topic echo /fix
ros2 topic echo /odometry/gps
```

### 检查诊断信息
```bash
# 查看EKF诊断
ros2 topic echo /diagnostics_agg
```

---

## 实时可视化

```bash
# 启用RViz
ros2 launch milk_bringup sensor_fusion_enhanced.launch.py \
    use_optimized_ekf:=true \
    rviz_enabled:=true
```

RViz显示内容:
- 机器人模型 (base_link, odom)
- 本地轨迹 (/odometry/local)
- 全局轨迹 (/odometry/global, GPS启用时)
- GPS位置标记
- IMU方向

---

## 性能对比

| 指标 | 本地融合 | 三传感器融合 |
|-----|---------|-----------|
| 更新频率 | 50 Hz | 50Hz(本地) + 30Hz(全局) |
| 绝对精度 | ~0.5m (短期) | ~1-5m (GPS精度) |
| 相对精度 | 优秀 | 优秀 |
| 漂移 (1小时) | 中等 | 小 (GPS约束) |
| 计算开销 | 低 | 中等 |
| 户外依赖 | 否 | GPS信号需求 |

---

## 故障排查

### 问题: `/odometry/local` 不发布
```bash
# 检查IMU节点
ros2 node list | grep witmotion
ros2 topic echo /witmotion/imu

# 检查Pioneer节点
ros2 node list | grep p2os
ros2 topic echo /pose

# 查看EKF错误
ros2 node info /ekf_local_node
```

### 问题: `/odometry/global` 不发布
```bash
# 检查GPS节点
ros2 topic list | grep -i gps
ros2 topic echo /fix

# 检查navsat_transform
ros2 node list | grep navsat
ros2 topic echo /odometry/gps
```

### 问题: GPS协方差过大
- **原因**: 信号弱、PDOP差
- **解决**: 
  - 增加卫星收视
  - 检查GPS天线位置
  - 等待GPS稳定 (通常2-5分钟)

### 问题: 本地和全局位置差异大
- **原因**: GPS初始漂移或传感器不对齐
- **解决**:
  - 重启GPS节点
  - 验证磁偏角配置
  - 检查IMU方向对齐

---

## 配置调优指南

### 微调协方差 (Covariance Tuning)

如果融合结果不理想，调整 `ekf_*_optimized.yaml`:

```yaml
# 信任IMU更多 (GPS信号差)
imu0_pose_covariance: [0.01, ...]  # 降低值 = 更高信任

# 信任里程计更多 (地形平坦)
odom0_pose_covariance: [0.01, ...]  # 降低值 = 更高信任

# 信任GPS更多 (GPS精度好)
pose0_pose_covariance: [10.0, ...]  # 降低值 = 更高信任
```

### 微调过程噪声 (Process Noise)

```yaml
process_noise_covariance:
  # 位置不确定性 (motion model)
  [0]: 0.02      # X轴增长率 (m²/s²)
  [6]: 0.02      # Y轴增长率
  [12]: 0.04     # Z轴增长率
  
  # 方向不确定性
  [30]: 0.03     # 偏航增长率 (rad²/s²)
```

**经验法则**:
- 平坦室内: 保守 (低值 0.01-0.02)
- 户外崎岖: 激进 (高值 0.05-0.1)
- 高速运动: 激进 (高值 0.05-0.1)

---

## 数据记录和分析

### 记录rosbag
```bash
# 记录所有传感器数据
ros2 bag record /witmotion/imu /pose /fix /odometry/local /odometry/global

# 记录本地融合数据
ros2 bag record /witmotion/imu /pose /odometry/local

# 记录全局融合数据  
ros2 bag record /witmotion/imu /pose /fix /odometry/local /odometry/global
```

### 分析融合质量
```bash
# 导出CSV用于离线分析
ros2 bag convert <bag-file> --storage sqlite3
python3 tools/analyze_fusion.py <bag-file>
```

---

## 下一步

1. ✅ 室内测试本地融合 (IMU + 里程计)
2. 📍 户外GPS验证 (需要开阔天空视野)
3. 🎯 参数优化调试 (基于实测数据)
4. 📊 轨迹验证 (与地面真值对比)
5. 🚀 集成高级功能 (路径规划、避障等)

---

## 相关文件

- Launch脚本: `sensor_fusion_enhanced.launch.py`
- 本地EKF配置: `ekf_local_optimized.yaml`
- 全局EKF配置: `ekf_global_optimized.yaml`
- GPS配置: `ublox_config.yaml`
- RViz配置: `config/rviz/sensor_fusion.rviz`

---

**最后更新**: 2025-11-25  
**维护者**: Antigravity AI
