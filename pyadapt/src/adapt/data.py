from dataclasses import dataclass
from enum import Enum
import math
import threading


FIELD_COUNT = 6

LBS_PER_NEWTON = 0.224809
DEGS_PER_RAD = 57.295779513082320876798154814105


def div_or_inf(a: float, b: float) -> float:
    """
    Attempts to divide two floating-point numbers, returning infinity if the
    divisor is zero.

    The infinity returned in the zero-divisor case has the appropriate sign
    according to the signs of the operands.
    """
    try:
        return a / b
    except ZeroDivisionError:
        return math.copysign(float("inf"), a * b)


@dataclass(frozen=True)
class Measurement:
    """
    A measurement received from the Arduino.

    Attributes:
        timestamp_us: The time of measurement, as reported by the Arduino
                        micros() function.
        angle_rad: The angle of deflection, in radians.
        force_n: The force registered by the load cell, in newtons.
    """

    timestamp_us: int
    angle_rad: float
    force_n: float


class FieldKind(Enum):
    """
    A kind of data field.

    Attributes:
        TIMESTAMP_US: The time of measurement, as reported by the Arduino
                        micros() function. Has type 'int'.
        ANGLE_DEG: The angle of deflection, in degrees. Has type 'float'.
        FORCE_LB: The force registered by the load cell, in pounds. Has type
                    'float'.
        MOMENT_NM: The torque, in newton-meters. The lever arm length is the
                     'lever_arm_m' parameter used to construct the
                     DataProcessor. Has type 'float'.
        STRESS_PA: The stress applied to the load cell, in Pascals. Has type
                     'float'.
        ROT_STIFFNESS_NMPR: The rotational stiffness, in newton-meters per
                              radian. Calculated based on the applied moment
                              (MOMENT_NM) and the deflection angle (ANGLE_RAD).
                              Has type 'float'.
    """

    TIMESTAMP_US = 0
    ANGLE_DEG = 1
    FORCE_LB = 2
    MOMENT_NM = 3
    STRESS_PA = 4
    ROT_STIFFNESS_NMPR = 5


@dataclass(frozen=True)
class DataPoint:
    """
    A single data instance.

    Attributes:
        timestamp_us: The time of measurement, as reported by the Arduino
                        micros() function.
        angle_deg: The angle of deflection, in degrees.
        force_lb: The force registered by the load cell, in pounds.
        moment_nm: The torque, in newton-meters. The lever arm length is the
                     'lever_arm_m' parameter used to construct the
                     DataProcessor.
        stress_pa: The stress applied to the load cell, in Pascals.
        rot_stiffness_nmpr: The rotational stiffness, in newton-meters per
                              radian. Calculated based on the applied moment
                              (moment_nm) and the deflection angle (angle_rad).
    """

    timestamp_us: int
    angle_deg: float
    force_lb: float
    moment_nm: float
    stress_pa: float
    rot_stiffness_nmpr: float


class Data:
    """
    An immutable view of a list of recorded data instances.
    """

    def __init__(self, count: int, table: list[list]):
        """
        Args:
            count: The number of data instances.
            table: The lookup table of data. Has length FIELD_COUNT. The element
                     at index 'i' is the list of 'count' values for the data
                     field of kind 'i'. Example: the element at index
                     FieldKind.FORCE_N is the list of 'count' force values.
        """
        self._count = count
        self._table = table

    def __len__(self):
        """
        Returns the number of data instances.
        """
        return self._count

    # TODO: could implement __getitem__ as well

    def __iter__(self):
        """
        Iterates data instances.
        """
        for i in range(self._count):
            yield DataPoint(*[self._table[j][i] for j in range(FIELD_COUNT)])

    def get_field_values(self, field_kind: FieldKind) -> list:
        """
        Returns the list of values for a particular data field, across all data
        instances.
        """
        # The data is represented the way that it is so that this operation is
        # efficient (constant time).
        return self._table[field_kind.value]


class DataBuilder:
    """
    A mutable, append-only list of data instances.

    This type is thread-safe.
    """

    def __init__(self):
        self._lock = threading.Lock()
        self._count = 0
        # This is a lookup table that maps a field kind to the list of values
        # for that field, in sequential order.
        self._table = [[] for i in range(FIELD_COUNT)]

    def clear(self):
        """
        Deletes all data instances.
        """
        with self._lock:
            self._count = 0
            # Erase recorded values for each kind of field.
            for i in range(FIELD_COUNT):
                self._table[i].clear()

    def append(self, point: DataPoint):
        """
        Appends a data instance.
        """
        with self._lock:
            self._count += 1
            # Append each field value to its corresponding list.
            self._table[FieldKind.TIMESTAMP_US.value].append(point.timestamp_us)
            self._table[FieldKind.ANGLE_DEG.value].append(point.angle_deg)
            self._table[FieldKind.FORCE_LB.value].append(point.force_lb)
            self._table[FieldKind.MOMENT_NM.value].append(point.moment_nm)
            self._table[FieldKind.STRESS_PA.value].append(point.stress_pa)
            self._table[FieldKind.ROT_STIFFNESS_NMPR.value].append(
                point.rot_stiffness_nmpr
            )

    @property
    def data(self) -> Data:
        with self._lock:
            table_copy = [self._table[i][:] for i in range(FIELD_COUNT)]
            return Data(self._count, table_copy)


class DataProcessor:
    """
    Records incoming measurements.

    This type is thread-safe.
    """

    def __init__(self, lever_arm_m: float, force_area_m2: float):
        self._lever_arm_m = lever_arm_m
        self._force_area_m2 = force_area_m2
        self._data_builder = DataBuilder()

    def clear(self):
        """
        Deletes previously recorded data.
        """
        self._data_builder.clear()

    def feed(self, measure: Measurement):
        """
        Appends a new data instance from an Arduino measurement.
        """
        # TODO: is there an idiomatic way to destructure this
        timestamp_us = measure.timestamp_us
        force_n = measure.force_n
        force_lb = LBS_PER_NEWTON * force_n
        angle_rad = measure.angle_rad
        angle_deg = DEGS_PER_RAD * angle_rad

        moment_nm = self._lever_arm_m * force_n
        stress_pa = div_or_inf(force_n, self._force_area_m2)
        rot_stiffness_nmpr = div_or_inf(moment_nm, angle_deg)

        data_point = DataPoint(
            timestamp_us, angle_deg, force_lb, moment_nm, stress_pa, rot_stiffness_nmpr
        )
        self._data_builder.append(data_point)

    @property
    def data(self) -> Data:
        """
        An immutable view of recorded data.
        """
        return self._data_builder.data
