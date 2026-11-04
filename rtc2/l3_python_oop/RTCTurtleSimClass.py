
import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
from turtlesim.msg import Pose
from math import atan2, sqrt, pi


class RTCTurtleSimClass(Node):

    def __init__(self, turtleName='turtle1'):
        super().__init__('controller_node' + turtleName)

        # Attribute der Klasse
        self.pose = Pose()
        self.goal = Pose()
        self.vel_msg = Twist()
        self.objektname = turtleName
        self.pose_received = False

        # Publisher
        self.velocity_publisher = self.create_publisher(
            Twist,
            f'/{turtleName}/cmd_vel',
            10
        )

        # Subscriber
        self.pose_subscriber = self.create_subscription(
            Pose,
            f'/{turtleName}/pose',
            self.update_pose,
            10
        )

        self.get_logger().info("TurtleBot Controller gestartet")

    def start_info(self):
        self.get_logger().info(
            f"Start Pose: {self.pose.x:.2f}, {self.pose.y:.2f}"
        )
        self.get_logger().info(
            f"Goal: {self.goal.x:.2f}, {self.goal.y:.2f}"
        )
        self.get_logger().info(
            f"Distance: {self.euclidean_distance():.2f}"
        )
        self.get_logger().info(
            f"Steering Angle: {self.steering_angle():.2f}"
        )
        input("Enter drücken zum Starten...")

    def getGoalFromUser(self):
        print(self.objektname)

        while True:
            try:
                x = float(input("Set your x goal: "))
                y = float(input("Set your y goal: "))

                if not (0.0 <= x <= 11.0 and
                        0.0 <= y <= 11.0):
                    print("Ziel muss im Bereich 0 bis 11 liegen.")
                    continue

                self.goal.x = x
                self.goal.y = y
                break

            except ValueError:
                print("Bitte gültige Zahlen eingeben.")

    def update_pose(self, data):
        """Callback für das Topic /turtle1/pose."""
        self.pose = data
        self.pose_received = True

    def euclidean_distance(self):
        return sqrt(
            (self.goal.x - self.pose.x)**2 +
            (self.goal.y - self.pose.y)**2
        )

    def set_linear_vel(self, constant=0.5, lin_max=1.0):
        lin_vel = constant * self.euclidean_distance()
        self.vel_msg.linear.x = min(lin_vel, lin_max)
        self.vel_msg.linear.y = 0.0
        self.vel_msg.linear.z = 0.0

    def steering_angle(self):
        return atan2(
            self.goal.y - self.pose.y,
            self.goal.x - self.pose.x
        )

    def set_angular_vel(self, constant=3.0, ang_vel_max=1.5):
        angle_error = self.steering_angle() - self.pose.theta

        # Winkel auf [-pi, pi] normieren
        angle_error = (angle_error + pi) % (2 * pi) - pi

        ang_vel = constant * angle_error

        # Positive und negative Geschwindigkeit begrenzen
        ang_vel = max(-ang_vel_max,
                      min(ang_vel, ang_vel_max))

        self.vel_msg.angular.z = ang_vel
        self.vel_msg.angular.x = 0.0
        self.vel_msg.angular.y = 0.0

    def stop_robot(self):
        self.get_logger().info("Goal reached - Stop Robot")

        self.vel_msg.linear.x = 0.0
        self.vel_msg.angular.z = 0.0

        self.velocity_publisher.publish(self.vel_msg)

    def is_goal_reached(self, distance_tolerance=0.1):
        return self.euclidean_distance() < distance_tolerance

    def pose_speed_info(self):
        self.get_logger().info(
            f"Pose: {self.pose.x:.2f}, {self.pose.y:.2f} | "
            f"Speed: {self.vel_msg.linear.x:.2f} | "
            f"Omega: {self.vel_msg.angular.z:.2f}"
        )

    def move2goal(self):
        """Bewegt die Turtle zum Ziel."""

        # Auf erste Pose-Nachricht warten
        while rclpy.ok() and not self.pose_received:
            rclpy.spin_once(self, timeout_sec=0.1)

        # Hauptschleife
        while rclpy.ok() and not self.is_goal_reached():

            # Neue Pose empfangen
            rclpy.spin_once(self, timeout_sec=0.1)

            # Geschwindigkeiten berechnen
            self.set_linear_vel()
            self.set_angular_vel()

            # Geschwindigkeit veröffentlichen
            self.velocity_publisher.publish(self.vel_msg)

            # Debug-Information
            self.pose_speed_info()

        self.stop_robot()


def main(args=None):
    rclpy.init(args=args)

    turtle = RTCTurtleSimClass('turtle1')

    try:
        # Erste Pose empfangen
        while rclpy.ok() and not turtle.pose_received:
            rclpy.spin_once(turtle, timeout_sec=0.1)

        turtle.getGoalFromUser()
        turtle.start_info()
        turtle.move2goal()

    except KeyboardInterrupt:
        turtle.get_logger().info("Programm abgebrochen")

    finally:
        turtle.stop_robot()
        turtle.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
