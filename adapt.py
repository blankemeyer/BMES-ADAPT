from app import App
import cli

import logging


def main():
    args = cli.parse_args()
    logging.basicConfig(level=args.log_level)
    App().run()


if __name__ == "__main__":
    main()
