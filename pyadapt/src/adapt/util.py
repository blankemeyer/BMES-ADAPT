"""
Utility functions that aren't important enough to have their own file.
"""

import serial.tools.list_ports


def get_serial_ports():
    return serial.tools.list_ports.comports(include_links=False)
