from abc import ABC, abstractmethod


class Widget(ABC):
    @abstractmethod
    def pack(self, **kwargs):
        pass

    @abstractmethod
    def grid(self, **kwargs):
        pass
