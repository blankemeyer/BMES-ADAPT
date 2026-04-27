from ..command import Command, MeasureCommand, Opcode
from ..data import Measurement

from abc import ABC, abstractmethod
from enum import Enum
from typing import override


NEWTONS_PER_LBF = 4.44822


def parse_measurement(line: str) -> Measurement:
    timestamp_us = 0  # TODO
    # TODO: handle error
    angle_rad, force_lb = map(float, line.split(",", maxsplit=1))
    force_n = NEWTONS_PER_LBF * force_lb

    return Measurement(timestamp_us, angle_rad, force_n)


class StateContext(ABC):
    """
    Context for Arduino state-based operations and state changes.

    The StateContext class implements the 'context' part of the state pattern.
    (The 'state' part is the State class.) The context has a 'state' property
    which is used by State subclasses to enact state transitions.
    """

    @property
    @abstractmethod
    def state(self) -> "State":
        pass

    @state.setter
    @abstractmethod
    def state(self, state: "State"):
        pass

    @abstractmethod
    def write_command(self, cmd: Command):
        pass

    @abstractmethod
    def notify_measurement(self, measure: Measurement):
        pass


class StateKind(Enum):
    """
    A kind of operating state of the Arduino program.

    This enumeration exists for the benefit of the frontend. State changes
    generate an event which enables the frontend to see what kind of state the
    Arduino is in.

    Attributes:
        SETUP: The Arduino is in the initial setup phase. It is not ready to
                 receive commands.
        READY: The Arduino has completed setup and is ready to receive commands.
    """

    SETUP = 0
    READY = 1


class State(ABC):
    """
    An operating state of the Arduino program.

    The State class, in conjunction with StateContext, implements the state
    pattern. The state dictates how certain client-side operations are done,
    such as sending a command, processing an incoming line, and configuring
    continuous measurement.

    All methods receive a reference to a StateContext. As in the state pattern,
    the state determines its own transitions, and it does so by setting the
    'state' property on the context.
    """

    @property
    @abstractmethod
    def kind(self) -> StateKind:
        """
        The kind of state.
        """
        pass

    @abstractmethod
    def send_command(self, ctx: StateContext, cmd: Command):
        """
        Issues an Arduino command.
        """
        pass

    @abstractmethod
    def handle_incoming_line(self, ctx: StateContext, line: str):
        """
        Processes a text line received from the Arduino.
        """
        pass

    @abstractmethod
    def enable_continuous_measurement(self, ctx: StateContext):
        """
        Enables the continuous measurement mode.
        """
        pass

    @abstractmethod
    def disable_continuous_measurement(self, ctx: StateContext):
        """
        Disables the continuous measurement mode.
        """
        pass


class SetupState(State):
    def __init__(self):
        self._cmd_queue = []
        self._measure_continuously = False

    @property
    @override
    def kind(self) -> StateKind:
        return StateKind.SETUP

    @override
    def send_command(self, ctx: StateContext, cmd: Command):
        # Don't send the command yet: the Arduino is not ready to receive
        # commands. Queue the command for later.
        self._cmd_queue.append(cmd)

    @override
    def handle_incoming_line(self, ctx: StateContext, line: str):
        if line != "a":
            # TODO
            pass

        ctx.state = ReadyState()

        if self._measure_continuously:
            ctx.state.enable_continuous_measurement(ctx)
        else:
            ctx.state.disable_continuous_measurement(ctx)

        # Process the command backlog
        for cmd in self._cmd_queue:
            ctx.state.send_command(ctx, cmd)

    @override
    def enable_continuous_measurement(self, ctx: StateContext):
        self._measure_continuously = True

    @override
    def disable_continuous_measurement(self, ctx: StateContext):
        self._measure_continuously = False


class ReadyState(State):
    def __init__(self):
        self._pending_measures = 0
        self._measure_continuously = False

    @property
    @override
    def kind(self) -> StateKind:
        return StateKind.READY

    @override
    def send_command(self, ctx: StateContext, cmd: Command):
        if cmd.opcode == Opcode.MEASURE:
            self._pending_measures += 1

        ctx.write_command(cmd)

    @override
    def handle_incoming_line(self, ctx: StateContext, line: str):
        if self._pending_measures == 0:
            # TODO: this is unexpected. We shouldn't be getting anything back
            #       unless it's a measurement
            return

        if self._measure_continuously and self._pending_measures == 1:
            ctx.write_command(MeasureCommand())
        else:
            self._pending_measures -= 1

        measure = parse_measurement(line)
        ctx.notify_measurement(measure)

    @override
    def enable_continuous_measurement(self, ctx: StateContext):
        self._measure_continuously = True

        if self._pending_measures == 0:
            ctx.write_command(MeasureCommand())
            self._pending_measures += 1

    @override
    def disable_continuous_measurement(self, ctx: StateContext):
        self._measure_continuously = False
