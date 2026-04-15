from arduino import Arduino
import cli
from cli import AppKind
from log_layer import LogLayer
from shell import Shell
import ui
from ui import Ui

import logging

APP_MAP = {
    AppKind.UI: lambda server: Ui(server, ui.InitialState(have_connection=False)),
    AppKind.SHELL: Shell,
}


def configure_logging(args: cli.Args):
    kwargs = {"level": args.log_level}
    if args.log_filepath is not None:
        # NOTE: The Path is converted to string because the 'basicConfig'
        #       function does not support pathlib Paths.
        kwargs["filename"] = str(args.log_filepath)

    logging.basicConfig(**kwargs)


def main():
    args = cli.parse_args()
    configure_logging(args)

    with Arduino() as server:
        server = LogLayer(server)
        make_app = APP_MAP[args.app_kind]
        app = make_app(server)
        app.run()


if __name__ == "__main__":
    main()
