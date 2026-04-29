import threading
from abc import abstractmethod
from collections.abc import Callable

from .open_port import OpenPortObserver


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


class ArduinoObserver(OpenPortObserver):
    @abstractmethod
    def notify_connection_made(self):
        pass

    @abstractmethod
    def notify_connection_lost(self):
        pass
