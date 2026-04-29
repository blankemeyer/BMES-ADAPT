from .arduino import ArduinoBackend
from . import cli
from .log_backend import LogBackend
from .ui import UiFrontend

import logging


def configure_logging(args: cli.Args):
    """
    Configures the logging subsystem based on the command-line options.
    """
    kwargs = {"level": args.log_level}
    if args.log_filepath is not None:
        # NOTE: The Path is converted to string because the 'basicConfig'
        #       function does not support pathlib Paths.
        kwargs["filename"] = str(args.log_filepath)

    logging.basicConfig(**kwargs)


def main():
    args = cli.parse_args()
    configure_logging(args)

    with ArduinoBackend() as backend:
        backend = LogBackend(backend)
        frontend = UiFrontend(backend)
        frontend.run()
