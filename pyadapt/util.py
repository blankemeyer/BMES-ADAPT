import serial.tools.list_ports


def get_serial_ports():
    return serial.tools.list_ports.comports(include_links=False)
