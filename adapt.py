from app import App
import cli
import ui
from ui import Ui

import logging


def main():
    args = cli.parse_args()
    logging.basicConfig(level=args.log_level)

    with App() as app:
        driver = Ui(app, ui.InitialState(have_connection=False))
        driver.run()


if __name__ == "__main__":
    main()
