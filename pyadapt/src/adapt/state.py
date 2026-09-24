from enum import Enum


class StateKind(Enum):
    """
    A kind of operating state of the device.

    Attributes:
        SETUP: The device is in the initial setup phase. It is not ready to
                 receive commands.
        READY: The device has completed setup and is ready to receive commands.
    """

    SETUP = 0
    READY = 1
