from arduino import Arduino
import cli
from cli import Cli
from log_layer import LogLayer
import ui
from ui import Ui

import logging


def main():
    args = cli.parse_args()
    logging.basicConfig(level=args.log_level)

    with Arduino() as server:
        # server = LogLayer(server)
        # app = Ui(server, ui.InitialState(have_connection=False))
        app = Cli(server)
        app.run()


if __name__ == "__main__":
    main()
