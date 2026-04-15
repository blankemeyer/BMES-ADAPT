from client import Client
from export import ExportManager
import protocol
from server import Server

from collections.abc import Callable
import logging
from pathlib import Path
import threading


LOGGER = logging.getLogger(__name__)


class LogLayer(Client, Server):
    def __init__(self, server: Server):
        self._server = server
        self._client = None
        self._client_lock = threading.Lock()
        self._export_mgr = ExportManager()
        self._session_dir = Path.cwd()

    def attach_client(self, client: Client):
        with self._client_lock:
            self._client = client

        self._server.attach_client(self)

    def detach_client(self):
        self._server.detach_client()
        with self._client_lock:
            self._client = None

    def notify_measurement(self, measure: protocol.Measurement):
        LOGGER.info(f"received measurement {measure}")
        self._with_client(lambda client: client.notify_measurement(measure))

    def notify_connection_made(self):
        LOGGER.info("connection made")
        self._with_client(lambda client: client.notify_connection_made())

    def notify_connection_lost(self):
        LOGGER.info("connection lost")
        self._with_client(lambda client: client.notify_connection_lost())

    def notify_arduino_state(self, kind: protocol.StateKind):
        LOGGER.info(f"Arduino has new state {kind}")
        self._with_client(lambda client: client.notify_arduino_state(kind))

    def _with_client(self, f: Callable[[Client], None]):
        with self._client_lock:
            if self._client is not None:
                f(self._client)

    def connect(self, port: str):
        LOGGER.info(f"connecting on port {port}")
        self._server.connect(port)

    def disconnect(self):
        LOGGER.info("disconnecting")
        self._server.disconnect()

    def send_command(self, cmd: protocol.Command):
        LOGGER.info(f"sending command {cmd}")
        self._server.send_command(cmd)

    def enable_continuous_measurement(self):
        LOGGER.info("starting data collection")
        self._server.enable_continuous_measurement()

    def disable_continuous_measurement(self):
        LOGGER.info("stopping data collection")
        self._server.disable_continuous_measurement()
