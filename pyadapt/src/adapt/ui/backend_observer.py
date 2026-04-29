from tkinter import Tk
from typing import override

from ..backend import BackendObserver
from ..data import DataProcessor, Measurement
from .event import UiEvent
from ..state import StateKind


class UiBackendObserver(BackendObserver):
    def __init__(self, root: Tk, data_proc: DataProcessor):
        self._root = root
        self._data_proc = data_proc

    @override
    def notify_connection_made(self):
        self._root.event_generate(UiEvent.CONNECTION_MADE)

    @override
    def notify_connection_lost(self):
        self._root.event_generate(UiEvent.CONNECTION_LOST)

    @override
    def notify_measurement(self, measure: Measurement):
        # DataProcessor is thread-safe, so this is OK
        self._data_proc.feed(measure)
        self._root.event_generate(UiEvent.NEW_DATA)

    @override
    def notify_state(self, kind: StateKind):
        if kind == StateKind.READY:
            self._root.event_generate(UiEvent.READY_STATE)
        else:
            # TODO
            pass


