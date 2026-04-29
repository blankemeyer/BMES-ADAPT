import tkinter as tk
from typing import override

from .widget import Widget


class Notes(Widget):
    def __init__(self, master):
        self._text = tk.Text(master)

    def get_notes(self) -> str:
        """Return the text currently entered in the notes field."""
        return self._text.get("1.0", tk.END).rstrip("\n")

    def set_notes(self, text: str):
            """Replace the contents of the notes field."""
            self._text.delete("1.0", tk.END)
            self._text.insert(tk.END, text)

    @override
    def pack(self, **kwargs):
        self._text.pack(**kwargs)

    @override
    def grid(self, **kwargs):
        self._text.grid(**kwargs)


