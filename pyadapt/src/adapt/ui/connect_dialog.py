import tkinter as tk
from tkinter import ttk

from ..backend import Backend
from .. import util


class ConnectDialog:
    def __init__(self, master, backend: Backend):
        self._backend = backend
        self._win = tk.Toplevel(master)
        self._init_win(master)
        self._layout_win()

    def _init_win(self, master):
        self._win.title("Select Device")
        self._win.transient(master)
        self._win.protocol("WM_DELETE_WINDOW", self.close)

        self._port_tree = ttk.Treeview(
            self._win, selectmode=tk.BROWSE, columns=["vid", "pid", "sn", "mfr", "prod"]
        )
        self._connect_btn = ttk.Button(self._win, text="Connect", command=self._connect)

        self._init_port_tree()
        self._init_connect_button()

    def _init_port_tree(self):
        self._port_tree.heading("#0", text="Device")
        self._port_tree.heading("vid", text="VID")
        self._port_tree.heading("pid", text="PID")
        self._port_tree.heading("sn", text="Serial Number")
        self._port_tree.heading("mfr", text="Manufacturer")
        self._port_tree.heading("prod", text="Product")

        for port in sorted(util.get_serial_ports()):
            values = [
                "" if port.vid is None else hex(port.vid),
                "" if port.pid is None else hex(port.pid),
                port.serial_number or "",
                port.manufacturer or "",
                port.product or "",
            ]
            self._port_tree.insert("", tk.END, text=port.device, values=values)

        self._port_tree.bind("<<TreeviewSelect>>", lambda ev: self._on_selection())

    def _init_connect_button(self):
        self._connect_btn.state([tk.DISABLED])

    def _layout_win(self):
        self._port_tree.pack(side=tk.TOP)
        self._connect_btn.pack(side=tk.TOP)

    def _on_selection(self):
        # TODO: why doesn't tk.NORMAL work
        self._connect_btn.state(["!disabled"])

    def _connect(self):
        (item,) = self._port_tree.selection()
        port = self._port_tree.item(item, option="text")
        self._backend.open_port(port)
        self.close()

    def close(self):
        self._win.grab_release()
        self._win.destroy()

    def run(self):
        # Wait until window appears so we can grab
        self._win.wait_visibility()
        self._win.grab_set()
        self._win.focus()
        # Block
        self._win.wait_window()
