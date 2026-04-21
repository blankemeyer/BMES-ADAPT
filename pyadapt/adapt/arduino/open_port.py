from .state import SetupState, State, StateContext, StateKind

from ..command import Command
from ..data import Measurement

import serial.threaded

from abc import ABC, abstractmethod
import threading 
from typing import override


class OpenPortObserver(ABC):
    @abstractmethod
    def notify_measurement(self, measure: Measurement):
        pass

    @abstractmethod
    def notify_state(self, kind: StateKind):
        pass


class OpenPortContext(StateContext):
    def __init__(self, obs: OpenPortObserver, proto: serial.threaded.LineReader):
        self._observer = obs
        self._proto = proto
        self._state = SetupState()

    @property
    @override
    def state(self) -> State:
        return self._state

    @state.setter
    @override
    def state(self, state: State):
        self._state = state
        self._observer.notify_state(state.kind)

    @override
    def write_command(self, cmd: Command):
        self._proto.write_line(str(cmd))

    @override
    def notify_measurement(self, measure: Measurement):
        self._observer.notify_measurement(measure)


class OpenPort:
    def __init__(
        self,
        obs: OpenPortObserver,
        reader: serial.threaded.ReaderThread,
        proto: serial.threaded.LineReader,
    ):
        self._reader = reader
        self._ctx_lock = threading.Lock()
        self._ctx = OpenPortContext(obs, proto)

    def close(self):
        self._reader.close()

    def send_command(self, cmd: Command):
        with self._ctx_lock:
            self._ctx.state.send_command(self._ctx, cmd)

    def enable_continuous_measurement(self):
        with self._ctx_lock:
            self._ctx.state.enable_continuous_measurement(self._ctx)

    def disable_continuous_measurement(self):
        with self._ctx_lock:
            self._ctx.state.disable_continuous_measurement(self._ctx)

    def handle_incoming_line(self, line: str):
        with self._ctx_lock:
            self._ctx.state.handle_incoming_line(self._ctx, line)
