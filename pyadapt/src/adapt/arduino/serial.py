from serial import Serial, SerialException
import serial.threaded

from abc import ABC, abstractmethod
from typing import override


SERIAL_BAUD = 9600


class ConnectError(Exception):
    """
    A serial connection could not be established.
    """


class ConnectionObserver(ABC):
    """
    An observer of low-level serial port events.
    """

    @abstractmethod
    def notify_connection_made(self):
        """
        Notifies the observer that a connection was established on the serial
        port.
        """

    @abstractmethod
    def notify_connection_lost(self):
        """
        Notifies the observer that the serial connection was broken.
        """

    @abstractmethod
    def notify_incoming_line(self, line: str):
        """
        Notifies the observer of incoming text data from the serial port.
        """


class Protocol(serial.threaded.LineReader):
    TERMINATOR = b"\r\n"

    # To decouple the serial reader from the other backend classes, we delegate
    # everything to an observer. (The concrete class is
    # EventContextConnectionObserver, defined in event_loop.py, which publishes
    # the appropriate events to the event loop.)

    def __init__(self, obs: ConnectionObserver):
        super().__init__()
        self._observer = obs

    @override
    def connection_made(self, transport):
        super().connection_made(transport)
        self._observer.notify_connection_made()

    @override
    def connection_lost(self, exc):
        super().connection_lost(exc)
        self._observer.notify_connection_lost()

    @override
    def handle_line(self, line: str):
        self._observer.notify_incoming_line(line)


class Writer:
    """
    Provides a means to write to the serial port.
    """

    def __init__(self, proto: Protocol):
        self._proto = proto

    def write_line(self, line: str):
        """
        Writes a text line to the serial port.
        """
        self._proto.write_line(line)


def connect(obs: ConnectionObserver, port_name: str):
    """
    Attempts to establish a connection with the serial port.

    Raises:
        ConnectError: A serial device could not be found, or configuration
                        failed.
    """
    try:
        instance = Serial(port=port_name, baudrate=SERIAL_BAUD)
    except SerialException as e:
        raise ConnectError from e

    reader = serial.threaded.ReaderThread(instance, lambda: Protocol(obs))
    reader.start()
    transport, proto = reader.connect()
    writer = Writer(proto)

    return (reader, writer)
