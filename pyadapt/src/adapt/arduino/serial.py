from serial import Serial, SerialException
import serial.threaded

from abc import ABC, abstractmethod
from typing import override


SERIAL_BAUD = 9600


class ConnectError(Exception):
    def __init__(self, port: str):
        self._port = port

    @property
    def port(self) -> str:
        return self._port


class ConnectionObserver(ABC):
    @abstractmethod
    def notify_connection_made(self):
        pass

    @abstractmethod
    def notify_connection_lost(self):
        pass

    @abstractmethod
    def notify_incoming_line(self, line: str):
        pass


class Protocol(serial.threaded.LineReader):
    TERMINATOR = b"\r\n"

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
    def __init__(self, proto: Protocol):
        self._proto = proto

    def write_line(self, line: str):
        self._proto.write_line(line)


def connect(obs: ConnectionObserver, port_name: str):
    """
    Raises:
        ConnectError:
    """
    try:
        instance = Serial(port=port_name, baudrate=SERIAL_BAUD)
    except SerialException as e:
        raise ConnectError(port_name) from e

    reader = serial.threaded.ReaderThread(instance, lambda: Protocol(obs))
    reader.start()
    transport, proto = reader.connect()
    writer = Writer(proto)

    return (reader, writer)
