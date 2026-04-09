import arduino
from arduino import Arduino
from driver import Driver
from export import ExportManager

import serial.tools.list_ports

from collections.abc import Callable
import datetime
import logging
from pathlib import Path
import threading


LOGGER = logging.getLogger(__name__)


class App:
    def __init__(self):
        self._driver = None
        self._driver_lock = threading.Lock()
        self._export_mgr = ExportManager()
        self._arduino = Arduino(self)
        self._session_dir = Path.cwd()

    def __enter__(self):
        self.start()

    def __exit__(self, exc_type, exc, exc_traceback):
        self.close()

    def start(self):
        self._arduino.start()

    def close(self):
        self._arduino.close()

    def attach_driver(self, driver: Driver):
        with self._driver_lock:
            self._driver = driver

    def detach_driver(self):
        with self._driver_lock:
            self._driver = None

    def notify_measurement(self, measure: arduino.Measurement):
        LOGGER.info(f"received measurement {measure}")
        self._with_driver(lambda drv: drv.notify_measurement(measure))

    def notify_connection_made(self):
        LOGGER.info("connection made")
        self._with_driver(lambda drv: drv.notify_connection_made())

    def notify_connection_lost(self):
        LOGGER.info("connection lost")
        self._with_driver(lambda drv: drv.notify_connection_lost())

    def notify_arduino_state(self, kind: arduino.StateKind):
        LOGGER.info(f"Arduino has new state {kind}")
        self._with_driver(lambda drv: drv.notify_arduino_state(kind))

    def connect(self, port: str):
        LOGGER.info(f"connecting on port {port}")
        self._arduino.connect(port)

    def disconnect(self):
        LOGGER.info("disconnecting")
        self._arduino.disconnect()

    def extend_actuator(self, duration_ms: int):
        LOGGER.info(f"extending actuator for {duration_ms} ms")
        self._arduino.send_command(arduino.ExtendCommand(duration_ms))

    def retract_actuator(self, duration_ms: int):
        LOGGER.info(f"retracting actuator for {duration_ms} ms")
        self._arduino.send_command(arduino.RetractCommand(duration_ms))

    def stop_actuator(self):
        LOGGER.info("stopping actuator")
        self._arduino.send_command(arduino.StopCommand())

    def set_force(self, force: float):
        LOGGER.info(f"setting force to {force} lb")
        self._arduino.send_command(arduino.SetForce(force))
        # is force in pounds or newtons?

    def _with_driver(self, f: Callable[[Driver], None]):
        with self._driver_lock:
            if self._driver is not None:
                f(self._driver)

    def export_all(self):
        prefix = self._export_prefix
        notes = self._driver.get_notes()  # grab the current notes text from the UI
        self._export_mgr.export_all(prefix, self._data_proc.data, notes)
        self._driver.show_export_success_msg(prefix)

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
        self._arduino.enable_continuous_measurement()

    def stop_data_collection(self):
        LOGGER.info("stopping data collection")
        self._arduino.disable_continuous_measurement()
