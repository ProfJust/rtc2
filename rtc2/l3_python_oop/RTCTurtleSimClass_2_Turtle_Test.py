
# ROS 2 Jazzy
# ----------------------------
# usage:        $1 ros2 run turtlesim turtlesim_node
# 2te Turtle spawnen:   
# $2 ros2 service call /spawn turtlesim/srv/Spawn "{x: 5.0, y: 5.0, theta: 0.0, name: 'turtle2'}"
# usage: run this script in another terminal

import rclpy
from RTCTurtleSimClass import RTCTurtleSimClass


def main(args=None):
    # ROS 2 initialisieren
    rclpy.init(args=args)

    turtle1 = None
    turtle2 = None

    try:
        # Erste Turtle
        turtle1 = RTCTurtleSimClass('turtle1')

        # Auf erste Pose-Nachricht warten
        while rclpy.ok() and not turtle1.pose_received:
            rclpy.spin_once(turtle1, timeout_sec=0.1)

        turtle1.getGoalFromUser()
        turtle1.start_info()
        turtle1.move2goal()

        # Zweite Turtle
        turtle2 = RTCTurtleSimClass('turtle2')

        # Auf erste Pose-Nachricht warten
        while rclpy.ok() and not turtle2.pose_received:
            rclpy.spin_once(turtle2, timeout_sec=0.1)

        turtle2.getGoalFromUser()
        turtle2.start_info()
        turtle2.move2goal()

    except KeyboardInterrupt:
        print("Programm abgebrochen")

    finally:
        for turtle in (turtle1, turtle2):
            if turtle is not None:
                turtle.stop_robot()
                turtle.destroy_node()

        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
