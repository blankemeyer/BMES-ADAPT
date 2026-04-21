from .event_loop import (
    ConnectionLostEvent,
    ConnectionMadeEvent,
    EventLoop,
    EventObserver,
    EventSink,
    IncomingLineEvent,
    QuitEvent,
)
from .open_port import OpenPort, OpenPortObserver
from .state import StateKind

from ..command import Command
from ..data import Measurement

import serial
import serial.threaded
from serial import Serial, SerialException

from abc import ABC, abstractmethod
from collections.abc import Callable
import threading
from typing import Optional, override


SERIAL_BAUD = 9600


class OpenPortError(Exception):
    pass


class NoConnectionError(Exception):
    """
    The Arduino is not connected.
    """

    pass


class StillConnectedError(Exception):
    """
    There was an attempt to shut down the Arduino while a connection is active.
    """

    pass


class ShuttingDownError(Exception):
    """
    There was an attempt to establish a new connection while the Arduino is
    shutting down.
    """

    pass


class Protocol(serial.threaded.LineReader):
    TERMINATOR = b"\r\n"

    def __init__(self, event_sink: EventSink):
        super().__init__()
        self._event_sink = event_sink

    @override
    def connection_made(self, transport):
        super().connection_made(transport)
        self._event_sink.publish(ConnectionMadeEvent())

    @override
    def connection_lost(self, exc):
        super().connection_lost(exc)
        self._event_sink.publish(ConnectionLostEvent())

    @override
    def handle_line(self, line: str):
        print(line)
        self._event_sink.publish(IncomingLineEvent(line))


class ArduinoObserver(ABC):
    @abstractmethod
    def notify_connection_made(self):
        """
        This method must not call set_observer().
        """
        pass

    @abstractmethod
    def notify_connection_lost(self):
        """
        This method must not call set_observer().
        """
        pass

    @abstractmethod
    def notify_measurement(self, measure: Measurement):
        """
        This method must not call set_observer().
        """
        pass

    @abstractmethod
    def notify_state(self, kind: StateKind):
        """
        This method must not call set_observer().
        """
        pass


class ArduinoOpenPortObserver(OpenPortObserver):
    def __init__(self, arduino: "Arduino"):
        self._arduino = arduino

    @override
    def notify_measurement(self, measure: Measurement):
        self._arduino._with_observer(lambda obs: obs.notify_measurement(measure))

    @override
    def notify_state(self, kind: StateKind):
        self._arduino._with_observer(lambda obs: obs.notify_state(kind))


class ArduinoEventObserver(EventObserver):
    def __init__(self, arduino: "Arduino"):
        self._arduino = arduino

    @override
    def notify_connection_made(self):
        self._arduino._with_observer(lambda obs: obs.notify_connection_made())

    @override
    def notify_connection_lost(self):
        self._arduino._with_observer(lambda obs: obs.notify_connection_lost())

    @override
    def notify_incoming_line(self, line: str):
        self._arduino._with_open_port(lambda op: op.handle_incoming_line(line))


class Arduino:
    def __init__(self):
        self._observer_lock = threading.Lock()
        self._observer = None
        self._open_port_lock = threading.Lock()
        self._open_port = None
        self._event_loop = EventLoop(ArduinoEventObserver(self))
        self._is_closing = False

    def __enter__(self):
        self.start()
        return self

    def __exit__(self, exc_type, exc, exc_traceback):
        self.close()

    def start(self):
        self._event_loop.start()

    def close(self):
        with self._open_port_lock:
            with self._observer_lock:
                if self._open_port is not None:
                    self._open_port.close()

                self._open_port = None

                # Unset the observer so they don't receive any more
                # notifications.
                self._observer = None
                self._event_loop.sink.publish(QuitEvent())
                # Prevent new connections from being made.
                self._is_closing = True

        self._event_loop.join()

    def set_observer(self, obs: Optional[ArduinoObserver]):
        with self._observer_lock:
            self._observer = obs

    def connect(self, port: str):
        with self._open_port_lock:
            if self._is_closing:
                # Disallow establishing a new connection while we are shutting
                # down.
                raise ShuttingDownError

        try:
            instance = Serial(port=port, baudrate=SERIAL_BAUD)
        except SerialException as e:
            raise OpenPortError from e

        reader = serial.threaded.ReaderThread(
            instance, lambda: Protocol(self._event_loop.sink)
        )
        reader.start()
        transport, proto = reader.connect()

        with self._open_port_lock:
            self._open_port = OpenPort(ArduinoOpenPortObserver(self), reader, proto)

    def disconnect(self):
        with self._open_port_lock:
            if self._open_port is None:
                raise NoConnectionError
            else:
                self._open_port.close()

            self._open_port = None

    def send_command(self, cmd: Command):
        self._with_connection(lambda op: op.send_command(cmd))

    def enable_continuous_measurement(self):
        self._with_connection(lambda op: op.enable_continuous_measurement())

    def disable_continuous_measurement(self):
        self._with_connection(lambda op: op.disable_continuous_measurement())

    def _with_connection(self, f: Callable[[OpenPort], None]):
        with self._open_port_lock:
            if self._open_port is None:
                raise NoConnectionError
            else:
                f(self._open_port)

    def _with_observer(self, f: Callable[[ArduinoObserver], None]):
        with self._observer_lock:
            if self._observer is not None:
                f(self._observer)

    def _with_open_port(self, f: Callable[[OpenPort], None]):
        with self._open_port_lock:
            if self._open_port is not None:
                f(self._open_port)
