"""
The client command-line interface.
"""

from argparse import ArgumentParser
from dataclasses import dataclass
from enum import Enum
import logging
from pathlib import Path
from typing import Optional


class FrontendKind(Enum):
    """
    A kind of frontend that can be requested.

    Attributes:
        UI: The graphical user inteface (GUI). See the UiFrontend class.
    """

    UI = 0
    # TODO: shell


DEFAULT_LOG_LEVEL = logging.WARNING
DEFAULT_FRONTEND_KIND = FrontendKind.UI


@dataclass(frozen=True)
class Args:
    """
    Parsed command-line options.

    Attributes:
        log_level: An integer that determines which log messages are printed.
                     Log levels correspond to the severity of the logged event,
                     with numerically greater log levels representing more
                     severe events.
        log_filepath: The path to the file that log messages should be written
                        to. May be None, in which case logs are emitted to the
                        standard error stream (stderr).
        frontend_kind: The kind of frontend to use.
    """

    log_level: int
    log_filepath: Optional[Path]
    frontend_kind: FrontendKind


LOG_LEVEL_MAP = {
    "NOTSET": logging.NOTSET,
    "DEBUG": logging.DEBUG,
    "INFO": logging.INFO,
    "WARNING": logging.WARNING,
    "ERROR": logging.ERROR,
    "CRITICAL": logging.CRITICAL,
}

FRONTEND_KIND_MAP = {
    "ui": FrontendKind.UI,
    # TODO: shell
    # Allow 'gui' as a synonym of 'ui'
    "gui": FrontendKind.UI,
}


def parse_log_level(parser: ArgumentParser, s: str) -> int:
    """
    Parses the value for the '--log-level' option.

    Integer values and named logging levels are supported.
    """
    try:
        return int(s)
    except ValueError:
        # Normalize string for dictionary lookup.
        key = s.upper()
        if key not in LOG_LEVEL_MAP:
            parser.error(f"'{s}' is not a known logging level")

        return LOG_LEVEL_MAP[key]


def parse_frontend_kind(parser: ArgumentParser, s: str) -> FrontendKind:
    """
    Parses the value for the '--frontend' option.
    """
    try:
        return FRONTEND_KIND_MAP[s]
    except KeyError:
        parser.error(f"'{s}' is not a known frontend")


def parse_args() -> Args:
    """
    Parses command-line arguments.
    """
    parser = ArgumentParser(description="ADAPT client")
    parser.add_argument(
        "--log-level",
        help=(
            "set the severity filter for log messages."
            " Options: NOTSET, DEBUG, INFO, WARNING, ERROR, CRITICAL, {integer}."
            " (default: WARNING)"
        ),
    )
    parser.add_argument(
        "--log-file",
        metavar="FILE",
        help="set the output file for log messages. (default: stderr)",
    )
    parser.add_argument(
        "--frontend", help="select the client frontend. Options: ui. (default: ui)"
    )
    ns = parser.parse_args()

    log_level = DEFAULT_LOG_LEVEL
    if ns.log_level is not None:
        log_level = parse_log_level(parser, ns.log_level)

    log_filepath = None
    if ns.log_file is not None:
        log_filepath = Path(ns.log_file)

    frontend_kind = DEFAULT_FRONTEND_KIND
    if ns.frontend is not None:
        frontend_kind = parse_frontend_kind(parser, ns.frontend)

    return Args(log_level, log_filepath, frontend_kind)
