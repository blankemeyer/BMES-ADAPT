from client import Client

from abc import abstractmethod


class App(Client):
    @abstractmethod
    def run(self):
        pass
