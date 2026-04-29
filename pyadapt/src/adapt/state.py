from enum import Enum


class StateKind(Enum):
    """
    A kind of operating state of the Arduino program.

    This enumeration exists for the benefit of the frontend. State changes
    generate an event which enables the frontend to see what kind of state the
    Arduino is in.

    Attributes:
        SETUP: The Arduino is in the initial setup phase. It is not ready to
                 receive commands.
        READY: The Arduino has completed setup and is ready to receive commands.
    """

    SETUP = 0
    READY = 1
