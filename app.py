from arduino import (
    Arduino,
    Command,
    ExtendCommand,
    RetractCommand,
    StopCommand,
    SetForce,
)
from data import Data, DataProcessor
from export import ExportManager
import ui
from ui import Ui

import serial.tools.list_ports

import datetime
from pathlib import Path

NEWTONS_PER_LBF = 4.44822

# TODO
DEFAULT_LEVER_ARM_M = 0
DEFAULT_FORCE_AREA_M2 = 0


class App:
    def __init__(self):
        self._ui = Ui(self, ui.InitialState(have_connection=False))
        self._export_mgr = ExportManager()
        self._arduino = Arduino(self)
        self._session_dir = Path.cwd()
        # TODO
        self._data_proc = DataProcessor(
            lever_arm_m=DEFAULT_LEVER_ARM_M, force_area_m2=DEFAULT_FORCE_AREA_M2
        )

    def close(self):
        self._arduino.close()
        self._ui.close()

    def run(self):
        self._ui.run()

    def _notify_disconnect(self):
        self._ui.notify_disconnect()

    def connect(self, port: str):
        self._arduino.connect(port)
        self._ui.notify_connect()

    def disconnect(self):
        self._arduino.disconnect()
        self._ui.notify_disconnect()

    def extend_actuator(self, duration_ms: int):
        self._send_command(ExtendCommand(duration_ms))

    def retract_actuator(self, duration_ms: int):
        self._send_command(RetractCommand(duration_ms))

    def stop_actuator(self):
        self._send_command(StopCommand())

    def set_force(self, force: float):
        self._send_command(SetForce(force))
        # is force in pounds or newtons?

    def _send_command(self, command: Command):
        self._arduino.send_command(command)

    def export_all(self):
        prefix = self._export_prefix
        notes = self._ui.get_notes()  # grab the current notes text from the UI
        self._export_mgr.export_all(prefix, self._data, notes)
        self._ui.show_export_success_msg(prefix)

    @property
    def serial_ports(self):
        return serial.tools.list_ports.comports(include_links=False)

    @property
    def _data(self) -> Data:
        return self._data_proc.data

    @property
    def _export_prefix(self) -> Path:
        date = datetime.datetime.now()
        date_str = date.strftime("%Y-%m-%d_%H-%M-%S")
        return self._session_dir / date_str

    @property
    def is_collecting_data(self) -> bool:
        # TODO
        return False

    def start_data_collection(self):
        # TODO
        pass

    def stop_data_collection(self):
        # TODO
        pass
