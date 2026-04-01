import arduino
from arduino import Arduino
from data import DataProcessor
from export import ExportManager
import ui
from ui import Ui

import serial.tools.list_ports

import datetime
from pathlib import Path


class App:
    def __init__(self):
        # TODO
        self._data_proc = DataProcessor(lever_arm_m=0, force_area_m2=0)
        self._ui = Ui(self, ui.InitialState(have_connection=False))
        self._export_mgr = ExportManager()
        self._arduino = Arduino(self)
        self._session_dir = Path.cwd()

    def close(self):
        self._arduino.close()
        self._ui.close()

    def run(self):
        self._ui.run()

    def notify_measurement(self, measure: arduino.Measurement):
        self._data_proc.feed(measure)
        self._ui.notify_new_data(self._data_proc.data)

    def notify_connection_made(self):
        self._ui.notify_connection_made()

    def notify_connection_lost(self):
        self._ui.notify_connection_lost()

    def notify_arduino_state(self, kind: arduino.StateKind):
        self._ui.notify_arduino_state(kind)

    def connect(self, port: str):
        self._arduino.connect(port)

    def disconnect(self):
        self._arduino.disconnect()

    def extend_actuator(self, duration_ms: int):
        self._send_command(arduino.ExtendCommand(duration_ms))

    def retract_actuator(self, duration_ms: int):
        self._send_command(arduino.RetractCommand(duration_ms))

    def stop_actuator(self):
        self._send_command(arduino.StopCommand())

    def set_force(self, force: float):
        self._send_command(arduino.SetForce(force))
        # is force in pounds or newtons?

    def _send_command(self, cmd: arduino.Command):
        self._arduino.send_command(cmd)

    def export_all(self):
        prefix = self._export_prefix
        notes = self._ui.get_notes()  # grab the current notes text from the UI
        self._export_mgr.export_all(prefix, self._data_proc.data, notes)
        self._ui.show_export_success_msg(prefix)

    @property
    def serial_ports(self):
        return serial.tools.list_ports.comports(include_links=False)

    @property
    def _export_prefix(self) -> Path:
        date = datetime.datetime.now()
        date_str = date.strftime("%Y-%m-%d_%H-%M-%S")
        return self._session_dir / date_str

    def start_data_collection(self):
        self._arduino.enable_continuous_measurement()

    def stop_data_collection(self):
        self._arduino.disable_continuous_measurement()
