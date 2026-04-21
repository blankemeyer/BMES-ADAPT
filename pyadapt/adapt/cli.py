from argparse import ArgumentParser
from dataclasses import dataclass
from enum import Enum
import logging
from pathlib import Path
from typing import Optional


class AppKind(Enum):
    UI = 0
    # TODO: shell


DEFAULT_LOG_LEVEL = logging.WARNING
DEFAULT_APP_KIND = AppKind.UI


@dataclass
class Args:
    """
    Parsed command-line options.
    """
    log_level: int
    log_filepath: Optional[Path]
    app_kind: AppKind


LOG_LEVEL_MAP = {
    "NOTSET": logging.NOTSET,
    "DEBUG": logging.DEBUG,
    "INFO": logging.INFO,
    "WARNING": logging.WARNING,
    "ERROR": logging.ERROR,
    "CRITICAL": logging.CRITICAL,
}

APP_KIND_MAP = {
    "ui": AppKind.UI,
    # TODO: shell
    # Allow 'gui' as a synonym of 'ui'
    "gui": AppKind.UI,
}


def parse_log_level(parser: ArgumentParser, s: str) -> int:
    """
    Parses the value for the `--log-level` option.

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


def parse_app_kind(parser: ArgumentParser, s: str) -> AppKind:
    """
    Parses the value for the `--app` option.
    """
    try:
        return APP_KIND_MAP[s]
    except KeyError:
        parser.error(f"'{s}' is not a known application")


def parse_args() -> Args:
    """
    Parses command-line arguments.
    """
    parser = ArgumentParser(description="ADAPT client")
    parser.add_argument("--log-level")
    parser.add_argument("--log-file")
    parser.add_argument("--app")
    ns = parser.parse_args()

    log_level = DEFAULT_LOG_LEVEL
    if ns.log_level is not None:
        log_level = parse_log_level(parser, ns.log_level)

    log_filepath = None
    if ns.log_file is not None:
        log_filepath = Path(ns.log_file)

    app_kind = DEFAULT_APP_KIND
    if ns.app is not None:
        app_kind = parse_app_kind(parser, ns.app)

    return Args(log_level, log_filepath, app_kind)
