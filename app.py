from arduino import ArduinoManager, Command, ExtendCommand, RetractCommand
from data import DataWorker, DataPoint
from export import ExportManager
from ui import Ui

import datetime
from pathlib import Path

NEWTONS_PER_LBF = 4.44822


class App:
    def __init__(self):
        self._ui = Ui(self)
        self._export_mgr = ExportManager()
        self._arduino_mgr = ArduinoManager()
        self._session_dir = Path.cwd()
        self._data_worker = DataWorker()

    def close(self):
        self._arduino_mgr.close()
        self._data_worker.close()
        self._ui.close()

    def run(self):
        self._ui.run()

    def extend_actuator(self, duration_ms: int):
        self._send_command(ExtendCommand(duration_ms))

    def retract_actuator(self, duration_ms: int):
        self._send_command(RetractCommand(duration_ms))

    def _send_command(self, command: Command):
        self._arduino_mgr.send_command(command)

    def export_all(self):
        prefix = self._export_prefix
        notes = self._ui.get_notes()        # grab the current notes text from the UI
        self._export_mgr.export_all(prefix, self._data, notes)
        self._ui.show_export_success_msg(prefix)

    @property
    def _data(self) -> list[DataPoint]:
        return self._data_worker.data

    @property
    def _export_prefix(self) -> Path:
        date = datetime.datetime.now()
        date_str = date.strftime("%Y-%m-%d_%H-%M-%S")
        return self._session_dir / date_str

    def is_collecting_data(self) -> bool:
        return self._data_worker.is_working

    def start_data_collection(self):
        self._data_worker.start()

    def stop_data_collection(self):
        self._data_worker.stop()
