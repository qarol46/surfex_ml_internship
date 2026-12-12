import sys
import threading

import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile
from geometry_msgs.msg import Twist
from std_msgs.msg import Float64

if sys.platform == 'win32':
    import msvcrt
else:
    import select
    import termios
    import tty

HELP_MSG = """
Управление роботом asump
------------------------
Движение:
   u    i    o
   j    k    l
   m    ,    .

k — стоп, отпускание клавиши тоже останавливает робота.

Щётки (двигаются синхронно):
   b : опустить щётки (рабочее положение)
   n : поднять щётки (транспортное положение)

Скорость:
   q/z : увеличить/уменьшить обе скорости на 10%
   w/x : только линейную
   e/c : только угловую

CTRL-C — выход
"""

MOVE_BINDINGS = {
    'i': (1.0, 0.0),
    'o': (1.0, -1.0),
    'j': (0.0, 1.0),
    'l': (0.0, -1.0),
    'u': (1.0, 1.0),
    ',': (-1.0, 0.0),
    '.': (-1.0, 1.0),
    'm': (-1.0, -1.0),
}

SPEED_BINDINGS = {
    'q': (1.1, 1.1),
    'z': (0.9, 0.9),
    'w': (1.1, 1.0),
    'x': (0.9, 1.0),
    'e': (1.0, 1.1),
    'c': (1.0, 0.9),
}


class TeleopNode(Node):
    def __init__(self):
        super().__init__('asump_teleop')

        self.declare_parameter('speed', 0.5)
        self.declare_parameter('turn', 1.0)
        self.declare_parameter('brush_down_position', -1.855)
        self.declare_parameter('brush_up_position', 0.0)
        self.declare_parameter('publish_rate', 20.0)
        self.declare_parameter('key_timeout', 0.6)

        self.speed = self.get_parameter('speed').value
        self.turn = self.get_parameter('turn').value
        self.brush_down = self.get_parameter('brush_down_position').value
        self.brush_up = self.get_parameter('brush_up_position').value

        qos = QoSProfile(depth=10)
        self.cmd_vel_pub = self.create_publisher(Twist, 'cmd_vel', qos)
        self.left_brush_pub = self.create_publisher(Float64, 'left_brush_cmd', qos)
        self.right_brush_pub = self.create_publisher(Float64, 'right_brush_cmd', qos)

        self._linear = 0.0
        self._angular = 0.0
        self._brush_position = self.brush_up
        self._lock = threading.Lock()

        rate = self.get_parameter('publish_rate').value
        self.create_timer(1.0 / rate, self._publish)

    def set_motion(self, linear, angular):
        with self._lock:
            self._linear = linear
            self._angular = angular

    def set_brushes_down(self):
        with self._lock:
            if self._brush_position != self.brush_down:
                self._brush_position = self.brush_down
                self.get_logger().info(
                    'Щётки опущены (%.3f рад)' % self.brush_down)

    def set_brushes_up(self):
        with self._lock:
            if self._brush_position != self.brush_up:
                self._brush_position = self.brush_up
                self.get_logger().info(
                    'Щётки подняты (%.3f рад)' % self.brush_up)

    def update_speed(self, speed_factor, turn_factor):
        with self._lock:
            self.speed *= speed_factor
            self.turn *= turn_factor
        self.get_logger().info(
            'Скорость: линейная %.2f м/с, угловая %.2f рад/с'
            % (self.speed, self.turn))

    def _publish(self):
        with self._lock:
            linear = self._linear
            angular = self._angular
            brush_position = self._brush_position
            speed = self.speed
            turn = self.turn

        twist = Twist()
        twist.linear.x = linear * speed
        twist.angular.z = angular * turn
        self.cmd_vel_pub.publish(twist)

        # Команды обеим щёткам публикуются вместе в каждом цикле —
        # движение синхронно, а команда не теряется при рестарте моста.
        cmd = Float64()
        cmd.data = brush_position
        self.left_brush_pub.publish(cmd)
        self.right_brush_pub.publish(cmd)

    def stop(self):
        self.set_motion(0.0, 0.0)
        self._publish()


def get_key(settings, timeout):
    if sys.platform == 'win32':
        if msvcrt.kbhit():
            return msvcrt.getwch()
        return ''
    tty.setraw(sys.stdin.fileno())
    rlist, _, _ = select.select([sys.stdin], [], [], timeout)
    key = sys.stdin.read(1) if rlist else ''
    termios.tcsetattr(sys.stdin, termios.TCSADRAIN, settings)
    return key


def main(args=None):
    if sys.platform != 'win32' and not sys.stdin.isatty():
        print('Нода требует интерактивный терминал для чтения клавиш.')
        return

    settings = None
    if sys.platform != 'win32':
        settings = termios.tcgetattr(sys.stdin)

    rclpy.init(args=args)
    node = TeleopNode()
    key_timeout = node.get_parameter('key_timeout').value

    spin_thread = threading.Thread(target=rclpy.spin, args=(node,), daemon=True)
    spin_thread.start()

    print(HELP_MSG)
    print('Текущая скорость: линейная %.2f м/с, угловая %.2f рад/с'
          % (node.speed, node.turn))

    try:
        while True:
            key = get_key(settings, key_timeout)
            if key in MOVE_BINDINGS:
                linear, angular = MOVE_BINDINGS[key]
                node.set_motion(linear, angular)
            elif key in SPEED_BINDINGS:
                speed_factor, turn_factor = SPEED_BINDINGS[key]
                node.update_speed(speed_factor, turn_factor)
            elif key == 'b':
                node.set_brushes_down()
            elif key == 'n':
                node.set_brushes_up()
            else:
                node.set_motion(0.0, 0.0)
                if key == '\x03':
                    break
    except Exception as e:
        print(e)
    finally:
        node.stop()
        if sys.platform != 'win32':
            termios.tcsetattr(sys.stdin, termios.TCSADRAIN, settings)
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
