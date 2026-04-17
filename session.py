import datetime
from pathlib import Path


class Session:
    """
    Encapsulates path information for exported files.
    """

    def __init__(self):
        self._dir = Path.cwd()

    @property
    def directory(self) -> Path:
        """
        The path to the directory where exported files will be placed.

        By default, this is the current working directory at the time the
        session was constructed.
        """
        return self._dir

    @directory.setter
    def directory(self, path: Path):
        self._dir = path

    @property
    def export_prefix(self) -> Path:
        """
        The suggested file prefix for a new exported file.

        This is a path within the session directory. The file name is based on
        current timestamp. A proper file extension (e.g., `.csv`) should be
        appended to construct the final path for the export file.
        """

        date = datetime.datetime.now()
        date_str = date.strftime("%Y-%m-%d_%H-%M-%S")

        return self._dir / date_str
