"""
Listen for incoming ADAPT reports.
"""

from . import _ac
from connection import Connection

from typing import Self


class Listener:
    """
    Listens for incoming ADAPT reports.
    """

    def __init__(self, connection: Connection, on_incoming):
        self._conn = connection
        self._on_icmg = on_incoming
        self._lsnr = _ac.Listener(connection._file, self._callback, self)

    def _callback(icmg_reprts: _ac.IncomingReports, self: Self):
        self._on_icmg(IncomingReports(icmg_reprts))


class IncomingReports:
    def __init__(self, _icmg_reprts: _ac.IncomingReports):
        self._icmg_reprts = _icmg_reprts

    def __next__(self):
        return self._icmg.__next__()
