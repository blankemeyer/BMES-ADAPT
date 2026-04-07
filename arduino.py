import serial
import serial.threaded
from serial import Serial

from abc import ABC, abstractmethod
from collections import deque
from threading import Thread

SERIAL_BAUD = 9600


class CalibrationException(Exception):
    pass


class Command(ABC):
    @abstractmethod
    def opcode(self) -> str:
        pass

    def operands(self) -> list[str]:
        return []

    def __str__(self) -> str:
        return self.opcode() + ",".join(self.operands())


class MeasureCommand(Command):
    def opcode(self) -> str:
        return "g"


class MotionCommand(Command):
    def __init__(self, duration_ms: int):
        self._duration_ms = duration_ms

    def operands(self) -> list[str]:
        return [str(self._duration_ms)]
    
class SetForce(Command):
    def __init__(self, force: float):
        self._force = force

    def operands(self) -> list[str]:
        return [str(self.force)]
    
    def opcode(self) -> str:
        return "f"



class ExtendCommand(MotionCommand):
    def __init__(self, duration_ms: int):
        super().__init__(duration_ms)

    def opcode(self) -> str:
        return "e"


class RetractCommand(MotionCommand):
    def __init__(self, duration_ms: int):
        super().__init__(duration_ms)

    def opcode(self) -> str:
        return "r"


class StopCommand(Command):
    def opcode(self) -> str:
        return "s"


class InputQueue:
    def __init__(self):
        self._deque = deque()

    def push_line(self, line: str):
        self._deque.append(line)

    def pop_line(self) -> str:
        return self._deque.popleft()


class Protocol(serial.threaded.LineReader):
    TERMINATOR = b"\n"

    def __init__(self, conn, input_queue: InputQueue):
        super().__init__()
        self._conn = conn
        self._input_queue = input_queue

    def connection_made(self, transport):
        # TODO
        super().connection_made(transport)

    def connection_lost(self, exc):
        super().connection_lost(exc)
        self._conn._notify_lost()

    def handle_line(self, line: str):
        self._input_queue.push_line(line)

    @property
    def has_connection(self) -> bool:
        return self._has_conn


class Connection:
    def __init__(self, arduino, port: str):
        self._arduino = arduino
        self._input_queue = InputQueue()

        inst = Serial(port=port, baudrate=SERIAL_BAUD)
        self._thread = serial.threaded.ReaderThread(
            inst, lambda: Protocol(self, self._input_queue)
        )
        self._thread.start()
        self._transport, self._proto = self._thread.connect()

        self._is_valid = True

    def close(self):
        self._thread.close()

    def send_command(self, command: Command):
        self._proto.write_line(str(command))

    def _notify_lost(self):
        self._is_valid = False
        self._arduino._notify_connection_lost()

    @property
    def is_valid(self) -> bool:
        return self._is_valid


class NoConnectionException(Exception):
    """
    There was an attempt to communicate with an Arduino,
    but no Arduino is connected.
    """

    pass


class Arduino:
    def __init__(self, app):
        self._app = app
        self._conn = None

    def close(self):
        self.disconnect()

    @property
    def is_connected(self) -> bool:
        self._check_connection()
        return self._conn is not None

    def _notify_connection_lost(self):
        self.disconnect()
        self._app._notify_disconnect()

    def connect(self, port: str):
        self.disconnect()
        self._connect(port)

    def _connect(self, port: str):
        self._conn = Connection(self, port)

    def disconnect(self):
        if self._conn is not None:
            self._disconnect()

    def _disconnect(self):
        self._conn.close()
        self._conn = None

    def send_command(self, command: Command):
        self._ensure_connection()
        self._conn.send_command(command)

    def _ensure_connection(self):
        self._check_connection()
        if self._conn is None:
            raise NoConnectionException()

    def _check_connection(self):
        # TODO
        return
