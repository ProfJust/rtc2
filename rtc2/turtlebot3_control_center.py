import os
import sys
import shlex
import signal
from pathlib import Path
from PyQt6.QtCore import QProcess, QTimer
from PyQt6.QtWidgets import (QApplication, QWidget, QVBoxLayout, QHBoxLayout,
    QGridLayout, QGroupBox, QLabel, QPushButton, QComboBox, QLineEdit,
    QSpinBox, QFileDialog, QPlainTextEdit, QMessageBox)

# sudo apt install pyqt6-dev-tools 
# NICHT PIP verwenden, da PyQt6.QtWidgets nicht in PyPI enthalten ist.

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
        layout.addWidget(components)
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
        layout.addWidget(maps)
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
        for name, (start, stop, status) in self.rows.items():
            allowed = name not in active and not self.closing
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
        p = QProcess(self)
        p.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        p.readyReadStandardOutput.connect(lambda: self.read_output(name, p))
        p.finished.connect(lambda code, status: self.finished(name, p, code))
        p.errorOccurred.connect(lambda error: self.process_error(name, p, error))
        self.processes[name] = p
        self.log(name, shlex.join(cmd))
        p.start(sys.executable, ['-c', 'import os,sys; os.setsid(); os.execvp(sys.argv[1], sys.argv[1:])', *args])
        self.refresh()

    def read_output(self, name, p):
        data = bytes(p.readAllStandardOutput()).decode('utf-8', errors='replace')
        if data:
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
        for name in ('Map Saver', 'Teleop', 'Nav2', 'SLAM', 'Gazebo'):
            self.stop(name)

    def closeEvent(self, event):
        if not self.processes:
            event.accept()
            return
        event.ignore()
        self.closing = True
        self.stop_all()


if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = ControlCenter()
    window.show()
    sys.exit(app.exec())
