import arduino
from driver import Driver

from argparse import ArgumentParser
from dataclasses import dataclass
import logging


@dataclass
class Args:
    log_level: int


LOG_LEVEL_MAP = {
    "NOTSET": logging.NOTSET,
    "DEBUG": logging.DEBUG,
    "INFO": logging.INFO,
    "WARNING": logging.WARNING,
    "ERROR": logging.ERROR,
    "CRITICAL": logging.CRITICAL,
}


def parse_log_level(parser: ArgumentParser, s: str) -> int:
    try:
        return int(s)
    except ValueError:
        # Normalize string for dictionary lookup.
        key = s.strip().upper()
        if key not in LOG_LEVEL_MAP:
            parser.error(f"'{s}' is not a known logging level")

        return LOG_LEVEL_MAP[key]


def parse_args() -> Args:
    parser = ArgumentParser(description="ADAPT client")
    parser.add_argument("--log-level")
    ns = parser.parse_args()

    log_level = logging.NOTSET
    if ns.log_level is not None:
        log_level = parse_log_level(parser, ns.log_level)

    return Args(log_level)


class Cli(Driver):
    def run(self):
        while True:
            # TODO
            pass

    def notify_measurement(self, measure: arduino.Measurement):
        pass

    def notify_connection_made(self):
        pass

    def notify_connection_lost(self):
        pass

    def notify_arduino_state(self, kind: arduino.StateKind):
        pass
