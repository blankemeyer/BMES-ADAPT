import logging
from typing import override

from .backend import BackendObserver
from .data import Measurement
from .state import StateKind

LOGGER = logging.getLogger(__name__)


class LogBackendObserver(BackendObserver):
    def __init__(self, obs: BackendObserver):
        self._observer = obs

    @override
    def notify_connection_made(self):
        LOGGER.info("connection made")
        self._observer.notify_connection_made()

    @override
    def notify_connection_lost(self):
        LOGGER.info("connection lost")
        self._observer.notify_connection_lost()

    @override
    def notify_measurement(self, measure: Measurement):
        LOGGER.info(f"received measurement {measure}")
        self._observer.notify_measurement(measure)

    @override
    def notify_state(self, kind: StateKind):
        LOGGER.info(f"Arduino is in state {kind}")
        self._observer.notify_state(kind)
