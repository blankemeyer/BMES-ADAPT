from typing import override

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.pyplot as plt

from .widget import Widget

FIGURE_WIDTH = 5
FIGURE_HEIGHT = 3


class Plot(Widget):
    """
    A scatter plot widget.
    """

    def __init__(self, master, x_label: str, y_label: str):
        """
        Args:
            master: The master Tk widget.
            x_label: The X axis label.
            y_label: The Y axis label.
        """
        figure_size = (FIGURE_WIDTH, FIGURE_HEIGHT)
        self._fig, self._ax = plt.subplots(figsize=figure_size)
        self._canvas = FigureCanvasTkAgg(self._fig, master=master)
        self._x_label = x_label
        self._y_label = y_label
        # The labels should be shown even if no data has been plotted yet.
        self._set_labels()

    def update(self, x_data: list, y_data: list):
        """
        Sets the data for the plot.

        'x_data' and 'y_data' must be of the same length. If they are empty, the
        plot is simply cleared.

        Args:
            x_data: The list of X values.
            y_data: The list of Y values.
        """
        self._ax.clear()
        self._set_labels()
        if len(x_data) > 0:
            self._ax.plot(x_data, y_data, marker=".")
            self._ax.set_xlim(min(x_data) - 2, max(x_data) + 2)
            self._ax.set_ylim(min(y_data) - 0.2, max(y_data) + 0.2)

        self._canvas.draw()

    def _set_labels(self):
        self._ax.set_xlabel(self._x_label)
        self._ax.set_ylabel(self._y_label)

    def clear(self):
        """
        Clears the plot.

        This is equivalent to updating the plot without any data.
        """
        self.update([], [])

    @override
    def pack(self, *args, **kwargs):
        self._canvas.get_tk_widget().pack(*args, **kwargs)

    @override
    def grid(self, *args, **kwargs):
        self._canvas.get_tk_widget().grid(*args, **kwargs)
