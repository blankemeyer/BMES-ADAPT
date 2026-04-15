from client import Client
import event_loop
from event_loop import (
    CloseContextEvent,
    CommandEvent,
    ConnectionLostEvent,
    ConnectionMadeEvent,
    DisableContinuousMeasurementEvent,
    EnableContinuousMeasurementEvent,
    EventLoop,
    EventSink,
    IncomingLineEvent,
    MeasurementEvent,
    OpenContextEvent,
    QuitEvent,
    StateEvent,
)
from protocol import Opcode, Command, MeasureCommand, Measurement, StateKind
from server import ConnectException, Server

import serial
import serial.threaded
from serial import Serial, SerialException

from abc import abstractmethod
from collections.abc import Callable
import logging
import threading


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


def parse_measurement(line: str) -> Measurement:
    timestamp_us = 0  # TODO
    # TODO: handle error
    angle_rad, force_lb = map(float, line.split(",", maxsplit=1))
    force_n = NEWTONS_PER_LBF * force_lb

    return Measurement(timestamp_us, angle_rad, force_n)


class State(event_loop.State):
    @property
    @abstractmethod
    def kind(self) -> StateKind:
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


class Context(event_loop.Context):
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

    @state.setter
    def state(self, state: State):
        self._state = state
        self._event_sink.publish(StateEvent(state.kind))

    @property
    def event_sink(self) -> EventSink:
        return self._event_sink

    def write_command(self, cmd: Command):
        self._proto.write_line(str(cmd))


class Arduino(Server):
    def __init__(self):
        self._client_lock = threading.Lock()
        self._client = None
        self._event_loop = EventLoop(self)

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

    def attach_client(self, client: Client):
        with self._client_lock:
            self._client = client

    def detach_client(self):
        with self._client_lock:
            self._client = None

    def connect(self, port: str):
        try:
            instance = Serial(port=port, baudrate=SERIAL_BAUD)
        except SerialException as e:
            raise ConnectException from e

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
        self._with_client(lambda client: client.notify_measurement(measure))

    def notify_connection_made(self):
        self._with_client(lambda client: client.notify_connection_made())

    def notify_connection_lost(self):
        self._with_client(lambda client: client.notify_connection_lost())

    def notify_state(self, kind: StateKind):
        self._with_client(lambda client: client.notify_arduino_state(kind))

    def _with_client(self, f: Callable[[Client], None]):
        with self._client_lock:
            if self._client is not None:
                f(self._client)
