
#!/usr/bin/env python3
# ROS 2 Jazzy - TurtleBot3 Gamepad Controller
# Gamepad-Steuerung mit Vibrationsfeedback bei Hindernissen
# Benötigt: rclpy, pygame, sensor_msgs, geometry_msgs
# usage: $ ros2 launch turtlebot3_gazebo turtlebot3_world.launch.py

import math
import pygame
import rclpy

from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data

from geometry_msgs.msg import TwistStamped
from sensor_msgs.msg import LaserScan


class TurtleBot3Gamepad(Node):

    def __init__(self):
        super().__init__('turtlebot3_gamepad')

        # --------------------------------------------------
        # Parameter
        # --------------------------------------------------
        self.MAX_LINEAR = 0.20       # m/s
        self.MAX_ANGULAR = 1.50      # rad/s
        self.MIN_DISTANCE = 0.20     # m
        self.DEADZONE = 0.12
        self.RATE_HZ = 20.0

        # Hama-Controller
        self.AXIS_LINEAR = 1         # linker Stick Y
        self.AXIS_ANGULAR = 0        # linker Stick X

        # Überwachungsbereich vor dem Roboter
        self.FRONT_ANGLE = math.radians(45.0)

        # --------------------------------------------------
        # ROS 2 Publisher und Subscriber
        # --------------------------------------------------
        self.publisher = self.create_publisher(
            TwistStamped,
            '/cmd_vel',
            10
        )

        self.subscription = self.create_subscription(
            LaserScan,
            '/scan',
            self.scan_callback,
            qos_profile_sensor_data
        )

        # --------------------------------------------------
        # pygame / Gamepad initialisieren
        # --------------------------------------------------
        pygame.init()
        pygame.joystick.init()

        if pygame.joystick.get_count() == 0:
            raise RuntimeError("Kein Gamepad gefunden!")

        self.gamepad = pygame.joystick.Joystick(0)
        self.gamepad.init()

        self.get_logger().info(
            f"Gamepad: {self.gamepad.get_name()}"
        )

        self.get_logger().info(
            f"Anzahl Achsen: {self.gamepad.get_numaxes()}"
        )

        if self.gamepad.get_numaxes() <= max(
            self.AXIS_LINEAR, self.AXIS_ANGULAR
        ):
            raise RuntimeError(
                "Gamepad hat nicht genügend Achsen!"
            )

        # Prüfen, ob Vibrationsmotor unterstützt wird
        self.rumble_supported = False

        try:
            self.rumble_supported = self.gamepad.rumble(
                0.0, 0.0, 0
            )
        except (pygame.error, AttributeError):
            pass

        if not self.rumble_supported:
            self.get_logger().warning(
                "Gamepad unterstützt kein Rumble über pygame."
            )

        # --------------------------------------------------
        # Zustandsvariablen
        # --------------------------------------------------
        self.min_distance = float('inf')
        self.obstacle_detected = False
        self.last_scan_time = None
        self.rumble_active = False

        # Timer für Gamepad-Abfrage
        self.timer = self.create_timer(
            1.0 / self.RATE_HZ,
            self.timer_callback
        )

        self.get_logger().info(
            "Gamepad Controller gestartet"
        )

    # ------------------------------------------------------
    # Callback: Laserscanner
    # ------------------------------------------------------
    def scan_callback(self, msg):
        # print("Scan-Callback aufgerufen")

        distances = []

        for i, distance in enumerate(msg.ranges):

            angle = msg.angle_min + i * msg.angle_increment

            # Winkel auf [-pi, pi] normieren
            angle = math.atan2(
                math.sin(angle),
                math.cos(angle)
            )

            # Nur vorderen Bereich betrachten
            if abs(angle) > self.FRONT_ANGLE:
                continue

            # Ungültige Messwerte ignorieren
            if not math.isfinite(distance):
                continue

            if distance < msg.range_min:
                continue

            if distance > msg.range_max:
                continue

            distances.append(distance)

        if distances:
            self.min_distance = min(distances)
        else:
            self.min_distance = float('inf')

        print(f"Minimale Distanz: {self.min_distance:.2f} m")

        self.obstacle_detected = (
            self.min_distance < self.MIN_DISTANCE
            
        )

        self.last_scan_time = self.get_clock().now()

    # ------------------------------------------------------
    # Deadzone für Analogsticks
    # ------------------------------------------------------
    def apply_deadzone(self, value):

        if abs(value) < self.DEADZONE:
            return 0.0

        return value

    # ------------------------------------------------------
    # Gamepad abfragen und Geschwindigkeit senden
    # ------------------------------------------------------
    def timer_callback(self):

        # pygame-Ereignisse aktualisieren
        pygame.event.pump()

        # Stickwerte lesen
        axis_linear = self.gamepad.get_axis(
            self.AXIS_LINEAR
        )

        axis_angular = self.gamepad.get_axis(
            self.AXIS_ANGULAR
        )

        axis_linear = self.apply_deadzone(axis_linear)
        axis_angular = self.apply_deadzone(axis_angular)

        # Geschwindigkeiten berechnen
        # Stick nach oben liefert normalerweise -1
        linear = -axis_linear * self.MAX_LINEAR
        angular = -axis_angular * self.MAX_ANGULAR

        # Prüfen, ob Laserscan aktuell ist
        scan_valid = False

        if self.last_scan_time is not None:
            age = (
                self.get_clock().now() -
                self.last_scan_time
            ).nanoseconds / 1e9

            scan_valid = 0.0 <= age < 1.0

        # Vibrationsfeedback
        warning = (
            not scan_valid or self.obstacle_detected
        )

        self.set_rumble(warning)

        # Sicherheitsfunktion:
        # Vorwärtsfahrt bei Hindernis oder fehlendem Scan
        # unterbinden. Rückwärtsfahrt bleibt möglich.
        if warning and linear > 0.0:
            linear = 0.0

        # TwistStamped-Nachricht erzeugen
        msg = TwistStamped()

        msg.header.stamp = self.get_clock().now().to_msg()
        msg.header.frame_id = 'base_link'

        msg.twist.linear.x = linear
        msg.twist.angular.z = angular

        # Geschwindigkeit publizieren
        self.publisher.publish(msg)

    # ------------------------------------------------------
    # Gamepad-Vibration
    # ------------------------------------------------------
    def set_rumble(self, active):

        if not self.rumble_supported:
            return

        # Nur bei Zustandsänderung schalten
        if active == self.rumble_active:
            return

        try:
            if active:
                # low_frequency, high_frequency, duration_ms
                success = self.gamepad.rumble(
                    0.7, 0.9, 0
                )
                self.rumble_active = bool(success)

            else:
                self.gamepad.stop_rumble()
                self.rumble_active = False

        except pygame.error as error:
            self.get_logger().warning(
                f"Rumble Fehler: {error}"
            )
            self.rumble_supported = False

    # ------------------------------------------------------
    # Roboter stoppen
    # ------------------------------------------------------
    def stop_robot(self):

        msg = TwistStamped()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.header.frame_id = 'base_link'

        self.publisher.publish(msg)

        if self.rumble_supported:
            try:
                self.gamepad.stop_rumble()
            except pygame.error:
                pass


# ----------------------------------------------------------
# Hauptprogramm
# ----------------------------------------------------------
def main(args=None):

    rclpy.init(args=args)
    node = None

    try:
        node = TurtleBot3Gamepad()
        rclpy.spin(node)

    except KeyboardInterrupt:
        print("Programm beendet")

    finally:
        if node is not None:
            node.stop_robot()
            node.destroy_node()

        pygame.quit()

        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
