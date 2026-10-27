from .serial import Writer
from .state import SetupState, State, StateContext, StateKind

from ..command import Command
from ..data import Measurement

from abc import ABC, abstractmethod
from typing import override


class OpenPortObserver(ABC):
    """
    An observer of high-level device events.

    This is not to be confused with BackendObserver, which observes backend
    events. Device events are backend events, but not all backend events are
    device events---some are connection-related events.
    """

    @abstractmethod
    def notify_measurement(self, measure: Measurement):
        """
        Notifies the observer that a measurement was received. 
        """

    @abstractmethod
    def notify_state(self, kind: StateKind):
        """
        Notifies the observer that the device's state changed. 
        """


class OpenPortContext(StateContext):
    """
    An implementation of StateContext that mediates access to the serial writer
    and OpenPortObserver.
    """

    def __init__(self, obs: OpenPortObserver, writer: Writer):
        self._observer = obs
        self._writer = writer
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
        self._writer.write_line(str(cmd))

    @override
    def notify_measurement(self, measure: Measurement):
        self._observer.notify_measurement(measure)


class NoConnectionError(Exception):
    """
    The device is not connected.
    """


class OpenPort:
    """
    Represents an open port for communication with the device.

    This type is *not* thread-safe.
    """

    def __init__(self, obs: OpenPortObserver, reader, writer: Writer):
        self._reader = reader
        self._ctx = OpenPortContext(obs, writer)

    def close(self):
        """
        Closes this port, terminating any connection.
        """
        self._reader.close()

    def send_command(self, cmd: Command):
        """
        Raises:
            NoConnectionError: The device is not connected.
        """
        self._ctx.state.send_command(self._ctx, cmd)

    def enable_continuous_measurement(self):
        """
        Raises:
            NoConnectionError: The device is not connected.
        """
        self._ctx.state.enable_continuous_measurement(self._ctx)

    def disable_continuous_measurement(self):
        """
        Raises:
            NoConnectionError: The device is not connected.
        """
        self._ctx.state.disable_continuous_measurement(self._ctx)

    def handle_incoming_line(self, line: str):
        """
        Raises:
            NoConnectionError: The device is not connected.
        """
        self._ctx.state.handle_incoming_line(self._ctx, line)
