from client import Client
import protocol

from abc import ABC, abstractmethod


class ConnectException(Exception):
    """
    There was an error when attempting to connect to the device.
    """

    pass


class Server(ABC):
    @abstractmethod
    def attach_client(self, client: Client):
        pass

    @abstractmethod
    def detach_client(self):
        pass

    @abstractmethod
    def connect(self, port: str):
        pass

    @abstractmethod
    def disconnect(self):
        pass

    @abstractmethod
    def send_command(self, cmd: protocol.Command):
        pass

    @abstractmethod
    def enable_continuous_measurement(self):
        pass

    @abstractmethod
    def disable_continuous_measurement(self):
        pass
