import serial
import serial.threaded
from serial import Serial

from abc import ABC, abstractmethod
import copy
from enum import Enum
from threading import Thread
import threading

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


class MessageType(Enum):
    QUIT = 0
    INCOMING_LINE = 1
    CONNECTION_MADE = 2
    CONNECTION_LOST = 3


class Message:
    def __init__(self, type: MessageType, body=None):
        self._type = type
        self._body = body

    @property
    def type(self) -> MessageType:
        return self._type

    @property
    def body(self):
        return self._body


def QuitMessage() -> Message:
    return Message(MessageType.QUIT)


def IncomingLineMessage(line: str) -> Message:
    return Message(MessageType.INCOMING_LINE, line)


def ConnectionMadeMessage() -> Message:
    return Message(MessageType.CONNECTION_MADE)


def ConnectionLostMessage() -> Message:
    return Message(MessageType.CONNECTION_LOST)


class MessageSink:
    def __init__(self, lock, queue, condvar):
        self._lock = lock
        self._queue = queue
        self._condvar = condvar

    def put(self, msg: Message):
        with self._lock:
            self._queue.append(msg)
            self._condvar.notify()


class MessageLoop:
    def __init__(self, arduino):
        self._arduino = arduino
        self._msg_queue = []
        self._lock = threading.Lock()
        self._condvar = threading.Condition(lock=self._lock)
        self._sink = MessageSink(self._lock, self._msg_queue, self._condvar)
        self._thread = Thread(target=self._run)

    @property
    def sink(self) -> MessageSink:
        return self._sink

    def start(self):
        self._thread.start()

    def join(self):
        self._thread.join()

    def _run(self):
        while True:
            with self._lock:
                while len(self._msg_queue) == 0:
                    self._condvar.wait()

                queue = copy.deepcopy(self._msg_queue)
                self._msg_queue.clear()

            for msg in reversed(queue):
                type = msg.type
                if type == MessageType.QUIT:
                    return
                elif type == MessageType.INCOMING_LINE:
                    # TODO
                    pass
                elif type == MessageType.CONNECTION_MADE:
                    self._arduino.notify_connection_made()
                elif type == MessageType.CONNECTION_LOST:
                    self._arduino.notify_connection_lost()
                else:
                    # TODO: throw exception or something?
                    pass


class Protocol(serial.threaded.LineReader):
    TERMINATOR = b"\n"

    def __init__(self, msg_sink: MessageSink):
        super().__init__()
        self._msg_sink = msg_sink

    def connection_made(self, transport):
        super().connection_made(transport)
        self._msg_sink.put(ConnectionMadeMessage())

    def connection_lost(self, exc):
        super().connection_lost(exc)
        self._msg_sink.put(ConnectionLostMessage())

    def handle_line(self, line: str):
        self._msg_sink.put(IncomingLineMessage(line))


class Connection:
    def __init__(self, msg_sink: MessageSink, port: str):
        instance = Serial(port=port, baudrate=SERIAL_BAUD)
        self._reader = serial.threaded.ReaderThread(
            instance, lambda: Protocol(msg_sink)
        )
        self._reader.start()
        self._transport, self._proto = self._reader.connect()

    def close(self):
        self._reader.close()

    def send_command(self, command: Command):
        self._proto.write_line(str(command))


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
        self._msg_loop = MessageLoop(self)
        self._msg_loop.start()

    def close(self):
        self._msg_loop.sink.put(QuitMessage())
        self.disconnect()
        self._msg_loop.join()

    @property
    def is_connected(self) -> bool:
        return self._conn is not None

    def connect(self, port: str):
        self.disconnect()
        self._connect(port)

    def _connect(self, port: str):
        self._conn = Connection(self._msg_loop.sink, port)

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
        if self._conn is None:
            raise NoConnectionException()

    def notify_connection_made(self):
        self._app.notify_connection_made()

    def notify_connection_lost(self):
        self._disconnect()
        self._app.notify_connection_lost()
