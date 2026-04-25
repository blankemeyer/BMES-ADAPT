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

    def get_export_path(self, suffix: str) -> Path:
        """
        Returns the suggested path for a new exported file with the given
        suffix.

        The path is in the session directory. The file name is based on the
        current timestamp.

        Args:
            suffix: The file suffix, including the file extension (if any).

        Returns:
            The suggested file path.
        """
        date = datetime.datetime.now()
        date_str = date.strftime("%Y-%m-%d_%H-%M-%S")

        return self._dir / f"{date_str}{suffix}"
