from .command import Command
from .data import Measurement
from .state import StateKind

from abc import ABC, abstractmethod
from collections.abc import Callable
from dataclasses import dataclass
import threading


@dataclass
class ConnectErrorContext:
    """
    Context regarding a connection failure reported by the backend.

    Attributes:
        port: The name of the port.
        cause: A user-facing description of the reason for the failure.
    """

    port: str
    cause: str | None


class BackendObserver:
    """
    An observer of backend (microcontroller) events.

    Backend observers must first be registered with Backend.add_observer().
    Then, when a backend event occurs, the corresponding function of
    BackendObserver is called.

    When the observer wishes to unsubscribe from events (e.g., when the observer
    object is about to be destroyed), its associated lifetime must be ended by
    calling ObserverLife.end().

    Backend observer functions may be called from a different thread than the
    one that registered the observer.

    See UiBackendObserver for an example of how the backend observer mechanism
    is used to update the graphical user interface (GUI) when the connection
    status changes, the microcontroller state changes, or new data arrives.
    """

    @abstractmethod
    def notify_connect_error(self, ctx: ConnectErrorContext):
        """
        Notifies the observer that the attempt to connect to the device failed.
        """

    @abstractmethod
    def notify_connection_made(self):
        """
        Notifies the observer that the microcontroller was successfully
        connected via the requested port.
        """
        pass

    @abstractmethod
    def notify_connection_lost(self):
        """
        Notifies the observer that the microcontroller has disconnected.

        If Backend.close_port() was previously called, this event indicates that
        the port was successfully closed.
        """
        pass

    @abstractmethod
    def notify_measurement(self, measure: Measurement):
        """
        Notifies the observer that a measurement has been received from the
        microcontroller.
        """
        pass

    @abstractmethod
    def notify_state(self, kind: StateKind):
        """
        Notifies the observer of a state change within the microcontroller.
        """
        pass


class ObserverLife:
    """
    Indicates whether a backend observer should be unsubscribed from events
    after it was initially registered.

    This type is thread-safe (as it must be, because the backend may access
    observers from a different thread).
    """

    # TODO: Instead of a lock (mutex), we could use an atomic boolean with
    #       acquire-release semantics. However, we would then need to pull in
    #       an atomic library like https://pypi.org/project/atomics/.

    def __init__(self):
        self._lock = threading.Lock()
        self._has_ended = False

    def with_(self, f: Callable[[], None]) -> bool:
        """
        Executes a function if the observer is still alive.

        Returns:
            True if the observer is alive (and the function was executed), and
            False otherwise.
        """
        with self._lock:
            if self._has_ended:
                return False
            else:
                f()
                return True

    def end(self):
        """
        Ends the lifetime.

        After calling this function, the observer will not receive any more
        backend events.
        """
        with self._lock:
            self._has_ended = True


class Backend(ABC):
    """
    Represents the microcontroller. Receives requests from the frontend, and
    notifies a list of observers when certain events occur.

    Currently, this class is implemented only by ArduinoBackend.
    """

    @abstractmethod
    def add_observer(self, obs: BackendObserver, life: ObserverLife):
        """
        Registers a new observer, who will be notified when events occur.

        Args:
            obs: The observer.
            life: The lifetime of the observer. This is used to signal the
                    backend when the observer is about to be destroyed, so that
                    it can unsubscribe from events.
        """
        pass

    @abstractmethod
    def open_port(self, port_name: str):
        """
        Opens a port for communication with the microcontroller.

        This function must be called before commands can be issued. Commands
        issued when no port is open are ignored.

        Args:
            port_name: The name of the port to open. The format of a port name
                         is OS-specific. On Unix systems, it is a file path like
                         /dev/ttyACM0. On Windows, it is a device file like
                         COM0.
        """
        pass

    @abstractmethod
    def close_port(self):
        """
        Closes the port to the microcontroller, if one is open.

        This has no effect if a port is not currently open.
        """
        pass

    @abstractmethod
    def send_command(self, cmd: Command):
        """
        Issues a command to the microcontroller.
        """
        pass

    @abstractmethod
    def enable_continuous_measurement(self):
        pass

    @abstractmethod
    def disable_continuous_measurement(self):
        pass
