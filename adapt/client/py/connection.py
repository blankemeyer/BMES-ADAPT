"""
Connection to the ADAPT serial interface.
"""

from . import _ac
from listener import Listener


class Connection:
    """
    A connection to the ADAPT serial interface.
    """

    def __init__(self, file):
        self._file = file
        _ac.configure_serial(file)

    def listen(self, on_incoming) -> Listener:
        """
        Listens for incoming ADAPT reports on this connection.
        """

        return Listener(self, on_incoming)
