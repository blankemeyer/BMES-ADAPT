from protocol import Command, Measurement, StateKind

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
import logging
import threading
from threading import Thread
from typing import Any


LOGGER = logging.getLogger(__name__)


class State(ABC):
    @abstractmethod
    def send_command(self, ctx, cmd: Command):
        pass

    @abstractmethod
    def handle_incoming_line(self, ctx, line: str):
        pass

    @abstractmethod
    def enable_continuous_measurement(self, ctx):
        pass

    @abstractmethod
    def disable_continuous_measurement(self, ctx):
        pass


class Context(ABC):
    @abstractmethod
    def start(self):
        pass

    @abstractmethod
    def close(self):
        pass

    @property
    @abstractmethod
    def state(self) -> State:
        pass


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
    def __init__(
        self, lock: threading.Lock, queue: list[Event], condvar: threading.Condition
    ):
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


def OpenContextEvent(ctx: Context) -> Event:
    return Event(EventType.OPEN_CONTEXT, ctx)


def CloseContextEvent() -> Event:
    return Event(EventType.CLOSE_CONTEXT)


def MeasurementEvent(measure: Measurement) -> Event:
    return Event(EventType.MEASUREMENT, measure)


def StateEvent(kind: StateKind) -> Event:
    return Event(EventType.STATE, kind)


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
        LOGGER.info("starting thread")
        self._thread.start()

    def join(self):
        LOGGER.info("joining thread")
        self._thread.join()

    def _run(self):
        while True:
            LOGGER.info("awaiting events")
            with self._lock:
                while len(self._queue) == 0:
                    self._pub_condvar.wait()

                queue = self._queue[:]
                self._queue.clear()

            LOGGER.info(f"received {len(queue)} events")

            for event in queue:
                LOGGER.info(f"processing {event}")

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
            LOGGER.info(f"closing existing context {self._ctx}")
            self._ctx.close()

    def _with_context(self, event, f):
        if self._ctx is None:
            LOGGER.debug(f"ignoring event without context: {event}")
        else:
            f(self._ctx)
