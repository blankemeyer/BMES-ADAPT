from abc import ABC, abstractmethod
from collections.abc import Callable
from enum import Enum
from typing import Optional, override


class Opcode(Enum):
    """
    An Arduino operation code (opcode).

    The opcode of a command determines the operation to be performed.

    Attributes:
        MEASURE: Requests a measurement.
        ANGLE_PID: Sets the PID target angle. The angle setpoint is supplied in
                     an operand in decimal format. If the Arduino is in manual
                     control mode, it switches to PID mode.
        FORCE_PID: Sets the PID target force. The force setpoint is supplied in
                     an operand in decimal format. If the Arduino is in manual
                     control mode, it switches to PID mode.
        EXTEND: Requests the actuator to extend. An optional operand specifies a
                  duration in milliseconds. If no operand is specified, the
                  actuator extends indefinitely. If the Arduino is in PID mode,
                  it switches to manual control mode.
        RETRACT: Requests the actuator to retract. An optional operand specifies
                   a duration in milliseconds. If no operand is specified, the
                   actuator retracts indefinitely. If the Arduino is in PID
                   mode, it switches to manual control mode.
        STOP: Cancels an active actuator motion. If the Arduino is in PID mode,
                it switches to manual control mode.
    """

    MEASURE = "g"
    ANGLE_PID = "a"
    FORCE_PID = "f"
    EXTEND = "e"
    RETRACT = "r"
    STOP = "s"


class Command(ABC):
    """
    A command to be issued to the Arduino.
    """

    @property
    @abstractmethod
    def opcode(self) -> Opcode:
        """
        The operation code.
        """
        pass

    @property
    @abstractmethod
    def operands(self) -> list[str]:
        """
        The list of operands, if any.
        """
        pass

    def __str__(self) -> str:
        return self.opcode.value + ",".join(self.operands)


class MeasureCommand(Command):
    """
    A command that requests a measurement from the Arduino.
    """

    @property
    @override
    def opcode(self) -> Opcode:
        return Opcode.MEASURE

    @property
    @override
    def operands(self) -> list[str]:
        return []


class PidCommand(Command):
    """
    A command that requests a PID setpoint.

    This is an abstract class; the opcode() function must be implemented
    according to the relevant PID process variable.
    """

    def __init__(self, setpoint: float):
        self._setpoint = setpoint

    @property
    @override
    def operands(self) -> list[str]:
        return [str(self._setpoint)]


class ForcePidCommand(PidCommand):
    """
    A command that requests a specific force setpoint.
    """

    def __init__(self, *args, **kwargs):
        """
        See PidCommand for accepted arguments.
        """
        super().__init__(*args, **kwargs)

    @property
    @override
    def opcode(self) -> Opcode:
        return Opcode.FORCE_PID


class AnglePidCommand(PidCommand):
    """
    A command that requests a specific angle setpoint.
    """

    def __init__(self, *args, **kwargs):
        """
        See PidCommand for accepted arguments.
        """
        super().__init__(*args, **kwargs)

    @property
    @override
    def opcode(self) -> Opcode:
        return Opcode.ANGLE_PID


class MotionCommand(Command):
    """
    A command that requests the actuator be manually extended or retracted.
    """

    def __init__(self, duration_ms=None):
        """
        Args:
            duration_ms: The motion duration, in milliseconds. The motion is
                           stopped when the duration elapses. If None (the
                           default), the motion is indefinite.
        """
        self._duration_ms = duration_ms

    @property
    @override
    def operands(self) -> list[str]:
        return [] if self._duration_ms is None else [str(self._duration_ms)]


class ExtendCommand(MotionCommand):
    """
    A command that requests the actuator be manually extended.
    """

    def __init__(self, *args, **kwargs):
        """
        See MotionCommand for accepted arguments.
        """
        super().__init__(*args, **kwargs)

    @property
    @override
    def opcode(self) -> Opcode:
        return Opcode.EXTEND


class RetractCommand(MotionCommand):
    """
    A command that requests the actuator be manually retracted.
    """

    def __init__(self, *args, **kwargs):
        """
        See MotionCommand for accepted arguments.
        """
        super().__init__(*args, **kwargs)

    @property
    @override
    def opcode(self) -> Opcode:
        return Opcode.RETRACT


class StopCommand(Command):
    """
    A command that requests any active actuator motion to be canceled.
    """

    @property
    @override
    def opcode(self) -> Opcode:
        return Opcode.STOP

    @property
    @override
    def operands(self) -> list[str]:
        return []


class NotACommandError(ValueError):
    """
    An exception (a kind of ValueError) raised when a string is to be parsed as
    a command, but the string does not match the syntax of any command.
    """

    pass


class ExpectedOperandCount(ABC):
    """
    A constraint on the number of operands accepted by a command.
    """

    @abstractmethod
    def check(self, actual_count: int) -> bool:
        """
        Checks the actual operand count matches the expected count.

        Returns:
            True if the actual operand count is valid, and False otherwise.
        """
        pass

    @abstractmethod
    def __str__(self):
        """
        Returns a string representing the expected operand count (or range of
        accepted values).
        """
        pass


# TODO: this is a mouthful
class ExactExpectedOperandCount(ExpectedOperandCount):
    """
    A constraint that the number of operands to a command be equal to a
    specified integer.
    """

    def __init__(self, exact_count: int):
        """
        Args:
            exact_count: The exact number of operands expected.
        """
        self._exact_count = exact_count

    @override
    def check(self, actual_count: int) -> bool:
        return actual_count == self._exact_count

    @override
    def __str__(self):
        return f"{self._exact_count}"


# TODO: this is a mouthful
class RangeExpectedOperandCount(ExpectedOperandCount):
    """
    A constraint that the number of operands to a command be within a specified
    range (inclusive).
    """

    def __init__(self, min_count: int, max_count: int):
        """
        Args:
            min_count: The minimum accepted number of operands.
            max_count: The maximum accepted number of operands.
        """
        # TODO: check min < max
        self._min_count = min_count
        self._max_count = max_count

    @override
    def check(self, actual_count: int) -> bool:
        return self._min_count <= actual_count and actual_count <= self._max_count

    @override
    def __str__(self):
        return f"{self._min_count}-{self._max_count}"


# TODO: should introduce specific BadOperandCountError or something
def expect_operand_count(operands: list[str], expected_count: ExpectedOperandCount):
    """
    Ensures the number of operands matches the expected count.

    A NotACommandError exception with an appropriate message is raised if the
    check fails.
    """
    actual_count = len(operands)
    if not expected_count.check(actual_count):
        raise NotACommandError(
            f"command expects {expected_count} operands, found {actual_count}"
        )


class CommandParser(ABC):
    @abstractmethod
    def parse(self, operands: list[str]) -> Command:
        """
        Parses a command from its string representation.

        Args:
            operands: The list of comma-separated operands, if any.

        Returns:
            The parsed command.

        Raises:
            NotACommandError: The string is not recognized as a command.
        """
        pass


class NullaryCommandParser(CommandParser):
    """
    A parser for commands that take no operands.
    """

    def __init__(self, make_cmd: Callable[[], Command]):
        self._make_cmd = make_cmd

    @override
    def parse(self, operands: list[str]) -> Command:
        expect_operand_count(operands, ExactExpectedOperandCount(0))
        return self._make_cmd()


class MotionCommandParser(CommandParser):
    """
    A parser for actuator motion commands.
    """

    def __init__(self, make_cmd: Callable[[Optional[int]], MotionCommand]):
        self._make_cmd = make_cmd

    @override
    def parse(self, operands: list[str]) -> Command:
        expect_operand_count(operands, RangeExpectedOperandCount(0, 1))

        duration_ms = None
        if len(operands) == 1:
            try:
                duration_ms = int(operands[0])
            except ValueError:
                raise NotACommandError("failed to parse 'duration_ms' operand")

        return self._make_cmd(duration_ms)


class PidCommandParser(CommandParser):
    def __init__(self, make_cmd: Callable[[float], PidCommand]):
        self._make_cmd = make_cmd

    @override
    def parse(self, operands: list[str]) -> Command:
        expect_operand_count(operands, ExactExpectedOperandCount(1))

        try:
            setpoint = float(operands[0])
        except ValueError:
            raise NotACommandError("failed to parse 'setpoint' operand")

        return self._make_cmd(setpoint)


# Maps an opcode to a function that constructs a CommandParser.
COMMAND_PARSER_MAP = {
    "g": lambda: NullaryCommandParser(MeasureCommand),
    "a": lambda: PidCommandParser(AnglePidCommand),
    "f": lambda: PidCommandParser(ForcePidCommand),
    "e": lambda: MotionCommandParser(lambda d: ExtendCommand(duration_ms=d)),
    "r": lambda: MotionCommandParser(lambda d: RetractCommand(duration_ms=d)),
    "s": lambda: NullaryCommandParser(StopCommand),
}


def parse_command(s: str) -> Command:
    """
    Parses an Arduino command from a string.

    Args:
        s: The command string.

    Returns:
        The parsed command.

    Raises:
        NotACommandError: 's' is not a recognized command.
    """
    if len(s) == 0:
        raise NotACommandError("missing opcode")

    opcode_str = s[0]
    operands_str = s[1:]
    operands = operands_str.split(",") if len(operands_str) > 0 else []

    try:
        make_parser = COMMAND_PARSER_MAP[opcode_str]
    except KeyError:
        raise NotACommandError(f"'{opcode_str}' is not a recognized opcode")

    parser = make_parser()

    return parser.parse(operands)
