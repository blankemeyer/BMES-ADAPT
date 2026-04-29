import tkinter as tk
from tkinter import ttk
from typing import override

from .widget import Widget

PLACEHOLDER_DIRECTORY_TEXT = "Enter directory path"


class DirectoryEntry(Widget):
    def __init__(self, master):
        self._var = tk.StringVar()
        self._var.set(PLACEHOLDER_DIRECTORY_TEXT)
        self._entry = ttk.Entry(master, textvariable=self._var)
        self._entry.config(foreground="grey")
        self._entry.bind("<FocusIn>", self._on_focus_in)
        self._entry.bind("<FocusOut>", self._on_focus_out)

    def _on_focus_in(self, event):
        if self._var.get() == PLACEHOLDER_DIRECTORY_TEXT:
            self._var.set("")
            self._entry.config(foreground="black")

    def _on_focus_out(self, event):
        if not self._var.get():
            self._var.set(PLACEHOLDER_DIRECTORY_TEXT)
            self._entry.config(foreground="grey")

    def set(self, text: str):
        self._var.set(text)

    def get(self) -> str:
        return self._var.get()

    @override
    def pack(self, **kwargs):
        self._entry.pack(**kwargs)

    @override
    def grid(self, **kwargs):
        self._entry.grid(**kwargs)


