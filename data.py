from protocol import Measurement

import copy
from dataclasses import dataclass
import threading


def signum(x: float) -> int:
    if x > 0:
        return 1
    elif x < 0:
        return -1
    else:
        return 0


def div_or_inf(a: float, b: float) -> float:
    try:
        return a / b
    except ZeroDivisionError:
        return signum(a) * signum(b) * float("inf")


@dataclass
class Data:
    count: int
    timestamps_us: list[int]
    angles_rad: list[float]
    forces_n: list[float]
    moments_nm: list[float]
    stresses_pa: list[float]
    rot_stiffnesses_nmpr: list[float]


class DataProcessor:
    def __init__(self, lever_arm_m: float, force_area_m2: float):
        self._lock = threading.Lock()

        self._count = 0
        self._timestamps_us = []
        self._angles_rad = []
        self._forces_n = []
        self._moments_nm = []
        self._stresses_pa = []
        self._rot_stiffnesses_nmpr = []

        self._lever_arm_m = lever_arm_m
        self._force_area_m2 = force_area_m2

    def clear(self):
        with self._lock:
            self._count = 0
            self._timestamps_us.clear()
            self._angles_rad.clear()
            self._forces_n.clear()
            self._moments_nm.clear()
            self._stresses_pa.clear()
            self._rot_stiffnesses_nmpr.clear()

    def feed(self, measure: Measurement):
        # TODO: is there an idiomatic way to destructure this
        timestamp_us = measure.timestamp_us
        force_n = measure.force_n
        angle_rad = measure.angle_rad

        moment_nm = self._lever_arm_m * force_n
        stress_pa = div_or_inf(force_n, self._force_area_m2)
        rot_stiffness_nmpr = div_or_inf(moment_nm, angle_rad)

        with self._lock:
            self._count += 1
            self._timestamps_us.append(timestamp_us)
            self._angles_rad.append(angle_rad)
            self._forces_n.append(force_n)
            self._moments_nm.append(moment_nm)
            self._stresses_pa.append(stress_pa)
            self._rot_stiffnesses_nmpr.append(rot_stiffness_nmpr)

    @property
    def data(self) -> Data:
        with self._lock:
            return Data(
                self._count,
                copy.deepcopy(self._timestamps_us),
                copy.deepcopy(self._angles_rad),
                copy.deepcopy(self._forces_n),
                copy.deepcopy(self._moments_nm),
                copy.deepcopy(self._stresses_pa),
                copy.deepcopy(self._rot_stiffnesses_nmpr),
            )
