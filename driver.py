import arduino

from abc import ABC, abstractmethod


class Driver(ABC):
    @abstractmethod
    def notify_measurement(self, measure: arduino.Measurement):
        pass

    @abstractmethod
    def notify_connection_made(self):
        pass

    @abstractmethod
    def notify_connection_lost(self):
        pass

    @abstractmethod
    def notify_arduino_state(self, kind: arduino.StateKind):
        pass
