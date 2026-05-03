#!/usr/bin/env python3
"""
Direct Motion Command Node
Publishes Twist messages directly to /cmd_vel topic.
Useful for testing motion without gamepad/teleop layer.
"""

import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
import math


class DirectMotionCommander(Node):
    def __init__(self):
        super().__init__('direct_motion_commander')
        
        # Parameters
        self.declare_parameter('publish_rate', 10.0)
        self.declare_parameter('linear_velocity', 0.3)  # m/s
        self.declare_parameter('angular_velocity', 0.5)  # rad/s
        self.declare_parameter('duration', 10.0)        # seconds
        self.declare_parameter('mode', 'forward')       # forward, rotate_ccw, rotate_cw, square
        
        publish_rate = self.get_parameter('publish_rate').value
        self.linear_velocity = self.get_parameter('linear_velocity').value
        self.angular_velocity = self.get_parameter('angular_velocity').value
        self.duration = self.get_parameter('duration').value
        self.mode = self.get_parameter('mode').value
        
        # Publisher
        self.cmd_vel_pub = self.create_publisher(Twist, 'cmd_vel', 10)
        
        # State
        self.elapsed_time = 0.0
        self.current_phase = 0
        
        # Timer
        self.timer = self.create_timer(1.0 / publish_rate, self.timer_callback)
        
        self.get_logger().info(
            f'DirectMotionCommander started: mode={self.mode}, '
            f'linear_velocity={self.linear_velocity} m/s, '
            f'angular_velocity={self.angular_velocity} rad/s, '
            f'duration={self.duration}s'
        )
    
    def create_twist_message(self, linear_x=0.0, linear_y=0.0, angular_z=0.0):
        """Create a Twist message."""
        msg = Twist()
        msg.linear.x = linear_x
        msg.linear.y = linear_y
        msg.linear.z = 0.0
        msg.angular.x = 0.0
        msg.angular.y = 0.0
        msg.angular.z = angular_z
        return msg
    
    def timer_callback(self):
        """Timer callback to publish motion commands."""
        dt = 0.1  # approximate dt between calls
        self.elapsed_time += dt
        
        # Create motion command based on mode
        if self.mode == 'forward':
            msg = self.create_twist_message(linear_x=self.linear_velocity)
        elif self.mode == 'backward':
            msg = self.create_twist_message(linear_x=-self.linear_velocity)
        elif self.mode == 'rotate_ccw':
            msg = self.create_twist_message(angular_z=self.angular_velocity)
        elif self.mode == 'rotate_cw':
            msg = self.create_twist_message(angular_z=-self.angular_velocity)
        elif self.mode == 'strafe_left':
            msg = self.create_twist_message(linear_y=self.linear_velocity)
        elif self.mode == 'strafe_right':
            msg = self.create_twist_message(linear_y=-self.linear_velocity)
        elif self.mode == 'square':
            msg = self._get_square_motion_message()
        elif self.mode == 'circle':
            msg = self._get_circle_motion_message()
        else:
            msg = self.create_twist_message()
        
        self.cmd_vel_pub.publish(msg)
        
        self.get_logger().debug(
            f'[{self.elapsed_time:.2f}s] Publishing motion: '
            f'vx={msg.linear.x:.3f}, vy={msg.linear.y:.3f}, '
            f'wz={msg.angular.z:.3f}'
        )
        
        # Stop after duration
        if self.elapsed_time >= self.duration:
            self.get_logger().info(f'Duration {self.duration}s reached. Stopping.')
            # Publish one final stop message
            stop_msg = self.create_twist_message()
            self.cmd_vel_pub.publish(stop_msg)
            self.timer.cancel()
    
    def _get_square_motion_message(self):
        """Generate motion for square pattern."""
        cycle_duration = 4.0 * self.duration / 10.0
        phase_duration = cycle_duration / 4.0
        
        phase = int(self.elapsed_time / phase_duration) % 4
        
        if phase == 0 or phase == 2:
            # Move forward
            return self.create_twist_message(linear_x=self.linear_velocity)
        else:
            # Rotate counter-clockwise
            return self.create_twist_message(angular_z=self.angular_velocity)
    
    def _get_circle_motion_message(self):
        """Generate motion for circular pattern."""
        # Combine forward and rotation for circular motion
        return self.create_twist_message(
            linear_x=self.linear_velocity * 0.7,
            angular_z=self.angular_velocity * 0.5
        )


def main(args=None):
    rclpy.init(args=args)
    node = DirectMotionCommander()
    
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
