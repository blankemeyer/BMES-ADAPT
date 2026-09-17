from .backend import Backend, BackendObserver, ObserverLife
from .command import Command

import logging
from typing import override


LOGGER = logging.getLogger(__name__)


class LogBackend(Backend):
    """
    An implementation of Backend that employs the decorator pattern to enhance
    an existing backend with log messages. In particular, a message is logged
    whenever a request is sent to the backend.
    """

    def __init__(self, backend: Backend):
        self._backend = backend

    @override
    def add_observer(self, obs: BackendObserver, life: ObserverLife):
        self._backend.add_observer(obs, life)

    @override
    def open_port(self, port_name: str):
        LOGGER.info(f"opening port {port_name}")
        self._backend.open_port(port_name)

    @override
    def close_port(self):
        LOGGER.info("closing port")
        self._backend.close_port()

    @override
    def send_command(self, cmd: Command):
        LOGGER.info(f"sending command {cmd}")
        self._backend.send_command(cmd)

    @override
    def enable_continuous_measurement(self):
        LOGGER.info("enabling continuous measurement")
        self._backend.enable_continuous_measurement()

    @override
    def disable_continuous_measurement(self):
        LOGGER.info("disabling continuous measurement")
        self._backend.disable_continuous_measurement()
