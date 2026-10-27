"""
Message-passing between the host and device, implemented with an event loop.

The event loop runs on a separate thread, waiting for 'events' to arrive. These
events generally represent messages that are sent from host-to-device or from
device-to-host. For example, the backend may send a command to the device using
a CommandEvent, or the serial reader thread may deliver incoming serial data
(e.g., a measurement) by publishing an IncomingLineEvent. There are also some
events whose effect is directed at the event loop itself. For example, the
AddObserverEvent is used to register a backend observer; the
EnableContinuousMeasurementEvent and DisableContinuousMeasurementEvents control
whether measurement commands are sent automatically; and the QuitEvent
terminates the event loop.

An event loop is not the only way of facilitating host-device communication, nor
is it necessarily the simplest. The event publishing mechanism could just as
well be replaced by direct function calls. However, the event loop provides a
technical advantage in some cases.

In particular, the offloading of work to the event loop thread can help decrease
latency of the frontend and serial reader threads. In theory, this could improve
UI responsiveness and increase serial throughput. However, realizing these
benefits requires a special configuration of Python called 'free threaded'
Python. This is because, historically, Python has disallowed parallel execution
of Python code. Free threaded Python reworks some internal data structures to
make them thread-safe, enabling thread parallelism. Free threading is available
since Python 3.13. See the Python documentation about installing it, if you wish
to try free threading with pyadapt:
<https://docs.python.org/3/howto/free-threading-python.html>.
"""

from .open_port import NoConnectionError, OpenPort, OpenPortObserver
from .serial import connect, ConnectionObserver
from .state import StateKind

from ..backend import BackendObserver, ObserverLife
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
    Indicates whether the event loop should continue listening for events or
    break (quit).

    Event handlers return this type to communicate control flow information back
    to the event loop.

    Attributes:
        BREAK: The event loop should break.
        CONTINUE: The event loop should continue.
    """

    BREAK = 0
    CONTINUE = 1


# Events are subclasses of the Event class. The action to take when the event
# loop processes the event is implemented in the Event.process() method.


class Event(ABC):
    """
    An event published to the event loop.
    """

    @abstractmethod
    def process(self, ctx: "EventContext") -> ControlFlow:
        """
        Handles the event.

        Args:
            ctx: Mediates interaction with the event loop, port, and backend
                   observers.

        Returns:
            Whether the event loop should break or continue.
        """


class EventSink:
    """
    An opaque handle to an event loop through which events can be published.

    This type is thread-safe.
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
    """
    Implements the ConnectionObserver interface (see serial.py) for publishing
    low-level serial port events to the event loop.
    """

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
    """
    Implements the OpenPortObserver interface (see open_port.py) for notifying
    backend observers of high-level device events.
    """

    def __init__(self, ctx: "EventContext"):
        self._ctx = ctx

    @override
    def notify_measurement(self, measure: Measurement):
        self._ctx.foreach_observer(lambda obs: obs.notify_measurement(measure))

    @override
    def notify_state(self, kind: StateKind):
        self._ctx.foreach_observer(lambda obs: obs.notify_state(kind))


class ObserverContainer:
    """
    Packages a backend observer with its lifetime.
    """

    def __init__(self, obs: BackendObserver, life: ObserverLife):
        self._observer = obs
        self._life = life

    def with_observer(self, f: Callable[[BackendObserver], None]) -> bool:
        """
        Executes a function if the observer is still alive.

        Returns:
            True if the observer is alive (and the function was executed), and
            False otherwise.
        """
        return self._life.with_(lambda: f(self._observer))


class EventContext:
    """
    The event context implements operations available to event handlers.

    Event handlers are not provided with the event loop or serial port objects
    themselves. Instead, they are given an event context that abstracts away
    these objects.

    This type is *not* thread-safe. It can be accessed only from the event loop
    thread (e.g., from event handlers and the event loop object itself).
    """

    def __init__(self, sink: EventSink):
        self._sink = sink
        self._obs_containers = []
        self._open_port = None

    def add_observer(self, obs: BackendObserver, life: ObserverLife):
        """
        Registers a backend observer with the event loop.
        """
        self._obs_containers.append(ObserverContainer(obs, life))

    def open_port(self, port_name: str):
        """
        Attempts to open a port for communication with the device.
        """
        self.close_port()  # Close any active port first
        conn_obs = EventContextConnectionObserver(self._sink)
        port_obs = EventContextOpenPortObserver(self)
        # TODO: catch ConnectError
        reader, writer = connect(conn_obs, port_name)
        self._open_port = OpenPort(port_obs, reader, writer)

    def close_port(self):
        """
        Closes the port to the device, if one is open.

        This has no effect if a port is not currently open.
        """
        if self._open_port is not None:
            self._open_port.close()
            self._open_port = None

    def foreach_observer(self, f: Callable[[BackendObserver], None]):
        """
        Executes a function for all backend observers.
        """
        # Some backend observers may have unsubscribed. We will remove them from
        # the list of observers.
        new_containers = []

        for container in self._obs_containers:
            if container.with_observer(lambda obs: f(obs)):
                new_containers.append(container)

        self._obs_containers = new_containers

    def with_connection(self, f: Callable[[OpenPort], None]):
        """
        Executes a function if the connection is alive (i.e., there is an open
        port).

        Returns:
            True if the connection is alive (and the function was executed), and
            False otherwise.
        """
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
    """
    An event that requests a backend observer be registered.
    """

    def __init__(self, obs: BackendObserver, life: ObserverLife):
        self._observer = obs
        self._life = life

    @override
    def process(self, ctx: EventContext) -> ControlFlow:
        ctx.add_observer(self._observer, self._life)
        return ControlFlow.CONTINUE


class ConnectionMadeEvent(Event):
    """
    An event that indicates a connection was made.
    """

    @override
    def process(self, ctx: EventContext) -> ControlFlow:
        ctx.foreach_observer(lambda obs: obs.notify_connection_made())
        return ControlFlow.CONTINUE


class ConnectionLostEvent(Event):
    """
    An event that indicates the connection was broken.
    """

    @override
    def process(self, ctx: EventContext) -> ControlFlow:
        ctx.foreach_observer(lambda obs: obs.notify_connection_lost())
        return ControlFlow.CONTINUE


class IncomingLineEvent(Event):
    """
    An event that indicates a text line was received from the device.
    """

    def __init__(self, line: str):
        self._line = line

    @override
    def process(self, ctx: EventContext) -> ControlFlow:
        ctx.with_connection(lambda port: port.handle_incoming_line(self._line))
        return ControlFlow.CONTINUE


class OpenPortEvent(Event):
    """
    An event that requests a port be opened for communication with the device.
    """

    def __init__(self, port_name: str):
        self._port_name = port_name

    @override
    def process(self, ctx: EventContext) -> ControlFlow:
        ctx.open_port(self._port_name)
        return ControlFlow.CONTINUE


class ClosePortEvent(Event):
    """
    An event that requests the port be closed, terminating any active device
    connection.
    """

    @override
    def process(self, ctx: EventContext) -> ControlFlow:
        ctx.close_port()
        return ControlFlow.CONTINUE


class SendCommandEvent(Event):
    """
    An event that requests a command be issued to the device.
    """

    def __init__(self, cmd: Command):
        self._cmd = cmd

    @override
    def process(self, ctx: EventContext) -> ControlFlow:
        ctx.with_connection(lambda port: port.send_command(self._cmd))
        return ControlFlow.CONTINUE


class EnableContinuousMeasurementEvent(Event):
    """
    An event that requests the continuous measurement mode be enabled.
    """

    @override
    def process(self, ctx: EventContext) -> ControlFlow:
        ctx.with_connection(lambda port: port.enable_continuous_measurement())
        return ControlFlow.CONTINUE


class DisableContinuousMeasurementEvent(Event):
    """
    An event that requests the continuous measurement mode be disabled.
    """

    @override
    def process(self, ctx: EventContext) -> ControlFlow:
        ctx.with_connection(lambda port: port.disable_continuous_measurement())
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
        Starts the event loop thread.

        This must be called exactly once, before any other methods are called.
        """
        LOGGER.info("starting thread")
        self._thread.start()

    def join(self):
        """
        Blocks until the event loop is terminated.

        This must be called exactly once at some point after starting the
        event loop, at which point no more methods may be called.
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
