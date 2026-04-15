from app import App
import protocol
import server
from server import Server

from abc import ABC, abstractmethod
from argparse import ArgumentParser
from collections.abc import Callable
from dataclasses import dataclass
from enum import Enum
import logging
from typing import Optional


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


def print_interp_usage():
    print("AVAILABLE INTERPRETER COMMANDS")
    print("  connect <port>      Connect to Arduino on port <port>")
    print("  continuous          Enable continuous measurement")
    print("  !continuous         Disable continuous measurement")
    print("  disconnect          Close Arduino connection")
    print("  exit                Synonym for 'quit'")
    print("  help                Print interpreter usage information")
    print("  quit                Exit the program")
    print("  send <command>      Send a command to the Arduino")
    print()
    print("AVAILABLE ARDUINO COMMANDS")
    print("  e,<duration>        Extend actuator for <duration> ms")
    print("  f,<force>           Set PID force to <force> lbs")
    print("  g                   Request a measurement")
    print("  r,<duration>        Retract actuator for <duration> ms")
    print("  s                   Stop actuator")


class ControlFlow(Enum):
    CONTINUE = 0
    BREAK = 1


class CommandContext:
    def __init__(self, server: Server):
        self._server = server

    @property
    def server(self) -> Server:
        return self._server

    def warn(self, msg: str):
        print(f"warning: {msg}")

    def error(self, msg: str):
        print(f"error: {msg}")


class Command(ABC):
    @abstractmethod
    def execute(self, ctx: CommandContext) -> ControlFlow:
        pass


class ConnectCommand(Command):
    def __init__(self, port: str):
        self._port = port

    def execute(self, ctx: CommandContext):
        try:
            ctx.server.connect(self._port)
        except server.ConnectException:
            ctx.error("failed to connect")


class DisconnectCommand(Command):
    def execute(self, ctx: CommandContext):
        ctx.server.disconnect()


class EnableContinuousMeasurementCommand(Command):
    def execute(self, ctx: CommandContext):
        ctx.server.enable_continuous_measurement()


class DisableContinuousMeasurementCommand(Command):
    def execute(self, ctx: CommandContext):
        ctx.server.disable_continuous_measurement()


class HelpCommand(Command):
    def execute(self, ctx: CommandContext):
        print_interp_usage()

        return ControlFlow.CONTINUE


class QuitCommand(Command):
    def execute(self, ctx: CommandContext):
        return ControlFlow.BREAK


class SendCommand(Command):
    def __init__(self, cmd: str):
        self._cmd = cmd

    def execute(self, ctx: CommandContext):
        cmd = protocol.parse_command(self._cmd)
        if cmd is None:
            ctx.error("invalid Arduino command")
        else:
            ctx.server.send_command(cmd)


class CommandParser(ABC):
    @abstractmethod
    def parse(self, ctx: CommandContext, args: list[str]) -> Optional[Command]:
        pass


class NoArgumentCommandParser(CommandParser):
    def __init__(self, make_cmd: Callable[[], Command]):
        self._make_cmd = make_cmd

    def parse(self, ctx: CommandContext, args: list[str]) -> Optional[Command]:
        if len(args) > 0:
            ctx.warn("command does not accept arguments")

        return self._make_cmd()


class StringArgumentCommandParser(CommandParser):
    def __init__(self, make_cmd: Callable[[str], Command]):
        self._make_cmd = make_cmd

    def parse(self, ctx: CommandContext, args: list[str]) -> Optional[Command]:
        if len(args) == 0:
            ctx.error("expected one string argument")
            return None

        if len(args) > 1:
            ctx.warn("extraneous arguments")

        return self._make_cmd(args[0])


COMMAND_PARSER_MAP = {
    "connect": lambda: StringArgumentCommandParser(ConnectCommand),
    "continuous": lambda: NoArgumentCommandParser(EnableContinuousMeasurementCommand),
    "!continuous": lambda: NoArgumentCommandParser(DisableContinuousMeasurementCommand),
    "disconnect": lambda: NoArgumentCommandParser(DisconnectCommand),
    "exit": lambda: NoArgumentCommandParser(QuitCommand),
    "help": lambda: NoArgumentCommandParser(HelpCommand),
    "quit": lambda: NoArgumentCommandParser(QuitCommand),
    "send": lambda: StringArgumentCommandParser(SendCommand),
}


class Cli(App):
    def __init__(self, server: Server):
        self._server = server

    def run(self):
        self._server.attach_client(self)
        self._run()
        self._server.detach_client()

    def _run(self):
        cmd_ctx = CommandContext(self._server)

        while True:
            try:
                line = input("> ")
            except (EOFError, KeyboardInterrupt):
                break

            words = line.split()
            if len(words) == 0:
                continue

            cmd_name = words[0]
            cmd_args = words[1:]

            try:
                make_cmd_parser = COMMAND_PARSER_MAP[cmd_name]
            except KeyError:
                cmd_ctx.error("unrecognized command")
                continue

            cmd_parser = make_cmd_parser()
            cmd = cmd_parser.parse(cmd_ctx, cmd_args)
            if cmd is None:
                continue

            ctl_flow = cmd.execute(cmd_ctx)
            if ctl_flow == ControlFlow.BREAK:
                break

    def notify_measurement(self, measure: protocol.Measurement):
        pass

    def notify_connection_made(self):
        pass

    def notify_connection_lost(self):
        pass

    def notify_arduino_state(self, kind: protocol.StateKind):
        pass
