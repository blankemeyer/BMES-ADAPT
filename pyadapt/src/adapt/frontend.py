from abc import ABC, abstractmethod


class Frontend(ABC):
    """
    Drives the backend.

    Classes that implement Frontend typically manage a user interface (UI) that
    provides a means for a user to issue commands to the backend. A frontend
    may also own a BackendObserver so that it is notified when certain backend
    events occur (and can then relay this information to the user).
    """

    @abstractmethod
    def run(self):
        """
        Runs the main loop.

        This function blocks until the application is ready to exit. All
        communication with the backend should be contained here.
        """
        pass
