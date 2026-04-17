from app import App
import cli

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

    App().run()


if __name__ == "__main__":
    main()
