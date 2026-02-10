import copy
from dataclasses import dataclass
from threading import Thread


@dataclass
class DataPoint:
    timestamp_us: int
    angle_rad: float
    force_n: float
    moment_nm: float
    stress_pa: float
    rot_stiffness_nmpr: float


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


class DataProcessor:
    def __init__(self, lever_arm_m: float, force_area_m2: float):
        self._data = []
        self._lever_arm_m = lever_arm_m
        self._force_area_m2 = force_area_m2

    def feed(self, timestamp_us: int, angle_rad: float, force_n: float):
        moment_nm = self._lever_arm_m * force_n
        stress_pa = force_n / self._force_area_m2
        rot_stiffness_nmpr = div_or_inf(moment_nm, angle_rad)

        point = DataPoint(
            timestamp_us, angle_rad, force_n, moment_nm, stress_pa, rot_stiffness_nmpr
        )
        self._data.append(point)

    @property
    def data(self) -> list[DataPoint]:
        return copy.deepcopy(self._data)


class DataWorker:
    def __init__(self):
        self._thread = Thread(target=self._work)
        self._thread_is_started = False
        self._is_working = False
        # self._proc = DataProcessor()

    def close(self):
        if self._thread_is_started:
            self._thread.join()

    @property
    def is_working(self) -> bool:
        return self._is_working

    def start(self):
        self._ensure_thread_is_started()
        # TODO

    def _ensure_thread_is_started(self):
        if not self._thread_is_started:
            self._thread.start()
            self._thread_is_started = True

    def stop(self):
        # TODO
        pass

    def _work(self):
        # TODO
        pass

    @property
    def data(self) -> list[DataPoint]:
        # TODO
        pass
