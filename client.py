import protocol

from abc import ABC, abstractmethod


class Client(ABC):
    @abstractmethod
    def notify_measurement(self, measure: protocol.Measurement):
        pass

    @abstractmethod
    def notify_connection_made(self):
        pass

    @abstractmethod
    def notify_connection_lost(self):
        pass

    @abstractmethod
    def notify_arduino_state(self, kind: protocol.StateKind):
        pass
