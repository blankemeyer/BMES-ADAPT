import arduino
from arduino import Arduino
from data import DataProcessor
from export import ExportManager
import ui
from ui import Ui

import serial.tools.list_ports

import datetime
import logging
from pathlib import Path
import threading


LOGGER = logging.getLogger(__name__)


class App:
    def __init__(self):
        self._ui_lock = threading.Lock()
        # TODO
        self._data_proc = DataProcessor(lever_arm_m=0, force_area_m2=0)
        self._ui = Ui(self, ui.InitialState(have_connection=False))
        self._export_mgr = ExportManager()
        self._arduino = Arduino(self)
        self._session_dir = Path.cwd()

    def run(self):
        self._arduino.start()
        self._ui.run()
        self._arduino.close()

    def notify_measurement(self, measure: arduino.Measurement):
        LOGGER.info(f"received measurement {measure}")
        self._data_proc.feed(measure)
        self._with_ui(lambda ui: ui.notify_new_data())

    def notify_connection_made(self):
        LOGGER.info("connection made")
        self._with_ui(lambda ui: ui.notify_connection_made())

    def notify_connection_lost(self):
        LOGGER.info("connection lost")
        self._with_ui(lambda ui: ui.notify_connection_lost())

    def notify_arduino_state(self, kind: arduino.StateKind):
        LOGGER.info(f"Arduino has new state {kind}")
        self._with_ui(lambda ui: ui.notify_arduino_state(kind))

    def detach_ui(self):
        with self._ui_lock:
            self._ui = None

    def clear_data(self):
        LOGGER.info("clearing data")
        self._data_proc.clear()

    def request_connect(self, port: str):
        LOGGER.info(f"requested to connect on port {port}")
        self._arduino.request_connect(port)

    def request_disconnect(self):
        LOGGER.info("disconnect requested")
        self._arduino.request_disconnect()

    def extend_actuator(self, duration_ms: int):
        LOGGER.info(f"requested to extend actuator for {duration_ms} ms")
        self._arduino.send_command(arduino.ExtendCommand(duration_ms))

    def retract_actuator(self, duration_ms: int):
        LOGGER.info(f"requested to retract actuator for {duration_ms} ms")
        self._arduino.send_command(arduino.RetractCommand(duration_ms))

    def stop_actuator(self):
        LOGGER.info("requested to stop actuator")
        self._arduino.send_command(arduino.StopCommand())

    def set_force(self, force: float):
        LOGGER.info(f"requested to set force to {force} lb")
        self._arduino.send_command(arduino.SetForce(force))
        # is force in pounds or newtons?

    def _with_ui(self, f):
        with self._ui_lock:
            if self._ui is not None:
                f(self._ui)

    def export_all(self):
        prefix = self._export_prefix
        notes = self._ui.get_notes()  # grab the current notes text from the UI
        self._export_mgr.export_all(prefix, self._data_proc.data, notes)
        self._ui.show_export_success_msg(prefix)

    @property
    def data(self):
        return self._data_proc.data

    @property
    def serial_ports(self):
        return serial.tools.list_ports.comports(include_links=False)

    @property
    def _export_prefix(self) -> Path:
        date = datetime.datetime.now()
        date_str = date.strftime("%Y-%m-%d_%H-%M-%S")
        return self._session_dir / date_str

    def start_data_collection(self):
        LOGGER.info("starting data collection")
        self._data_proc.clear()
        self._arduino.enable_continuous_measurement()

    def stop_data_collection(self):
        LOGGER.info("stopping data collection")
        self._arduino.disable_continuous_measurement()
