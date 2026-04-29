from enum import StrEnum


class UiEvent(StrEnum):
    """
    A kind of custom virtual Tk event used by the UI.

    Attributes:
        NEW_DATA: Indicates that new data has been received from the Arduino,
                    and that the plots should be updated.
        CONNECTION_MADE: Indicates that a connection was made with the Arduino.
        CONNECTION_LOST: Indicates that the connection with the Arduino was
                           broken.
        READY_STATE: Indicates that the Arduino is in the 'ready' state.
    """

    NEW_DATA = "<<NewData>>"
    CONNECTION_MADE = "<<ConnectionMade>>"
    CONNECTION_LOST = "<<ConnectionLost>>"
    READY_STATE = "<<ReadyState>>"
