from .event_loop import (
    AddObserverEvent,
    ClosePortEvent,
    DisableContinuousMeasurementEvent,
    EnableContinuousMeasurementEvent,
    EventLoop,
    OpenPortEvent,
    QuitEvent,
    SendCommandEvent,
)

from ..backend import Backend, BackendObserver, ObserverLife
from ..command import Command

from typing import override


class ArduinoBackend(Backend):
    def __init__(self):
        self._event_loop = EventLoop()

    def __enter__(self):
        self.start()
        return self

    def __exit__(self, exc_type, exc, exc_traceback):
        self.close()

    def start(self):
        self._event_loop.start()

    def close(self):
        self._event_loop.sink.publish(QuitEvent())
        self._event_loop.join()

    @override
    def add_observer(self, obs: BackendObserver, life: ObserverLife):
        self._event_loop.sink.publish(AddObserverEvent(obs, life))

    @override
    def open_port(self, port_name: str):
        self._event_loop.sink.publish(OpenPortEvent(port_name))

    @override
    def close_port(self):
        self._event_loop.sink.publish(ClosePortEvent())

    @override
    def send_command(self, cmd: Command):
        self._event_loop.sink.publish(SendCommandEvent(cmd))

    @override
    def enable_continuous_measurement(self):
        self._event_loop.sink.publish(EnableContinuousMeasurementEvent())

    @override
    def disable_continuous_measurement(self):
        self._event_loop.sink.publish(DisableContinuousMeasurementEvent())
