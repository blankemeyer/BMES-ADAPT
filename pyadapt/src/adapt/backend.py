from .command import Command
from .data import Measurement
from .state import StateKind

from abc import ABC, abstractmethod
from collections.abc import Callable
import threading


class BackendObserver:
    @abstractmethod
    def notify_connection_made(self):
        pass

    @abstractmethod
    def notify_connection_lost(self):
        pass

    @abstractmethod
    def notify_measurement(self, measure: Measurement):
        pass

    @abstractmethod
    def notify_state(self, kind: StateKind):
        pass


class ObserverLife:
    def __init__(self):
        self._lock = threading.Lock()
        self._has_ended = False

    def with_(self, f: Callable[[], None]) -> bool:
        with self._lock:
            if self._has_ended:
                return False
            else:
                f()
                return True

    def end(self):
        with self._lock:
            self._has_ended = True


class Backend(ABC):
    @abstractmethod
    def add_observer(self, obs: BackendObserver, life: ObserverLife):
        pass

    @abstractmethod
    def open_port(self, port_name: str):
        """
        Args:
            port_name: The name of the port to open.
        """
        pass

    @abstractmethod
    def close_port(self):
        pass

    @abstractmethod
    def send_command(self, cmd: Command):
        pass

    @abstractmethod
    def enable_continuous_measurement(self):
        pass

    @abstractmethod
    def disable_continuous_measurement(self):
        pass
