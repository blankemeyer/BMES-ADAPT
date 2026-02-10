from abc import ABC, abstractmethod
import serial
from serial import Serial, threaded as serial_threaded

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


class LineSerial(serial_threaded.LineReader):
    TERMINATOR = b"\n"

    def __init__(self):
        super().__init__()
        self._connected = False

    def connection_made(self, transport):
        self._connected = True

    def connection_lost(self, exc):
        self._connected = False


class Arduino:
    def __init__(self, port: str):
        conn = Serial(port=port, baudrate=SERIAL_BAUD, timeout=1)
        self._proto = serial.ReaderThread(conn, LineSerial)

    def close(self):
        self._proto.close()

    def send_command(self, command: Command):
        self._proto.write_line(str(command))

    def recv_measurement(self):
        resp = self._proto.readline().decode("utf-8")
        return map(float, resp.strip().split(","))


class NoArduinoException(Exception):
    """
    There was an attempt to communicate with an Arduino,
    but no Arduino is connected.
    """

    pass


class ArduinoManager:
    def __init__(self):
        self._arduino = None

    def close(self):
        self.disconnect()

    @property
    def is_connected(self) -> bool:
        self._check_connection()
        return self._arduino is not None

    def connect(self, port: str):
        self.disconnect()
        self._connect(port)

    def _connect(self, port: str):
        self._arduino = Arduino(port)

    def disconnect(self):
        if self._arduino is not None:
            self._disconnect()

    def _disconnect(self):
        self._arduino.close()
        self._arduino = None

    def send_command(self, command: Command):
        self._ensure_connection()
        self._arduino.send_command(command)

    def _ensure_connection(self):
        self._check_connection()
        if self._arduino is None:
            raise NoArduinoException()

    def _check_connection(self):
        # TODO
        return
