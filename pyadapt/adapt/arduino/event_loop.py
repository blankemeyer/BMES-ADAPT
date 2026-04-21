from abc import ABC, abstractmethod
from enum import Enum
import logging
import threading
from threading import Thread
from typing import override


LOGGER = logging.getLogger(__name__)


class EventKind(Enum):
    """
    A kind of event.

    Attributes:
        QUIT: The event loop is asked to break.
        CONNECTION_MADE: A connection has been made with the Arduino.
        CONNECTION_LOST: The connection was broken.
        INCOMING_LINE: A text line has been received from the Arduino.
    """

    QUIT = 0
    CONNECTION_MADE = 1
    CONNECTION_LOST = 2
    INCOMING_LINE = 3


class ControlFlow(Enum):
    BREAK = 0
    CONTINUE = 1


class EventObserver(ABC):
    @abstractmethod
    def notify_connection_made(self):
        pass

    @abstractmethod
    def notify_connection_lost(self):
        pass

    @abstractmethod
    def notify_incoming_line(self, line: str):
        pass


class EventContext:
    def __init__(self, obs: EventObserver):
        self._observer = obs

    @property
    def observer(self) -> EventObserver:
        return self._observer


class Event(ABC):
    @abstractmethod
    def process(self, ctx: EventContext) -> ControlFlow:
        pass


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


class QuitEvent(Event):
    @override
    def process(self, ctx: EventContext) -> ControlFlow:
        return ControlFlow.BREAK


class ConnectionMadeEvent(Event):
    @override
    def process(self, ctx: EventContext) -> ControlFlow:
        ctx.observer.notify_connection_made()
        return ControlFlow.CONTINUE


class ConnectionLostEvent(Event):
    @override
    def process(self, ctx: EventContext) -> ControlFlow:
        ctx.observer.notify_connection_lost()
        return ControlFlow.CONTINUE


class IncomingLineEvent(Event):
    def __init__(self, line: str):
        self._line = line

    @override
    def process(self, ctx: EventContext) -> ControlFlow:
        ctx.observer.notify_incoming_line(self._line)
        return ControlFlow.CONTINUE


class EventLoop:
    def __init__(self, obs: EventObserver):
        self._ctx = EventContext(obs)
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
        ctl_flow = ControlFlow.CONTINUE

        while ctl_flow == ControlFlow.CONTINUE:
            queue = self._await_events()
            ctl_flow = self._process_events(queue)

    def _await_events(self) -> list[Event]:
        LOGGER.info("awaiting events")
        with self._lock:
            while len(self._queue) == 0:
                self._pub_condvar.wait()

            queue = self._queue[:]
            self._queue.clear()

        return queue

    def _process_events(self, queue: list[Event]) -> ControlFlow:
        LOGGER.info(f"received {len(queue)} events")

        ctl_flow = ControlFlow.CONTINUE

        for event in queue:
            LOGGER.info(f"processing {event}")
            ctl_flow = event.process(self._ctx)
            if ctl_flow == ControlFlow.BREAK:
                break

        return ctl_flow
