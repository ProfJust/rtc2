import os
import json
import math
import time
import re
import base64
import sys
import shlex
import signal
from pathlib import Path
from PyQt6.QtCore import QProcess, QTimer, Qt
from PyQt6.QtGui import QPixmap, QIcon
from PyQt6.QtWidgets import (QApplication, QWidget, QVBoxLayout, QHBoxLayout,
    QGridLayout, QGroupBox, QLabel, QPushButton, QComboBox, QLineEdit,
    QSpinBox, QFileDialog, QPlainTextEdit, QMessageBox, QTabWidget, QProgressBar)


class ControlCenter(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('TurtleBot3 – ROS 2 Jazzy Control Center')
        self.resize(900, 650)
        self.processes = {}
        self.stopping = set()
        self.rows = {}
        self.closing = False
        layout = QVBoxLayout(self)

        # RTC-Logo (PNG, direkt im Quellcode eingebettet)
        logo = QPixmap()
        logo.loadFromData(base64.b64decode(
            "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"
        ), "PNG")
        self.setWindowIcon(QIcon(logo))
        header = QHBoxLayout()
        title = QLabel("TurtleBot3 Control Center")
        title.setStyleSheet("font-size: 22px; font-weight: bold;")
        header.addWidget(title)
        header.addStretch()
        self.logo_label = QLabel()
        self.logo_label.setPixmap(logo.scaled(
            157, 90, Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation))
        header.addWidget(self.logo_label)
        layout.addLayout(header)

        config = QGroupBox('Konfiguration')
        grid = QGridLayout(config)
        self.workspace = QLineEdit(str(Path.home() / 'turtlebot3_ws'))
        browse = QPushButton('Auswählen')
        browse.clicked.connect(self.choose_workspace)
        self.model = QComboBox()
        self.model.addItems(['burger', 'waffle', 'waffle_pi'])
        self.domain = QSpinBox()
        self.domain.setRange(0, 232)
        try:
            self.domain.setValue(int(os.environ.get('ROS_DOMAIN_ID', '30')))
        except ValueError:
            self.domain.setValue(30)
        self.world = QComboBox()
        self.world.addItems(['House', 'World', 'Empty World'])
        grid.addWidget(QLabel('Workspace:'), 0, 0)
        grid.addWidget(self.workspace, 0, 1, 1, 3)
        grid.addWidget(browse, 0, 4)
        grid.addWidget(QLabel('Modell:'), 1, 0)
        grid.addWidget(self.model, 1, 1)
        grid.addWidget(QLabel('ROS_DOMAIN_ID:'), 1, 2)
        grid.addWidget(self.domain, 1, 3)
        grid.addWidget(QLabel('Welt:'), 2, 0)
        grid.addWidget(self.world, 2, 1)
        layout.addWidget(config)
        self.config = config
        self.tabs = QTabWidget()
        layout.addWidget(self.tabs, 1)
        simulation = QWidget()
        sim_layout = QVBoxLayout(simulation)
        self.tabs.addTab(simulation, 'Simulation')
        components = QGroupBox('ROS-2-Komponenten')
        grid = QGridLayout(components)
        for row, name in enumerate(['Gazebo', 'Teleop', 'SLAM', 'Nav2']):
            start, stop = QPushButton('Starten'), QPushButton('Stoppen')
            status = QLabel('● Gestoppt')
            start.clicked.connect(lambda _, n=name: self.start_component(n))
            stop.clicked.connect(lambda _, n=name: self.stop(n))
            grid.addWidget(QLabel(name), row, 0)
            grid.addWidget(start, row, 1)
            grid.addWidget(stop, row, 2)
            grid.addWidget(status, row, 3)
            self.rows[name] = (start, stop, status)
        sim_layout.addWidget(components)
        maps = QGroupBox('Kartenverwaltung')
        h = QHBoxLayout(maps)
        self.map_path = QLineEdit(str(Path.home() / 'map.yaml'))
        select = QPushButton('Karte auswählen')
        select.clicked.connect(self.choose_map)
        self.save_button = QPushButton('Karte speichern')
        self.save_button.clicked.connect(self.save_map)
        h.addWidget(self.map_path, 1)
        h.addWidget(select)
        h.addWidget(self.save_button)
        sim_layout.addWidget(maps)
        sim_layout.addStretch()
        self.build_real_tab()
        self.console = QPlainTextEdit()
        self.console.setReadOnly(True)
        self.console.document().setMaximumBlockCount(4000)
        layout.addWidget(self.console, 1)
        h = QHBoxLayout()
        clear = QPushButton('Konsole löschen')
        clear.clicked.connect(self.console.clear)
        stop_all = QPushButton('Alles stoppen')
        stop_all.clicked.connect(self.stop_all)
        h.addWidget(clear)
        h.addStretch()
        h.addWidget(stop_all)
        layout.addLayout(h)
        self.refresh()

    def build_real_tab(self):
        page = QWidget()
        self.tabs.addTab(page, 'Realer Roboter')
        layout = QVBoxLayout(page)
        ssh = QGroupBox('SSH-Verbindung')
        grid = QGridLayout(ssh)
        self.host = QLineEdit()
        self.host.setPlaceholderText('z. B. 192.168.0.100')
        self.user = QLineEdit('ubuntu')
        self.ssh_start = QPushButton('SSH-Terminal öffnen')
        self.ssh_stop = QPushButton('SSH-Terminal schließen')
        self.ssh_start.clicked.connect(self.start_ssh)
        self.ssh_stop.clicked.connect(lambda: self.stop('SSH'))
        grid.addWidget(QLabel('IP / Host:'), 0, 0)
        grid.addWidget(self.host, 0, 1)
        grid.addWidget(QLabel('Benutzer:'), 1, 0)
        grid.addWidget(self.user, 1, 1)
        grid.addWidget(self.ssh_start, 2, 0)
        grid.addWidget(self.ssh_stop, 2, 1)
        layout.addWidget(ssh)
        group = QGroupBox('ROS-2-Telemetrie')
        grid = QGridLayout(group)
        self.monitor_start = QPushButton('Messwerte empfangen')
        self.monitor_stop = QPushButton('Empfang stoppen')
        self.monitor_start.clicked.connect(self.start_monitor)
        self.monitor_stop.clicked.connect(lambda: self.stop('Monitor'))
        grid.addWidget(self.monitor_start, 0, 0)
        grid.addWidget(self.monitor_stop, 0, 1)
        self.battery = QProgressBar()
        self.battery.setRange(0, 100)
        self.voltage = QLabel('— V')
        self.linear = QLabel('— m/s')
        self.angular = QLabel('— rad/s')
        self.battery_status = QLabel('Keine Daten')
        self.odom_status = QLabel('Keine Daten')
        for row, (title, widget) in enumerate([
            ('Ladezustand:', self.battery), ('Batteriespannung:', self.voltage),
            ('Batterie-Empfang:', self.battery_status), ('Linear:', self.linear),
            ('Angular:', self.angular), ('Odometrie-Empfang:', self.odom_status)], 1):
            grid.addWidget(QLabel(title), row, 0)
            grid.addWidget(widget, row, 1)
        layout.addWidget(group)
        layout.addWidget(QLabel('Bringup auf dem Roboter im SSH-Terminal starten:\n'
                                'ros2 launch turtlebot3_bringup robot.launch.py'))
        layout.addStretch()
        self.last_battery = self.last_odom = None
        self.monitor_buffer = ''
        self.telemetry_timer = QTimer(self)
        self.telemetry_timer.timeout.connect(self.check_telemetry)
        self.telemetry_timer.start(250)
        self.check_telemetry()

    def start_ssh(self):
        host, user = self.host.text().strip(), self.user.text().strip()
        if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9.:-]*', host) or not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_.-]*', user):
            QMessageBox.warning(self, 'SSH', 'Bitte gültigen Host und Benutzernamen eingeben.')
            return
        self.launch_raw('SSH', ['xterm', '-T', 'TurtleBot3 SSH', '-e', 'ssh', '-t', user + '@' + host])

    def start_monitor(self):
        if 'Gazebo' in self.processes:
            return
        self.monitor_buffer = ''
        self.last_battery = self.last_odom = None
        self.launch('Monitor', [sys.executable, str(Path(__file__).resolve()), '--monitor'])

    def check_telemetry(self):
        now = time.monotonic()
        active = 'Monitor' in self.processes and 'Monitor' not in self.stopping
        battery_ok = active and self.last_battery is not None and now - self.last_battery < 5
        odom_ok = active and self.last_odom is not None and now - self.last_odom < 2
        self.battery_status.setText('Aktuell' if battery_ok else 'Keine aktuellen Daten')
        self.odom_status.setText('Aktuell' if odom_ok else 'Keine aktuellen Daten')
        if not battery_ok:
            self.battery.setValue(0)
            self.battery.setFormat('— %')
            self.battery.setStyleSheet('')
            self.voltage.setText('— V')
        if not odom_ok:
            self.linear.setText('— m/s')
            self.angular.setText('— rad/s')

    def telemetry_line(self, line):
        try:
            d = json.loads(line)
            if d['kind'] == 'battery':
                self.last_battery = time.monotonic()
                pct = d['percentage']
                if pct is not None and 0 <= pct <= 1:
                    value = round(pct * 100)
                    self.battery.setValue(value)
                    self.battery.setFormat('%p%')
                    color = '#219653' if value > 40 else '#e6a700' if value > 20 else '#d32f2f'
                    self.battery.setStyleSheet('QProgressBar::chunk { background: ' + color + '; }')
                else:
                    self.battery.setValue(0)
                    self.battery.setFormat('— %')
                    self.battery.setStyleSheet('')
                self.voltage.setText(f"{d['voltage']:.2f} V" if d['voltage'] is not None else '— V')
            elif d['kind'] == 'odom':
                self.last_odom = time.monotonic()
                v, w = d['linear'], d['angular']
                self.linear.setText(f'{v:+.3f} m/s  ({v*100:+.1f} cm/s)' if v is not None else '— m/s')
                self.angular.setText(f'{w:+.3f} rad/s  ({math.degrees(w):+.1f} °/s)' if w is not None else '— rad/s')
        except (ValueError, KeyError, TypeError):
            self.log('Monitor', line)

    def choose_workspace(self):
        path = QFileDialog.getExistingDirectory(self, 'Workspace', self.workspace.text())
        if path:
            self.workspace.setText(path)

    def choose_map(self):
        path, _ = QFileDialog.getOpenFileName(self, 'Karte', self.map_path.text(), 'YAML (*.yaml *.yml)')
        if path:
            self.map_path.setText(path)

    def log(self, name, message):
        self.console.appendPlainText(f'[{name}] {message.rstrip()}')

    def refresh(self):
        active = self.processes
        self.config.setEnabled(not active)
        real_active = any(n in active for n in ('SSH', 'Monitor'))
        sim_active = any(n in active for n in ('Gazebo', 'Teleop', 'SLAM', 'Nav2', 'Map Saver'))
        self.ssh_start.setEnabled(not sim_active and 'SSH' not in active and not self.closing)
        self.ssh_stop.setEnabled('SSH' in active and 'SSH' not in self.stopping)
        self.monitor_start.setEnabled(not sim_active and 'Monitor' not in active and not self.closing)
        self.monitor_stop.setEnabled('Monitor' in active and 'Monitor' not in self.stopping)
        self.host.setEnabled('SSH' not in active)
        self.user.setEnabled('SSH' not in active)
        self.check_telemetry()
        for name, (start, stop, status) in self.rows.items():
            allowed = name not in active and not self.closing and not real_active
            if name != 'Gazebo':
                allowed = allowed and 'Gazebo' in active and 'Gazebo' not in self.stopping
            if name == 'SLAM':
                allowed = allowed and 'Nav2' not in active
            if name == 'Nav2':
                allowed = allowed and not any(n in active for n in ('SLAM', 'Teleop', 'Map Saver'))
            if name == 'Teleop':
                allowed = allowed and 'Nav2' not in active
            start.setEnabled(allowed)
            stop.setEnabled(name in active and name not in self.stopping)
            state = 'Gestoppt'
            color = '#777777'
            if name in active:
                state, color = ('Stoppt', '#b07800') if name in self.stopping else ('Prozess aktiv', '#16803c')
            status.setText('● ' + state)
            status.setStyleSheet('color: ' + color)
        self.save_button.setEnabled('SLAM' in active and 'SLAM' not in self.stopping and 'Map Saver' not in active and not self.closing)

    def start_component(self, name):
        world = {'House': 'turtlebot3_house.launch.py', 'World': 'turtlebot3_world.launch.py', 'Empty World': 'empty_world.launch.py'}
        commands = {
            'Gazebo': ['ros2', 'launch', 'turtlebot3_gazebo', world[self.world.currentText()]],
            'Teleop': ['ros2', 'run', 'turtlebot3_teleop', 'teleop_keyboard'],
            'SLAM': ['ros2', 'launch', 'turtlebot3_cartographer', 'cartographer.launch.py', 'use_sim_time:=True'],
            'Nav2': ['ros2', 'launch', 'turtlebot3_navigation2', 'navigation2.launch.py', 'use_sim_time:=True']}
        cmd = commands[name]
        if name == 'Nav2':
            path = Path(self.map_path.text()).expanduser().resolve()
            if not path.is_file() or path.suffix not in ('.yaml', '.yml'):
                QMessageBox.warning(self, 'Karte fehlt', 'Bitte eine vorhandene YAML-Karte auswählen.')
                return
            cmd.append('map:=' + str(path))
        self.launch(name, cmd, terminal=name == 'Teleop')

    def save_map(self):
        path, _ = QFileDialog.getSaveFileName(self, 'Karte speichern', self.map_path.text(), 'YAML (*.yaml)')
        if not path:
            return
        path = Path(path).expanduser().resolve().with_suffix('.yaml')
        prefix = path.with_suffix('')
        if any(prefix.with_suffix(ext).exists() for ext in ('.yaml', '.pgm', '.png')):
            if QMessageBox.question(self, 'Überschreiben', 'Vorhandene Kartendateien überschreiben?') != QMessageBox.StandardButton.Yes:
                return
        self.map_path.setText(str(path))
        self.launch('Map Saver', ['ros2', 'run', 'nav2_map_server', 'map_saver_cli', '-f', str(prefix), '--fmt', 'pgm', '--ros-args', '-p', 'use_sim_time:=true'])

    def launch(self, name, cmd, terminal=False):
        if name in self.processes:
            return
        setup = Path(self.workspace.text()).expanduser() / 'install/setup.bash'
        if not setup.is_file() or not Path('/opt/ros/jazzy/setup.bash').is_file():
            QMessageBox.warning(self, 'ROS-Umgebung fehlt', f'Bitte ROS Jazzy und Workspace prüfen:\n{setup}')
            return
        shell = 'source /opt/ros/jazzy/setup.bash && source ' + shlex.quote(str(setup))
        shell += ' && export TURTLEBOT3_MODEL=' + self.model.currentText()
        shell += ' ROS_DOMAIN_ID=' + str(self.domain.value())
        shell += ' && exec ' + shlex.join(cmd)
        # Ein eigener Prozessgruppenleiter ermöglicht SIGINT an ROS-Launch und Kinder.
        args = ['xterm', '-T', 'TurtleBot3 Teleop', '-e', 'bash', '-c', shell] if terminal else ['bash', '-c', shell]
        self.launch_raw(name, args)

    def launch_raw(self, name, args):
        if name in self.processes:
            return
        p = QProcess(self)
        p.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        p.readyReadStandardOutput.connect(lambda: self.read_output(name, p))
        p.finished.connect(lambda code, status: self.finished(name, p, code))
        p.errorOccurred.connect(lambda error: self.process_error(name, p, error))
        self.processes[name] = p
        self.log(name, shlex.join(args))
        p.start(sys.executable, ['-c', 'import os,sys; os.setsid(); os.execvp(sys.argv[1], sys.argv[1:])', *args])
        self.refresh()

    def read_output(self, name, p):
        data = bytes(p.readAllStandardOutput()).decode('utf-8', errors='replace')
        if name == 'Monitor':
            self.monitor_buffer += data
            while '\n' in self.monitor_buffer:
                line, self.monitor_buffer = self.monitor_buffer.split('\n', 1)
                self.telemetry_line(line)
        elif data:
            self.log(name, data)

    def process_error(self, name, p, error):
        self.log(name, p.errorString())
        if error == QProcess.ProcessError.FailedToStart:
            self.finished(name, p, -1)

    def finished(self, name, p, code):
        if self.processes.get(name) is not p:
            return
        self.read_output(name, p)
        self.log(name, f'Beendet (Exit-Code {code})')
        del self.processes[name]
        self.stopping.discard(name)
        p.deleteLater()
        if name == 'Gazebo':
            self.stop_all()
        self.refresh()
        if self.closing and not self.processes:
            QTimer.singleShot(0, self.close)

    def send_signal(self, name, p, sig):
        if self.processes.get(name) is not p:
            return
        pid = int(p.processId())
        if pid > 0:
            try:
                os.killpg(pid, sig)
            except ProcessLookupError:
                try:
                    os.kill(pid, sig)
                except ProcessLookupError:
                    pass

    def stop(self, name):
        if name not in self.processes or name in self.stopping:
            return
        if name == 'Gazebo':
            for other in list(self.processes):
                if other != name:
                    self.stop(other)
        p = self.processes[name]
        self.stopping.add(name)
        self.send_signal(name, p, signal.SIGINT)
        QTimer.singleShot(5000, lambda: self.send_signal(name, p, signal.SIGTERM))
        QTimer.singleShot(8000, lambda: self.send_signal(name, p, signal.SIGKILL))
        self.refresh()

    def stop_all(self):
        for name in ('Monitor', 'SSH', 'Map Saver', 'Teleop', 'Nav2', 'SLAM', 'Gazebo'):
            self.stop(name)

    def closeEvent(self, event):
        if not self.processes:
            event.accept()
            return
        event.ignore()
        self.closing = True
        self.stop_all()


def run_monitor():
    # ROS läuft in einem separaten Prozess mit gesourcter Jazzy-Umgebung.
    import rclpy
    from rclpy.qos import qos_profile_sensor_data
    from sensor_msgs.msg import BatteryState
    from nav_msgs.msg import Odometry

    def finite(value):
        return float(value) if math.isfinite(value) else None

    def emit(**data):
        print(json.dumps(data, allow_nan=False), flush=True)

    def battery(msg):
        emit(kind='battery', percentage=finite(msg.percentage), voltage=finite(msg.voltage))

    last = 0.0
    def odom(msg):
        nonlocal last
        now = time.monotonic()
        if now - last >= 0.1:
            last = now
            emit(kind='odom', linear=finite(msg.twist.twist.linear.x),
                 angular=finite(msg.twist.twist.angular.z))

    rclpy.init(args=[])
    node = rclpy.create_node('rtc_telemetry_monitor')
    node.create_subscription(BatteryState, '/battery_state', battery, qos_profile_sensor_data)
    node.create_subscription(Odometry, '/odom', odom, qos_profile_sensor_data)
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, rclpy.executors.ExternalShutdownException):
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    if '--monitor' in sys.argv:
        run_monitor()
        sys.exit(0)
    app = QApplication(sys.argv)
    window = ControlCenter()
    window.show()
    sys.exit(app.exec())
