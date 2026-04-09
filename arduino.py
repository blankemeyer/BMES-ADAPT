import serial
import serial.threaded
from serial import Serial

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum, StrEnum
import logging
from threading import Thread
import threading
from typing import Any

SERIAL_BAUD = 9600

NEWTONS_PER_LBF = 4.44822

LOGGER = logging.getLogger(__name__)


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


class Opcode(StrEnum):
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

        if self._measure_continuously and self._pending_measures == 1:
            ctx.write_command(MeasureCommand())
        else:
            self._pending_measures -= 1

        measure = parse_measurement(line)
        ctx.event_sink.publish(MeasurementEvent(measure))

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
    ENABLE_CONTINUOUS_MEASUREMENT = 5
    DISABLE_CONTINUOUS_MEASUREMENT = 6
    OPEN_CONTEXT = 7
    CLOSE_CONTEXT = 8
    MEASUREMENT = 9
    STATE = 10


@dataclass
class Event:
    type: EventType
    body: Any = None


class EventSink:
    def __init__(self, lock, queue, condvar):
        self._lock = lock
        self._queue = queue
        self._condvar = condvar

    def publish(self, event: Event):
        with self._lock:
            self._queue.append(event)
            self._condvar.notify()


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


def EnableContinuousMeasurementEvent() -> Event:
    return Event(EventType.ENABLE_CONTINUOUS_MEASUREMENT)


def DisableContinuousMeasurementEvent() -> Event:
    return Event(EventType.DISABLE_CONTINUOUS_MEASUREMENT)


def OpenContextEvent(ctx) -> Event:
    return Event(EventType.OPEN_CONTEXT, ctx)


def CloseContextEvent() -> Event:
    return Event(EventType.CLOSE_CONTEXT)


def MeasurementEvent(measure: Measurement) -> Event:
    return Event(EventType.MEASUREMENT, measure)


def StateEvent(kind: StateKind) -> Event:
    return Event(EventType.STATE, kind)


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
    def __init__(self, reader, event_sink: EventSink):
        self._state = SetupState()
        self._reader = reader
        self._event_sink = event_sink

    def start(self):
        self._reader.start()
        LOGGER.info("awaiting connection")
        self._trans, self._proto = self._reader.connect()

    def close(self):
        self._reader.close()

    @property
    def state(self) -> State:
        return self._state

    @property
    def event_sink(self) -> EventSink:
        return self._event_sink

    @state.setter
    def state(self, state: State):
        self._state = state
        self._event_sink.publish(StateEvent(state.kind))

    def write_command(self, cmd: Command):
        self._proto.write_line(str(cmd))


class EventLoop:
    def __init__(self, arduino):
        self._arduino = arduino
        self._ctx = None
        self._queue = []
        self._lock = threading.Lock()
        self._pub_condvar = threading.Condition(lock=self._lock)
        self._sink = EventSink(self._lock, self._queue, self._pub_condvar)
        self._thread = Thread(target=self._run, name="Event loop")

    @property
    def sink(self) -> EventSink:
        return self._sink

    def start(self):
        self._thread.start()

    def join(self):
        self._thread.join()

    def _run(self):
        while True:
            with self._lock:
                while len(self._queue) == 0:
                    self._pub_condvar.wait()

                queue = self._queue[:]
                self._queue.clear()

            for event in queue:
                LOGGER.info(f"event loop received {event}")

                match event.type:
                    case EventType.QUIT:
                        self._close_any_context()
                        return
                    case EventType.OPEN_CONTEXT:
                        self._close_any_context()
                        self._ctx = event.body
                        self._ctx.start()
                    case EventType.CLOSE_CONTEXT:
                        self._with_context(event, lambda ctx: ctx.close())
                    case EventType.CONNECTION_MADE:
                        self._arduino.notify_connection_made()
                    case EventType.CONNECTION_LOST:
                        self._arduino.notify_connection_lost()
                    case EventType.INCOMING_LINE:
                        line = event.body
                        self._with_context(
                            event, lambda ctx: ctx.state.handle_incoming_line(ctx, line)
                        )
                    case EventType.COMMAND:
                        cmd = event.body
                        self._with_context(
                            event, lambda ctx: ctx.state.send_command(ctx, cmd)
                        )
                    case EventType.ENABLE_CONTINUOUS_MEASUREMENT:
                        self._with_context(
                            event,
                            lambda ctx: ctx.state.enable_continuous_measurement(ctx),
                        )
                    case EventType.DISABLE_CONTINUOUS_MEASUREMENT:
                        self._with_context(
                            event,
                            lambda ctx: ctx.state.disable_continuous_measurement(ctx),
                        )
                    case EventType.MEASUREMENT:
                        measure = event.body
                        self._arduino.notify_measurement(measure)
                    case EventType.STATE:
                        kind = event.body
                        self._arduino.notify_state(kind)

    def _close_any_context(self):
        if self._ctx is not None:
            self._ctx.close()

    def _with_context(self, event, f):
        if self._ctx is None:
            LOGGER.debug(f"ignoring event without context: {event}")
        else:
            f(self._ctx)


class Arduino:
    def __init__(self, app):
        self._app = app
        self._event_loop = EventLoop(self)

    def __enter__(self):
        self.start()

    def __exit__(self, exc_type, exc, exc_traceback):
        self.close()

    def start(self):
        self._event_loop.start()

    def close(self):
        self._event_loop.sink.publish(QuitEvent())
        LOGGER.info("joining event loop thread")
        self._event_loop.join()

    def connect(self, port: str):
        instance = Serial(port=port, baudrate=SERIAL_BAUD)
        reader = serial.threaded.ReaderThread(
            instance, lambda: Protocol(self._event_loop.sink)
        )
        ctx = Context(reader, self._event_loop.sink)
        self._event_loop.sink.publish(OpenContextEvent(ctx))

    def disconnect(self):
        self._event_loop.sink.publish(CloseContextEvent())

    def send_command(self, cmd: Command):
        self._event_loop.sink.publish(CommandEvent(cmd))

    def enable_continuous_measurement(self):
        self._event_loop.sink.publish(EnableContinuousMeasurementEvent())

    def disable_continuous_measurement(self):
        self._event_loop.sink.publish(DisableContinuousMeasurementEvent())

    def notify_measurement(self, measure: Measurement):
        self._app.notify_measurement(measure)

    def notify_connection_made(self):
        self._app.notify_connection_made()

    def notify_connection_lost(self):
        self._app.notify_connection_lost()

    def notify_state(self, kind: StateKind):
        self._app.notify_arduino_state(kind)
