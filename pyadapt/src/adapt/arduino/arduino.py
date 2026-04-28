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
from .observer import ArduinoObserver, ObserverLife

from ..command import Command


class Arduino:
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

    def add_observer(self, obs: ArduinoObserver, life: ObserverLife):
        self._event_loop.sink.publish(AddObserverEvent(obs, life))

    def open_port(self, port_name: str):
        """
        Args:
            port_name: The name of the port to open.
        """
        self._event_loop.sink.publish(OpenPortEvent(port_name))

    def close_port(self):
        self._event_loop.sink.publish(ClosePortEvent())

    def send_command(self, cmd: Command):
        self._event_loop.sink.publish(SendCommandEvent(cmd))

    def enable_continuous_measurement(self):
        self._event_loop.sink.publish(EnableContinuousMeasurementEvent())

    def disable_continuous_measurement(self):
        self._event_loop.sink.publish(DisableContinuousMeasurementEvent())
