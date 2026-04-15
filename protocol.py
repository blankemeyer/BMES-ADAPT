from abc import ABC, abstractmethod
from collections.abc import Callable
from dataclasses import dataclass
from enum import Enum, StrEnum
from typing import Optional


@dataclass
class Measurement:
    timestamp_us: int
    angle_rad: float
    force_n: float


class StateKind(Enum):
    SETUP = 0
    READY = 1


class Opcode(StrEnum):
    MEASURE = "g"
    SET_FORCE = "f"
    EXTEND = "e"
    RETRACT = "r"
    STOP = "s"


class Command(ABC):
    @property
    @abstractmethod
    def opcode(self) -> Opcode:
        pass

    @property
    def operands(self) -> list[str]:
        return []

    def __str__(self) -> str:
        return str(self.opcode) + ",".join(self.operands)


class MeasureCommand(Command):
    @property
    def opcode(self) -> Opcode:
        return Opcode.MEASURE


class MotionCommand(Command):
    def __init__(self, duration_ms: int):
        self._duration_ms = duration_ms

    @property
    def operands(self) -> list[str]:
        return [str(self._duration_ms)]


class SetForceCommand(Command):
    def __init__(self, force: float):
        self._force = force

    @property
    def opcode(self) -> Opcode:
        return Opcode.SET_FORCE

    @property
    def operands(self) -> list[str]:
        return [str(self._force)]


class ExtendCommand(MotionCommand):
    def __init__(self, duration_ms: int):
        super().__init__(duration_ms)

    @property
    def opcode(self) -> Opcode:
        return Opcode.EXTEND


class RetractCommand(MotionCommand):
    def __init__(self, duration_ms: int):
        super().__init__(duration_ms)

    @property
    def opcode(self) -> Opcode:
        return Opcode.RETRACT


class StopCommand(Command):
    @property
    def opcode(self) -> Opcode:
        return Opcode.STOP


class CommandParser(ABC):
    @abstractmethod
    def parse(self, args: list[str]) -> Optional[Command]:
        pass


class NoArgumentCommandParser(CommandParser):
    def __init__(self, make_cmd: Callable[[], Command]):
        self._make_cmd = make_cmd

    def parse(self, args: list[str]) -> Optional[Command]:
        if len(args) > 0:
            # TODO: raise exception
            return None

        return self._make_cmd()


class MotionCommandParser(CommandParser):
    def __init__(self, make_cmd: Callable[[int], MotionCommand]):
        self._make_cmd = make_cmd

    def parse(self, args: list[str]) -> Optional[Command]:
        if len(args) != 1:
            # TODO: raise exception
            return None

        try:
            duration_ms = int(args[0])
        except ValueError:
            # TODO: raise exception
            return None

        return self._make_cmd(duration_ms)


class SetForceCommandParser(CommandParser):
    def parse(self, args: list[str]) -> Optional[Command]:
        if len(args) != 1:
            # TODO: raise exception
            return None

        try:
            force_lb = float(args[0])
        except ValueError:
            # TODO: raise exception
            return None

        return SetForceCommand(force_lb)


COMMAND_PARSER_MAP = {
    "e": lambda: MotionCommandParser(ExtendCommand),
    "f": lambda: SetForceCommandParser(),
    "g": lambda: NoArgumentCommandParser(MeasureCommand),
    "r": lambda: MotionCommandParser(RetractCommand),
    "s": lambda: NoArgumentCommandParser(StopCommand),
}


def parse_command(cmd: str) -> Optional[Command]:
    words = cmd.split(",")
    if len(words) == 0:
        # TODO: raise exception
        return None

    cmd_name = words[0]
    args = words[1:]

    try:
        make_cmd_parser = COMMAND_PARSER_MAP[cmd_name]
    except KeyError:
        # TODO: raise exception
        return None

    cmd_parser = make_cmd_parser()

    return cmd_parser.parse(args)
