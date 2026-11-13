from .open_port import NoConnectionError, OpenPort, OpenPortObserver
from .serial import connect, ConnectError, ConnectionObserver
from .state import StateKind

from ..backend import BackendObserver, ConnectErrorContext, ObserverLife
from ..command import Command
from ..data import Measurement

from abc import ABC, abstractmethod
from collections.abc import Callable
from enum import Enum
import logging
import threading
from threading import Thread
from typing import override


LOGGER = logging.getLogger(__name__)


class ControlFlow(Enum):
    """
    Attributes:
        BREAK: The event loop should break.
        CONTINUE: The event loop should continue.
    """

    BREAK = 0
    CONTINUE = 1


class Event(ABC):
    @abstractmethod
    def process(self, ctx: "EventContext") -> ControlFlow:
        """
        Returns:
            Whether the event loop should break or continue.
        """
        pass


class EventSink:
    """
    An opaque handle to an event loop through which events can be published.
    """

    def __init__(
        self, lock: threading.Lock, queue: list[Event], condvar: threading.Condition
    ):
        """
        Args:
            lock: The mutex protecting the event queue.
            queue: The reference to the event queue.
            condvar: The condition variable for publishing events.
        """
        self._lock = lock
        self._queue = queue
        self._condvar = condvar

    def publish(self, event: Event):
        """
        Publishes an event to the event loop.

        Args:
            event: The event to publish.
        """
        with self._lock:
            self._queue.append(event)
            self._condvar.notify()


class EventContextConnectionObserver(ConnectionObserver):
    def __init__(self, sink: EventSink):
        self._sink = sink

    @override
    def notify_connection_made(self):
        self._sink.publish(ConnectionMadeEvent())

    @override
    def notify_connection_lost(self):
        self._sink.publish(ConnectionLostEvent())

    @override
    def notify_incoming_line(self, line: str):
        self._sink.publish(IncomingLineEvent(line))


class EventContextOpenPortObserver(OpenPortObserver):
    def __init__(self, ctx: "EventContext"):
        self._ctx = ctx

    @override
    def notify_measurement(self, measure: Measurement):
        self._ctx.foreach_observer(lambda obs: obs.notify_measurement(measure))

    @override
    def notify_state(self, kind: StateKind):
        self._ctx.foreach_observer(lambda obs: obs.notify_state(kind))


class ObserverContainer:
    def __init__(self, obs: BackendObserver, life: ObserverLife):
        self._observer = obs
        self._life = life

    def with_observer(self, f: Callable[[BackendObserver], None]) -> bool:
        return self._life.with_(lambda: f(self._observer))


class EventContext:
    def __init__(self, sink: EventSink):
        self._sink = sink
        self._obs_containers = []
        self._open_port = None

    def add_observer(self, obs: BackendObserver, life: ObserverLife):
        container = ObserverContainer(obs, life)
        self._obs_containers.append(container)

    def open_port(self, port_name: str):
        self.close_port()
        conn_obs = EventContextConnectionObserver(self._sink)
        port_obs = EventContextOpenPortObserver(self)
        try:
            reader, writer = connect(conn_obs, port_name)
        except ConnectError as e:
            cause = None if e.__cause__ is None else str(e.__cause__)
            err_ctx = ConnectErrorContext(port=e.port, cause=cause)
            self.foreach_observer(lambda obs: obs.notify_connect_error(err_ctx))
        else:
            self._open_port = OpenPort(port_obs, reader, writer)

    def close_port(self):
        if self._open_port is not None:
            self._open_port.close()
            self._open_port = None

    def foreach_observer(self, f: Callable[[BackendObserver], None]):
        new_containers = []

        for container in self._obs_containers:
            if container.with_observer(lambda obs: f(obs)):
                new_containers.append(container)

        self._obs_containers = new_containers

    def with_connection(self, f: Callable[[OpenPort], None]):
        # TODO: log if no open port?
        if self._open_port is not None:
            try:
                f(self._open_port)
            except NoConnectionError:
                # TODO: log?
                pass


class QuitEvent(Event):
    """
    An event that requests the event loop to break.
    """

    @override
    def process(self, ctx: EventContext) -> ControlFlow:
        return ControlFlow.BREAK


class AddObserverEvent(Event):
    def __init__(self, obs: BackendObserver, life: ObserverLife):
        self._observer = obs
        self._life = life

    @override
    def process(self, ctx: EventContext) -> ControlFlow:
        ctx.add_observer(self._observer, self._life)
        return ControlFlow.CONTINUE


class ConnectionMadeEvent(Event):
    """
    An event that indicates a connection was made with the Arduino.
    """

    @override
    def process(self, ctx: EventContext) -> ControlFlow:
        ctx.foreach_observer(lambda obs: obs.notify_connection_made())
        return ControlFlow.CONTINUE


class ConnectionLostEvent(Event):
    """
    An event that indicates the connection to the Arduino was broken.
    """

    @override
    def process(self, ctx: EventContext) -> ControlFlow:
        ctx.foreach_observer(lambda obs: obs.notify_connection_lost())
        return ControlFlow.CONTINUE


class IncomingLineEvent(Event):
    """
    An event that indicates a text line was received from the Arduino.
    """

    def __init__(self, line: str):
        self._line = line

    @override
    def process(self, ctx: EventContext) -> ControlFlow:
        ctx.with_connection(lambda op: op.handle_incoming_line(self._line))
        return ControlFlow.CONTINUE


class OpenPortEvent(Event):
    """
    An event that requests a port be opened for communication with the Arduino.
    """

    def __init__(self, port_name: str):
        """
        Args:
            port_name: The name of the port to open.
        """
        self._port_name = port_name

    @override
    def process(self, ctx: EventContext) -> ControlFlow:
        ctx.open_port(self._port_name)
        return ControlFlow.CONTINUE


class ClosePortEvent(Event):
    """
    An event that requests the currently open port be closed, terminating any
    active connection.
    """

    @override
    def process(self, ctx: EventContext) -> ControlFlow:
        ctx.close_port()
        return ControlFlow.CONTINUE


class SendCommandEvent(Event):
    """
    An event that requests a command be issued to the Arduino.
    """

    def __init__(self, cmd: Command):
        """
        Args:
            cmd: The command to send.
        """
        self._cmd = cmd

    @override
    def process(self, ctx: EventContext) -> ControlFlow:
        ctx.with_connection(lambda op: op.send_command(self._cmd))
        return ControlFlow.CONTINUE


class EnableContinuousMeasurementEvent(Event):
    """
    An event that requests the continuous measurement mode be enabled.
    """

    @override
    def process(self, ctx: EventContext) -> ControlFlow:
        ctx.with_connection(lambda op: op.enable_continuous_measurement())
        return ControlFlow.CONTINUE


class DisableContinuousMeasurementEvent(Event):
    """
    An event that requests the continuous measurement mode be disabled.
    """

    @override
    def process(self, ctx: EventContext) -> ControlFlow:
        ctx.with_connection(lambda op: op.disable_continuous_measurement())
        return ControlFlow.CONTINUE


class EventLoop:
    def __init__(self):
        self._lock = threading.Lock()
        self._queue = []
        self._condvar = threading.Condition(lock=self._lock)
        self._sink = EventSink(self._lock, self._queue, self._condvar)
        self._ctx = EventContext(self._sink)
        self._thread = Thread(target=self._run, name="Event loop")

    @property
    def sink(self) -> EventSink:
        """
        The event sink for this event loop.
        """
        return self._sink

    def start(self):
        """
        Starts the event loop.
        """
        LOGGER.info("starting thread")
        self._thread.start()

    def join(self):
        """
        Blocks until the event loop is terminated.
        """
        LOGGER.info("joining thread")
        self._thread.join()

    def _run(self):
        ctl_flow = ControlFlow.CONTINUE

        while ctl_flow == ControlFlow.CONTINUE:
            queue = self._await_events()
            ctl_flow = self._process_events(queue)

    def _await_events(self) -> list[Event]:
        """
        Blocks until at least one event is published.

        Returns:
            The list of new events.
        """
        LOGGER.info("awaiting events")
        with self._lock:
            while len(self._queue) == 0:
                self._condvar.wait()

            # Take the events in the queue.
            queue = self._queue[:]
            self._queue.clear()

        return queue

    def _process_events(self, queue: list[Event]) -> ControlFlow:
        """
        Processes a list of events.

        Returns:
            Whether the event loop should break or continue.
        """
        LOGGER.info(f"received {len(queue)} events")

        ctl_flow = ControlFlow.CONTINUE

        for event in queue:
            LOGGER.info(f"processing {event}")
            ctl_flow = event.process(self._ctx)
            if ctl_flow == ControlFlow.BREAK:
                break

        return ctl_flow
