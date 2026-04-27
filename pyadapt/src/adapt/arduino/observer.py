from .open_port import OpenPortObserver

from abc import abstractmethod


class ArduinoObserver(OpenPortObserver):
    @abstractmethod
    def notify_connection_made(self):
        pass

    @abstractmethod
    def notify_connection_lost(self):
        pass
