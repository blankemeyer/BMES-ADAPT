import datetime
from pathlib import Path


class Session:
    def __init__(self):
        self._dir = Path.cwd()

    @property
    def directory(self) -> Path:
        return self._dir

    @directory.setter
    def directory(self, path: Path):
        self._dir = path

    @property
    def export_tree(self) -> Path:
        date = datetime.datetime.now()
        date_str = date.strftime("%Y-%m-%d_%H-%M-%S")

        return self._dir / date_str
