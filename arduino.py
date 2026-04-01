import serial
import serial.threaded
from serial import Serial

from abc import ABC, abstractmethod
import copy
from dataclasses import dataclass
from enum import Enum
from threading import Thread
import threading
from typing import Any

SERIAL_BAUD = 9600

NEWTONS_PER_LBF = 4.44822


class CalibrationException(Exception):
    pass


class NoConnectionException(Exception):
    """
    There was an attempt to communicate with an Arduino,
    but no Arduino is connected.
    """

    pass


@dataclass
class Measurement:
    timestamp_us: int
    angle_rad: float
    force_n: float


def parse_measurement(line: str) -> Measurement:
    timestamp_us = 0  # TODO
    # TODO: handle error
    angle_rad, force_lb = map(float, line.split(",", maxsplit=1))
    force_n = NEWTONS_PER_LBF * force_lb

    return Measurement(timestamp_us, angle_rad, force_n)


class Opcode(Enum):
    MEASURE = "g"
    SET_FORCE = "f"
    EXTEND = "e"
    RETRACT = "r"
    STOP = "s"


class Command(ABC):
    @property
    @abstractmethod
    def opcode(self) -> Opcode:
        pass

    @property
    def operands(self) -> list[str]:
        return []

    def __str__(self) -> str:
        return str(self.opcode) + ",".join(self.operands)


class StateKind(Enum):
    SETUP = 0
    READY = 1


class State(ABC):
    @property
    @abstractmethod
    def kind(self) -> StateKind:
        pass

    def send_command(self, ctx, cmd: Command):
        pass

    def handle_incoming_line(self, ctx, line: str):
        pass

    def enable_continuous_measurement(self, ctx):
        pass

    def disable_continuous_measurement(self, ctx):
        pass


class ReadyState(State):
    def __init__(self):
        self._pending_measures = 0
        self._measure_continuously = False

    @property
    def kind(self) -> StateKind:
        return StateKind.READY

    def send_command(self, ctx, cmd: Command):
        if cmd.opcode == Opcode.MEASURE:
            self._pending_measures += 1

        ctx.write_command(cmd)

    def handle_incoming_line(self, ctx, line: str):
        if self._pending_measures == 0:
            # TODO: this is unexpected. We shouldn't be getting anything back
            #       unless it's a measurement
            return

        if self._measure_continuously:
            ctx.write_command(MeasureCommand())
        else:
            self._pending_measures -= 1

        measure = parse_measurement(line)
        ctx.notify_measurement(measure)

    def enable_continuous_measurement(self, ctx):
        self._measure_continuously = True

        if self._pending_measures == 0:
            ctx.write_command(MeasureCommand())
            self._pending_measures += 1

    def disable_continuous_measurement(self, ctx):
        self._measure_continuously = False


class SetupState(State):
    def __init__(self):
        self._cmd_queue = []
        self._measure_continuously = False

    @property
    def kind(self) -> StateKind:
        return StateKind.SETUP

    def send_command(self, ctx, cmd: Command):
        # Don't send the command yet. Wait until the Arduino is ready to receive
        # commands
        self._cmd_queue.append(cmd)

    def handle_incoming_line(self, ctx, line: str):
        if line != "a":
            # TODO
            pass

        ctx.state = ReadyState()

        if self._measure_continuously:
            ctx.state.enable_continuous_measurement(ctx)
        else:
            ctx.state.disable_continuous_measurement(ctx)

        # Process the command backlog
        for cmd in self._cmd_queue:
            ctx.state.send_command(ctx, cmd)

    def enable_continuous_measurement(self, ctx):
        self._measure_continuously = True

    def disable_continuous_measurement(self, ctx):
        self._measure_continuously = False


class MeasureCommand(Command):
    @property
    def opcode(self) -> Opcode:
        return Opcode.MEASURE


class MotionCommand(Command):
    def __init__(self, duration_ms: int):
        self._duration_ms = duration_ms

    @property
    def operands(self) -> list[str]:
        return [str(self._duration_ms)]


class SetForce(Command):
    def __init__(self, force: float):
        self._force = force

    @property
    def opcode(self) -> Opcode:
        return Opcode.SET_FORCE

    @property
    def operands(self) -> list[str]:
        return [str(self._force)]


class ExtendCommand(MotionCommand):
    def __init__(self, duration_ms: int):
        super().__init__(duration_ms)

    @property
    def opcode(self) -> Opcode:
        return Opcode.EXTEND


class RetractCommand(MotionCommand):
    def __init__(self, duration_ms: int):
        super().__init__(duration_ms)

    @property
    def opcode(self) -> Opcode:
        return Opcode.RETRACT


class StopCommand(Command):
    @property
    def opcode(self) -> Opcode:
        return Opcode.STOP


class EventType(Enum):
    QUIT = 0
    INCOMING_LINE = 1
    COMMAND = 2
    CONNECTION_MADE = 3
    CONNECTION_LOST = 4
    STATE = 5
    ENABLE_CONTINUOUS_MEASUREMENT = 6
    DISABLE_CONTINUOUS_MEASUREMENT = 7


@dataclass
class Event:
    type: EventType
    body: Any = None


def QuitEvent() -> Event:
    return Event(EventType.QUIT)


def IncomingLineEvent(line: str) -> Event:
    return Event(EventType.INCOMING_LINE, line)


def CommandEvent(cmd: Command) -> Event:
    return Event(EventType.COMMAND, cmd)


def ConnectionMadeEvent() -> Event:
    return Event(EventType.CONNECTION_MADE)


def ConnectionLostEvent() -> Event:
    return Event(EventType.CONNECTION_LOST)


def StateEvent(kind: StateKind) -> Event:
    return Event(EventType.STATE, kind)


def EnableContinuousMeasurementEvent() -> Event:
    return Event(EventType.ENABLE_CONTINUOUS_MEASUREMENT)


def DisableContinuousMeasurementEvent() -> Event:
    return Event(EventType.DISABLE_CONTINUOUS_MEASUREMENT)


class EventSink:
    def __init__(self, lock, queue, condvar):
        self._lock = lock
        self._queue = queue
        self._condvar = condvar

    def publish(self, event: Event):
        with self._lock:
            self._queue.append(event)
            self._condvar.notify()


class Protocol(serial.threaded.LineReader):
    TERMINATOR = b"\n"

    def __init__(self, event_sink: EventSink):
        super().__init__()
        self._event_sink = event_sink

    def connection_made(self, transport):
        super().connection_made(transport)
        self._event_sink.publish(ConnectionMadeEvent())

    def connection_lost(self, exc):
        super().connection_lost(exc)
        self._event_sink.publish(ConnectionLostEvent())

    def handle_line(self, line: str):
        self._event_sink.publish(IncomingLineEvent(line))


class Context:
    def __init__(self, arduino, event_sink: EventSink, proto: Protocol):
        self._state = SetupState()
        self._arduino = arduino
        self._event_sink = event_sink
        self._proto = proto

    @property
    def state(self) -> State:
        return self._state

    @state.setter
    def state(self, state: State):
        self._state = state
        self._event_sink.publish(StateEvent(state.kind))

    def write_command(self, cmd: Command):
        self._proto.write_line(str(cmd))

    def notify_measurement(self, measure: Measurement):
        self._arduino.notify_measurement(measure)


class EventLoop:
    def __init__(self, arduino):
        self._arduino = arduino
        self._ctx = None
        self._queue = []
        self._lock = threading.Lock()
        self._condvar = threading.Condition(lock=self._lock)
        self._sink = EventSink(self._lock, self._queue, self._condvar)
        self._thread = Thread(target=self._run)

    @property
    def sink(self) -> EventSink:
        return self._sink

    def start(self):
        self._thread.start()

    def join(self):
        self._thread.join()

    def set_context(self, ctx: Context):
        with self._lock:
            self._ctx = ctx

    def unset_context(self):
        with self._lock:
            self._ctx = None

    def _run(self):
        while True:
            with self._lock:
                while len(self._queue) == 0:
                    self._condvar.wait()

                queue = copy.deepcopy(self._queue)
                self._queue.clear()

            for event in queue:
                type = event.type
                if type == EventType.QUIT:
                    return
                elif type == EventType.CONNECTION_MADE:
                    self._arduino.notify_connection_made()
                elif type == EventType.CONNECTION_LOST:
                    self._arduino.notify_connection_lost()
                elif type == EventType.STATE:
                    kind = event.body
                    self._arduino.notify_state(kind)
                elif type == EventType.INCOMING_LINE:
                    line = event.body
                    with self._lock:
                        ctx = self._ctx
                    if ctx is not None:
                        ctx.state.handle_incoming_line(ctx, line)
                elif type == EventType.COMMAND:
                    cmd = event.body
                    with self._lock:
                        ctx = self._ctx
                    if ctx is None:
                        # TODO: exception
                        pass
                    else:
                        ctx.state.send_command(ctx, cmd)
                elif type == EventType.ENABLE_CONTINUOUS_MEASUREMENT:
                    with self._lock:
                        ctx = self._ctx
                    if ctx is None:
                        # TODO: exception
                        pass
                    else:
                        ctx.state.enable_continuous_measurement(ctx)
                elif type == EventType.DISABLE_CONTINUOUS_MEASUREMENT:
                    with self._lock:
                        ctx = self._ctx
                    if ctx is None:
                        # TODO: exception
                        pass
                    else:
                        ctx.state.disable_continuous_measurement(ctx)
                else:
                    # TODO: throw exception or something?
                    pass


class Arduino:
    def __init__(self, app):
        self._app = app
        self._reader = None
        self._event_loop = EventLoop(self)
        self._event_loop.start()

    def close(self):
        self._event_loop.sink.publish(QuitEvent())
        self.disconnect()
        self._event_loop.join()

    @property
    def is_connected(self) -> bool:
        return self._reader is not None

    def connect(self, port: str):
        self.disconnect()
        self._connect(port)

    def _connect(self, port: str):
        proto = Protocol(self._event_loop.sink)
        ctx = Context(self, self._event_loop.sink, proto)
        instance = Serial(port=port, baudrate=SERIAL_BAUD)
        self._reader = serial.threaded.ReaderThread(instance, lambda: proto)
        self._event_loop.set_context(ctx)
        self._reader.start()

    def disconnect(self):
        if self._reader is not None:
            self._disconnect()

    def _disconnect(self):
        self._event_loop.unset_context()
        self._reader.close()
        self._reader = None

    def send_command(self, cmd: Command):
        self._ensure_connection()
        self._event_loop.sink.publish(CommandEvent(cmd))

    def enable_continuous_measurement(self):
        self._ensure_connection()
        self._event_loop.sink.publish(EnableContinuousMeasurementEvent())

    def disable_continuous_measurement(self):
        self._ensure_connection()
        self._event_loop.sink.publish(DisableContinuousMeasurementEvent())

    def _ensure_connection(self):
        if self._reader is None:
            raise NoConnectionException()

    def notify_measurement(self, measure: Measurement):
        self._app.notify_measurement(measure)

    def notify_connection_made(self):
        self._app.notify_connection_made()

    def notify_connection_lost(self):
        self._disconnect()
        self._app.notify_connection_lost()

    def notify_state(self, kind: StateKind):
        self._app.notify_arduino_state(kind)
