#!/usr/bin/env python3
"""
Gamepad Simulator Node
Simulates gamepad input for testing without a physical gamepad.
Publishes sensor_msgs/Joy messages on /joy topic.
"""

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Joy
import math


class GamepadSimulator(Node):
    def __init__(self):
        super().__init__('gamepad_simulator')
        
        # Parameters
        self.declare_parameter('publish_rate', 10.0)
        self.declare_parameter('forward_speed', 0.5)  # 0.0 to 1.0
        self.declare_parameter('turn_speed', 0.3)     # 0.0 to 1.0
        self.declare_parameter('duration', 10.0)      # seconds
        self.declare_parameter('mode', 'forward')     # forward, rotate_ccw, rotate_cw, square
        
        publish_rate = self.get_parameter('publish_rate').value
        self.forward_speed = self.get_parameter('forward_speed').value
        self.turn_speed = self.get_parameter('turn_speed').value
        self.duration = self.get_parameter('duration').value
        self.mode = self.get_parameter('mode').value
        
        # Publisher
        self.joy_pub = self.create_publisher(Joy, 'joy', 10)
        
        # State
        self.elapsed_time = 0.0
        self.last_mode_time = 0.0
        self.current_phase = 0
        
        # Timer
        self.timer = self.create_timer(1.0 / publish_rate, self.timer_callback)
        
        self.get_logger().info(
            f'GamepadSimulator started: mode={self.mode}, '
            f'forward_speed={self.forward_speed}, turn_speed={self.turn_speed}, '
            f'duration={self.duration}s'
        )
    
    def create_joy_message(self, axis_vx=0.0, axis_vy=0.0, axis_vw=0.0, 
                          deadman_pressed=True, run_pressed=False):
        """
        Create a Joy message with simulated gamepad input.
        
        Based on p2os_teleop.cc:
        - axis_vx: axis 3 (forward/backward)
        - axis_vw: axis 0 (rotation)
        - axis_vy: axis 2 (strafe) - typically 0 for Pioneer
        - deadman_button: button 0
        - run_button: button 0
        """
        msg = Joy()
        msg.header.stamp = self.get_clock().now().to_msg()
        
        # 4 axes: [axis_vw, unknown, axis_vy, axis_vx]
        msg.axes = [axis_vw, 0.0, axis_vy, axis_vx]
        
        # Buttons: deadman_button=0, run_button=0
        msg.buttons = [1 if (deadman_pressed and run_pressed) else 0] + [0] * 10
        
        return msg
    
    def timer_callback(self):
        """Timer callback to publish joy messages."""
        dt = 0.1  # approximate dt between calls
        self.elapsed_time += dt
        
        # Create joy message based on mode
        if self.mode == 'forward':
            msg = self.create_joy_message(
                axis_vx=self.forward_speed,
                deadman_pressed=True,
                run_pressed=True
            )
        elif self.mode == 'rotate_ccw':
            msg = self.create_joy_message(
                axis_vw=self.turn_speed,
                deadman_pressed=True,
                run_pressed=True
            )
        elif self.mode == 'rotate_cw':
            msg = self.create_joy_message(
                axis_vw=-self.turn_speed,
                deadman_pressed=True,
                run_pressed=True
            )
        elif self.mode == 'square':
            # Execute square motion pattern
            msg = self._get_square_motion_message()
        else:
            # Default: idle
            msg = self.create_joy_message(deadman_pressed=False)
        
        self.joy_pub.publish(msg)
        
        # Stop after duration
        if self.elapsed_time >= self.duration:
            self.get_logger().info(f'Duration {self.duration}s reached. Stopping.')
            # Publish one final idle message
            idle_msg = self.create_joy_message(deadman_pressed=False)
            self.joy_pub.publish(idle_msg)
            self.timer.cancel()
    
    def _get_square_motion_message(self):
        """Generate motion for square pattern."""
        cycle_duration = 4.0 * self.duration / 10.0  # Total cycle time
        phase_duration = cycle_duration / 4.0
        
        phase = int(self.elapsed_time / phase_duration) % 4
        
        if phase == 0:
            # Move forward
            return self.create_joy_message(
                axis_vx=self.forward_speed,
                deadman_pressed=True,
                run_pressed=True
            )
        elif phase == 1:
            # Rotate counter-clockwise
            return self.create_joy_message(
                axis_vw=self.turn_speed,
                deadman_pressed=True,
                run_pressed=True
            )
        elif phase == 2:
            # Move forward
            return self.create_joy_message(
                axis_vx=self.forward_speed,
                deadman_pressed=True,
                run_pressed=True
            )
        else:
            # Rotate counter-clockwise
            return self.create_joy_message(
                axis_vw=self.turn_speed,
                deadman_pressed=True,
                run_pressed=True
            )


def main(args=None):
    rclpy.init(args=args)
    node = GamepadSimulator()
    
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
