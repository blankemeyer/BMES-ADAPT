from abc import ABC, abstractmethod
from dataclasses import dataclass
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.pyplot as plt
import tkinter as tk
from tkinter import Tk, ttk, filedialog, simpledialog, messagebox

FIGURE_WIDTH = 5
FIGURE_HEIGHT = 3

DEFAULT_DURATION_MS = 150
MIN_DURATION_MS = 1
MAX_DURATION_MS = 10700
DURATION_INCREMENT_MS = 1
KEY_HOLD_MOVE_DURATION_MS = 20000

MIN_FORCE_LB = 1
MAX_FORCE_LB = 50
FORCE_INCREMENT_LB = 0.1

MIN_YOUNGS_MODULUS = 0.1
MAX_YOUNGS_MODULUS = 1000
YOUNGS_MODULUS_INCREMENT = 0.1

PLACEHOLDER_DIRECTORY_TEXT = "Enter directory path"

YOUNGS_MODULUS_MAP = {
    "Carbon fiber reinforced plastic": 150,  # TODO
}


@dataclass
class InitialState:
    have_connection: bool


class Widget(ABC):
    @abstractmethod
    def pack(self, **kwargs):
        pass

    @abstractmethod
    def grid(self, **kwargs):
        pass


class Plot(Widget):
    def __init__(self, **kwargs):
        master = kwargs["master"]
        width = kwargs["width"]
        height = kwargs["height"]
        self._fig, self._ax = plt.subplots(figsize=(width, height))
        self._canvas = FigureCanvasTkAgg(self._fig, master=master)
        self._x_label = kwargs["x_label"]
        self._y_label = kwargs["y_label"]
        self._set_labels()

    def update(self, x_data, y_data):
        self._ax.clear()
        self._ax.scatter(x_data, y_data)
        self._set_labels()
        self._ax.set_xlim(min(x_data) - 2, max(x_data) + 2)
        self._ax.set_ylim(min(y_data) - 0.2, max(y_data) + 0.2)
        self._canvas.draw()

    def _set_labels(self):
        self._ax.set_xlabel(self._x_label)
        self._ax.set_ylabel(self._y_label)

    def clear(self):
        # TODO: does this work
        self._ax.clear()
        self._canvas.draw()

    def pack(self, **kwargs):
        self._canvas.get_tk_widget().pack(**kwargs)

    def grid(self, **kwargs):
        self._canvas.get_tk_widget().grid(**kwargs)


class AngleMomentPlot(Plot):
    def __init__(self, master, width, height):
        super().__init__(
            master=master,
            width=width,
            height=height,
            x_label="Angle (rad)",
            y_label="Moment (Nm)",
        )


class StrainStressPlot(Plot):
    def __init__(self, master, width, height):
        super().__init__(
            master=master,
            width=width,
            height=height,
            x_label="Stress (Pa)",
            y_label="Strain",
        )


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

    def pack(self, **kwargs):
        self._entry.pack(**kwargs)

    def grid(self, **kwargs):
        self._entry.grid(**kwargs)


class YoungsModulusSpinbox(Widget):
    def __init__(self, master):
        self._spinbox = ttk.Spinbox(
            master,
            from_=MIN_YOUNGS_MODULUS,
            to=MAX_YOUNGS_MODULUS,
            increment=YOUNGS_MODULUS_INCREMENT,
        )

    def get(self) -> float:
        return float(self._spinbox.get())

    def set(self, val: float):
        self._spinbox.delete(0, tk.END)
        self._spinbox.insert(0, str(val))

    def pack(self, **kwargs):
        self._spinbox.pack(**kwargs)

    def grid(self, **kwargs):
        self._spinbox.grid(**kwargs)


class MaterialListbox(Widget):
    def __init__(self, master):
        self._listbox = tk.Listbox(master, selectmode=tk.SINGLE, width=35)
        self._refresh()

    def add(self, material: str):
        if material not in YOUNGS_MODULUS_MAP:
            self._listbox.insert(tk.END, material)

    def _refresh(self):
        self._listbox.delete(0, tk.END)
        max_width = max((len(mat) for mat in YOUNGS_MODULUS_MAP.keys()), default=20)
        self._listbox.config(width=max(max_width + 2, 20))
        for mat in YOUNGS_MODULUS_MAP.keys():
            self._listbox.insert(tk.END, mat)

    def get(self) -> str:
        selection = self._listbox.curselection()
        if not selection:
            return ""
        return self._listbox.get(selection[0])

    def pack(self, **kwargs):
        self._listbox.pack(**kwargs)

    def grid(self, **kwargs):
        self._listbox.grid(**kwargs)


class ConnectDialog:
    def __init__(self, master, app):
        self._app = app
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

        for port in sorted(self._app.serial_ports):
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
        self._app.connect(port)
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

    def pack(self, **kwargs):
        self._text.pack(**kwargs)

    def grid(self, **kwargs):
        self._text.grid(**kwargs)

class Tooltip:
    """A tooltip that appears on hover and disappears when the mouse leaves."""
    def __init__(self, widget, text):
        self.widget = widget
        self.text = text
        self.tooltip = None
        self.widget.bind("<Enter>", self._on_enter)
        self.widget.bind("<Leave>", self._on_leave)

    def _on_enter(self, event):
        if self.tooltip is None:
            # Create tooltip window
            self.tooltip = tk.Toplevel(self.widget)
            self.tooltip.wm_overrideredirect(True)
            
            # Create text label
            label = tk.Label(
                self.tooltip,
                text=self.text,
                background="#ffffe0",
                relief=tk.SOLID,
                borderwidth=1,
                wraplength=300,
                justify=tk.LEFT,
                padx=10,
                pady=5,
                font=("Arial", 9),
            )
            label.pack()
            
            # Position tooltip near mouse
            x = event.x_root + 10
            y = event.y_root + 10
            self.tooltip.wm_geometry(f"+{x}+{y}")

    def _on_leave(self, event):
        if self.tooltip is not None:
            self.tooltip.destroy()
            self.tooltip = None

class Ui:
    def __init__(self, app, init_state: InitialState):
        self._app = app
        self._root = Tk()
        self._use_arrow_keys = tk.BooleanVar(master=self._root, value=True)
        self._register_styles()
        self._init_root(app, init_state)
        if not init_state.have_connection:
            self._disable_arduino_ui()

        self._layout_root()
        self._bind_actuator_keys()

    def _register_styles(self):
        self._estop_style = ttk.Style()
        self._estop_style.configure("EStop.TButton", background="red")

        self._connect_style = ttk.Style()
        self._connect_style.configure("Connect.TButton", background="orange")

        self._actuator_section_style = ttk.Style()
        self._actuator_section_style.configure(
            "ActuatorSection.TLabelframe",
            background="#f8f8f8",
        )
        self._actuator_section_style.configure(
            "ActuatorSection.TLabelframe.Label",
            background="#f8f8f8",
        )
        self._actuator_section_style.configure(
            "SelectedActuatorSection.TLabelframe",
            background="#e8f0ff",
        )
        self._actuator_section_style.configure(
            "SelectedActuatorSection.TLabelframe.Label",
            background="#e8f0ff",
        )

    def _init_root(self, app, init_state):
        self._root.title("Data Visualizer")
        self._root.geometry("1000x1500")
        self._root.minsize(750, 400)
        self._root.resizable(width=True, height=True)
        self._root.grid_rowconfigure(1, weight=0)
        self._root.grid_columnconfigure(1, weight=0)
        self._root.protocol("WM_DELETE_WINDOW", self._app.close)

        self._top_frame = ttk.Frame(self._root)
        self._body_frame = ttk.Frame(self._root)
        self._term_frame = ttk.LabelFrame(self._root, text="Terminal")

        self._init_top_frame(app, init_state)
        self._init_body_frame(app, init_state)
        self._init_term_frame()

    def _init_top_frame(self, app, init_state: InitialState):
        self._dir_entry = DirectoryEntry(self._top_frame)
        self._browse_btn = ttk.Button(
            self._top_frame, text="Browse...", command=self._browse_directory
        )
        self._export_btn = ttk.Button(
            self._top_frame, text="Export", command=app.export_all
        )
        self._status_label = ttk.Label(self._top_frame)
        self._conn_toggle = ttk.Button(self._top_frame, style="Connect.TButton")

        self._init_conn_toggle(init_state)

    def _layout_body_frame(self):
        self._paned.pack(fill=tk.BOTH, expand=True)

    def _init_conn_toggle(self, init_state: InitialState):
        if init_state.have_connection:
            self._setup_disconnect_button()
        else:
            self._setup_connect_button()

    def _init_body_frame(self, app, init_state: InitialState):
        self._paned = ttk.PanedWindow(self._body_frame, orient=tk.HORIZONTAL)
        self._data_frame = ttk.LabelFrame(self._paned, text="Data Collection")
        self._right_frame = ttk.Frame(self._paned, width=100)
        self._right_frame.grid(row=0, column=0, sticky="nsew")


        self._paned.add(self._data_frame, weight=1)
        self._paned.add(self._right_frame, weight=0)

        self._init_data_frame(app)
        self._init_right_frame(init_state)

    def _init_data_frame(self, app):
        self._am_plot = AngleMomentPlot(self._data_frame, FIGURE_WIDTH, FIGURE_HEIGHT)
        self._ss_plot = StrainStressPlot(self._data_frame, FIGURE_WIDTH, FIGURE_HEIGHT)
        self._data_ctl_frame = ttk.Frame(self._data_frame)

        self._init_data_ctl_frame()

    def _init_data_ctl_frame(self):
        self._data_toggle = ttk.Button(self._data_ctl_frame)
        self._clear_btn = ttk.Button(
            self._data_ctl_frame, text="Clear", command=self._clear_plots
        )

        self._setup_start_button()

    def _init_right_frame(self, init_state):
        # Create actuator header frame with title and info icon
        self._actuator_header = ttk.Frame(self._right_frame)
        self._actuator_label = ttk.Label(self._actuator_header, text="Actuator", font=("TkDefaultFont", 10, "bold"))
        self._actuator_info_btn = ttk.Label(
            self._actuator_header,
            text="ⓘ",
            font=("TkDefaultFont", 12),
            foreground="blue",
            cursor="coffee_mug",
        )
        
        self._actuator_frame = ttk.LabelFrame(self._right_frame, text="")  # Empty text since we have header

        #do the same for the youngs frame, explaining the different things
        self._youngs_header = ttk.Frame(self._right_frame)
        self._youngs_label = ttk.Label(self._youngs_header, text="Young's Modulus", font=("TkDefaultFont", 10, "bold"))
        self._youngs_info_btn = ttk.Label(
            self._youngs_header,
            text="ⓘ",
            font=("TkDefaultFont", 12),
            foreground="blue",
            cursor="coffee_mug",
        )
        self._youngs_frame = ttk.LabelFrame(self._right_frame, text="")
        self._notes_frame = ttk.LabelFrame(self._right_frame, text="Notes")
        self._notes = Notes(self._notes_frame)
        
        # Add tooltip to info button
        self._actuator_tooltip = Tooltip(
            self._actuator_info_btn,
            "Actuator Controls:\n"
            "• PID: Set a specific force to approximate\n"
            "• Timed Control: Extend/Retract for a set duration\n"
            "• Fully Retract: Actuator automatically returns to initial position\n"
            "• Arrow Keys: Hold arrow keys to move (if checked)\n"
        )

        # Add tooltip to info button
        self._youngs_tooltip = Tooltip(
            self._youngs_info_btn,
            "Young's Modulus:\n"
            "• Use the Name and Young's Modulus fields to add a new material and its properties to the options\n"
            "• Press 'Add Material' when complete\n"
            "• Select desired material from options box, and select 'Apply' for the corresponding Young's Modulus to show in the spinbox \n"
        )

        self._init_actuator_frame()
        self._init_youngs_frame()

    def _init_actuator_frame(self):
        self._pid_frame = ttk.LabelFrame(
            self._actuator_frame,
            text="PID",
            style="ActuatorSection.TLabelframe",
        )
        self._manual_frame = ttk.LabelFrame(
            self._actuator_frame,
            text="Timed Control",
            style="ActuatorSection.TLabelframe",
        )
        self._arrow_frame = ttk.LabelFrame(
            self._actuator_frame,
            text="Arrow Control",
            style="ActuatorSection.TLabelframe",
        )
        self._stop_actuator_btn = ttk.Button(
            self._actuator_frame,
            text="Stop",
            style="EStop.TButton",
            command=self._stop_actuator,
        )
        self._fully_retract_btn = ttk.Button(
            self._actuator_frame,
            text="Fully Retract",
            command=self._fully_retract_actuator,
        )
        self._use_arrow_check = ttk.Checkbutton(
            self._arrow_frame,
            text="Use Arrow Keys to Move Actuator",
            variable=self._use_arrow_keys,
            command=self._on_arrow_checkbox_changed,
        )

        self._init_pid_frame()
        self._init_manual_frame()
        self._set_active_actuator_section("pid")
        self._bind_actuator_section_clicks()

    def _init_pid_frame(self):
        self._force_frame = ttk.Frame(self._pid_frame)
        self._set_force_btn = ttk.Button(
            self._pid_frame, text="Set Force", command=self._set_force
        )

        self._init_force_frame()

    def _init_force_frame(self):
        self._force_spinbox = ttk.Spinbox(
            self._force_frame,
            from_=MIN_FORCE_LB,
            to=MAX_FORCE_LB,
            increment=FORCE_INCREMENT_LB,
        )
        self._force_label = ttk.Label(self._force_frame, text="lb")

    def _init_manual_frame(self):
        self._duration_frame = ttk.Frame(self._manual_frame)
        self._extend_btn = ttk.Button(
            self._manual_frame, text="Extend", command=self._extend_actuator
        )
        self._retract_btn = ttk.Button(
            self._manual_frame, text="Retract", command=self._retract_actuator
        )

        self._init_duration_frame()

    def _init_duration_frame(self):
        self._duration_spinbox = ttk.Spinbox(
            self._duration_frame,
            from_=MIN_DURATION_MS,
            to=MAX_DURATION_MS,
            increment=DURATION_INCREMENT_MS,
        )
        self._duration_label = ttk.Label(self._duration_frame, text="ms")

    def _init_youngs_frame(self):
        self._youngs_spinbox = YoungsModulusSpinbox(self._youngs_frame)
        self._mat_listbox = MaterialListbox(self._youngs_frame)
        self._apply_mat_btn = ttk.Button(
            self._youngs_frame, text="Apply", command=self._apply_material
        )

        # fields for adding a new material
        self._new_mat_frame = ttk.Frame(self._youngs_frame)
        self._new_mat_name_entry = ttk.Entry(self._new_mat_frame)
        self._new_mat_value_entry = ttk.Entry(self._new_mat_frame)
        self._add_mat_btn = ttk.Button(
            self._new_mat_frame, text="Add Material", command=self._add_material
        )


    def _init_term_frame(self):
        self._cmd_entry = ttk.Entry(self._term_frame)
        self._send_btn = ttk.Button(self._term_frame, text="Send")

    def _layout_root(self):
        self._top_frame.pack(side=tk.TOP, fill=tk.X)
        self._body_frame.pack(side=tk.TOP, fill=tk.BOTH, expand=True)
        self._term_frame.pack(side=tk.BOTTOM, fill=tk.X)

        self._layout_top_frame()
        self._layout_body_frame()
        self._layout_term_frame()

    def _layout_top_frame(self):
        self._dir_entry.pack(side=tk.LEFT)
        self._browse_btn.pack(side=tk.LEFT)
        self._export_btn.pack(side=tk.LEFT)
        self._conn_toggle.pack(side=tk.RIGHT, padx=5)
        self._status_label.pack(side=tk.RIGHT, padx=5)

    def _layout_body_frame(self):
        # pack the paned window instead of individual frames
        self._paned.pack(side=tk.TOP, fill=tk.BOTH, expand=True)

        # layout contents of the subframes as before
        self._layout_data_frame()
        self._layout_right_frame()

    def _layout_data_frame(self):
        self._data_ctl_frame.pack(side=tk.TOP, fill=tk.X)
        self._am_plot.pack(side=tk.TOP, fill=tk.BOTH, expand=True)
        self._ss_plot.pack(side=tk.TOP, fill=tk.BOTH, expand=True)

        self._layout_data_ctl_frame()

    def _layout_data_ctl_frame(self):
        self._clear_btn.pack(side=tk.LEFT)
        self._data_toggle.pack(side=tk.RIGHT)

    def _layout_right_frame(self):
        # Pack youngs header with info icon
        self._youngs_header.pack(side=tk.TOP, fill=tk.X, padx=5, pady=(5, 2))
        self._youngs_label.pack(side=tk.LEFT)
        self._youngs_info_btn.pack(side=tk.LEFT, padx=(5, 0))
        
        self._youngs_frame.pack(side=tk.TOP, fill=tk.X, expand=True)
        
        # Pack actuator header with info icon
        self._actuator_header.pack(side=tk.TOP, fill=tk.X, padx=5, pady=(5, 2))
        self._actuator_label.pack(side=tk.LEFT)
        self._actuator_info_btn.pack(side=tk.LEFT, padx=(5, 0))
        
        self._actuator_frame.pack(side=tk.TOP, padx=5, pady=2)
        self._notes_frame.pack(side=tk.TOP, padx=5, pady=2)
        
        self._layout_actuator_frame()
        self._layout_youngs_frame()
        self._layout_notes_frame()

    def _layout_notes_frame(self):
        
        self._notes_frame.pack(side=tk.BOTTOM, fill=tk.X)
        
        self._notes.pack(fill=tk.BOTH, expand=True)

    def _layout_actuator_frame(self):
        self._pid_frame.pack(side=tk.TOP, fill=tk.X, padx=5, pady=2)
        self._manual_frame.pack(side=tk.TOP, fill=tk.X, padx=5, pady=2)
        self._arrow_frame.pack(side=tk.TOP, fill=tk.X, padx=5, pady=2)
        
        # Pack stop and fully retract buttons side by side
        button_frame = ttk.Frame(self._actuator_frame)
        button_frame.pack(side=tk.TOP, fill=tk.X, padx=5, pady=(10, 5))
        self._stop_actuator_btn.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=2, ipady=10)
        self._fully_retract_btn.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=2, ipady=10)

        self._use_arrow_check.pack(side=tk.LEFT, padx=5, pady=(5, 5))
        self._layout_pid_frame()
        self._layout_manual_frame()

    def _layout_manual_frame(self):
        self._duration_frame.grid(row=0, column=0, columnspan=2)
        self._extend_btn.grid(row=1, column=0)
        self._retract_btn.grid(row=1, column=1)

        self._layout_duration_frame()

    def _layout_duration_frame(self):
        self._duration_spinbox.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self._duration_label.pack(side=tk.LEFT)

    def _layout_pid_frame(self):
        self._force_frame.pack(side=tk.TOP)
        self._set_force_btn.pack(side=tk.TOP)

        self._layout_force_frame()

    def _layout_force_frame(self):
        self._force_spinbox.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self._force_label.pack(side=tk.LEFT)

    def _layout_youngs_frame(self):
        self._youngs_frame.columnconfigure(1, weight=1)
        self._youngs_frame.columnconfigure(2, weight=1)

        self._youngs_spinbox.grid(row=0, column=0, padx=(0, 5), sticky="w")
        self._mat_listbox.grid(row=0, column=1, columnspan=2, sticky="w")
        self._apply_mat_btn.grid(row=1, column=1, sticky="ew")

        # add new material inputs below existing controls
        self._new_mat_frame.grid(row=2, column=0, columnspan=2, pady=(10,0), sticky="ew")
        ttk.Label(self._new_mat_frame, text="Name:").grid(row=0, column=0)
        self._new_mat_name_entry.grid(row=0, column=1, sticky="ew")
        ttk.Label(self._new_mat_frame, text="Young's modulus (GPa):").grid(row=1, column=0)
        self._new_mat_value_entry.grid(row=1, column=1, sticky="ew") 
        self._add_mat_btn.grid(row=2, column=0, columnspan=2, pady=(5,0), sticky="ew")

    def _layout_term_frame(self):
        self._send_btn.pack(side=tk.RIGHT)
        self._cmd_entry.pack(side=tk.RIGHT, fill=tk.X, expand=True)

    def close(self):
        self._root.quit()

    def run(self):
        self._root.mainloop()

    def show_export_success_msg(self, prefix):
        messagebox.showinfo(
            "Export",
            f"Exported successfully to {prefix}",
        )

    def _browse_directory(self):
        self._dir_entry.set(filedialog.askdirectory())

    def _bind_actuator_keys(self):
        self._left_arrow_held = False
        self._right_arrow_held = False
        self._pid_active = False

        self._root.bind_all("<KeyPress-Left>", self._on_left_press)
        self._root.bind_all("<KeyPress-Right>", self._on_right_press)
        self._root.bind_all("<KeyRelease-Left>", self._on_left_release)
        self._root.bind_all("<KeyRelease-Right>", self._on_right_release)

    def ignore_arrow_event(self, event):
        
        is_text_widget = isinstance(event.widget, (tk.Entry, ttk.Entry, tk.Text, tk.Spinbox, ttk.Spinbox, tk.Listbox))
        return self._use_arrow_keys.get() and is_text_widget
       

    def _on_left_press(self, event):
        if self.ignore_arrow_event(event):
            return
        if self._left_arrow_held:
            return
        self._left_arrow_held = True
        self._right_arrow_held = False
        self._start_key_motion(extend=False)

    def _on_right_press(self, event):
        if self.ignore_arrow_event(event):
            return
        if self._right_arrow_held:
            return
        self._right_arrow_held = True
        self._left_arrow_held = False
        self._start_key_motion(extend=True)

    def _on_left_release(self, event):
        if self._left_arrow_held:
            self._left_arrow_held = False
            self._stop_key_motion()

    def _on_right_release(self, event):
        if self._right_arrow_held:
            self._right_arrow_held = False
            self._stop_key_motion()

    def _start_key_motion(self, extend: bool):
        if extend:
            self._app.extend_actuator(KEY_HOLD_MOVE_DURATION_MS)
        else:
            self._app.retract_actuator(KEY_HOLD_MOVE_DURATION_MS)

    def _stop_key_motion(self):
        self._app.stop_actuator()

    def _extend_actuator(self):
        self._set_active_actuator_section("manual")
        self._app.extend_actuator(self._duration_ms)

    def _retract_actuator(self):
        self._set_active_actuator_section("manual")
        self._app.retract_actuator(self._duration_ms)

    def _fully_retract_actuator(self):
        self._set_active_actuator_section("manual")
        self._app.retract_actuator(MAX_DURATION_MS)

    def _stop_actuator(self):
        self._app.stop_actuator()

    def _set_force(self):
        self._set_active_actuator_section("pid")
        force = float(self._force_spinbox.get())
        self._app.set_force(force)
        self._pid_active = True

    def _on_arrow_checkbox_changed(self):
        self._set_active_actuator_section("arrow")

    def _set_active_actuator_section(self, section: str):
        self._pid_frame.configure(
            style="SelectedActuatorSection.TLabelframe"
            if section == "pid"
            else "ActuatorSection.TLabelframe"
        )
        self._manual_frame.configure(
            style="SelectedActuatorSection.TLabelframe"
            if section == "manual"
            else "ActuatorSection.TLabelframe"
        )
        self._arrow_frame.configure(
            style="SelectedActuatorSection.TLabelframe"
            if section == "arrow"
            else "ActuatorSection.TLabelframe"
        )

    def _bind_actuator_section_clicks(self):
        self._pid_frame.bind(
            "<Button-1>",
            lambda event: self._set_active_actuator_section("pid"),
        )
        self._manual_frame.bind(
            "<Button-1>",
            lambda event: self._set_active_actuator_section("manual"),
        )
        self._arrow_frame.bind(
            "<Button-1>",
            lambda event: self._set_active_actuator_section("arrow"),
        )

        self._force_spinbox.bind(
            "<Button-1>",
            lambda event: self._set_active_actuator_section("pid"),
        )
        self._set_force_btn.bind(
            "<Button-1>",
            lambda event: self._set_active_actuator_section("pid"),
        )
        self._duration_spinbox.bind(
            "<Button-1>",
            lambda event: self._set_active_actuator_section("manual"),
        )
        self._extend_btn.bind(
            "<Button-1>",
            lambda event: self._set_active_actuator_section("manual"),
        )
        self._retract_btn.bind(
            "<Button-1>",
            lambda event: self._set_active_actuator_section("manual"),
        )
        self._fully_retract_btn.bind(
            "<Button-1>",
            lambda event: self._set_active_actuator_section("manual"),
        )
        self._use_arrow_check.bind(
            "<Button-1>",
            lambda event: self._set_active_actuator_section("arrow"),
        )

    
    def _apply_material(self):
        mat = self._mat_listbox.get()
        if not mat or mat not in YOUNGS_MODULUS_MAP:
            return
        youngs = YOUNGS_MODULUS_MAP[mat]
        self._youngs_spinbox.set(youngs)

    def _add_material(self):
        # read entry and update box
        name = self._new_mat_name_entry.get().strip()
        val_txt = self._new_mat_value_entry.get().strip()
        if not name or not val_txt:
            messagebox.showwarning("Add material", "Name and modulus are required")
            return
        try:
            youngs_val = float(val_txt)
        except ValueError:
            messagebox.showwarning("Add material", "Young's modulus must be a number")
            return
        # 
        YOUNGS_MODULUS_MAP[name] = youngs_val
        # new name appears 
        self._mat_listbox._refresh()
        # clear inputs
        self._new_mat_name_entry.delete(0, tk.END)
        self._new_mat_value_entry.delete(0, tk.END)

    def notify_connect(self):
        self._enable_arduino_ui()
        self._setup_disconnect_button()

    def notify_disconnect(self):
        self._disable_arduino_ui()
        self._setup_connect_button()

    def _setup_connect_button(self):
        self._conn_toggle.configure(text="Connect...")
        self._conn_toggle.configure(command=self._show_connect_dialog)

        self._status_label.configure(text="No Arduino connected")

    def _setup_disconnect_button(self):
        self._conn_toggle.configure(text="Disconnect")
        self._conn_toggle.configure(command=self._disconnect)

        self._status_label.configure(text="Arduino connected")

    def _setup_start_button(self):
        self._data_toggle.configure(text="Start")
        self._data_toggle.configure(command=self._start_data_collection)

    def _setup_stop_button(self):
        self._data_toggle.configure(text="Stop")
        self._data_toggle.configure(command=self._stop_data_collection)

    def _enable_arduino_ui(self):
        # TODO: why doesn't tk.NORMAL work
        self._set_arduino_ui_state("!disabled")

    def _disable_arduino_ui(self):
        self._set_arduino_ui_state(tk.DISABLED)

    def _set_arduino_ui_state(self, state: str):
        widgets = [
            # Data
            self._data_toggle,
            # Actuator
            self._actuator_frame,
            self._pid_frame,
            self._force_frame,
            self._force_spinbox,
            self._force_label,
            self._set_force_btn,
            self._manual_frame,
            self._duration_spinbox,
            self._duration_label,
            self._extend_btn,
            self._retract_btn,
            self._stop_actuator_btn,
            self._fully_retract_btn,
            # Terminal
            self._term_frame,
            self._cmd_entry,
            self._send_btn,
        ]

        for w in widgets:
            w.state([state])

    def _show_connect_dialog(self):
        ConnectDialog(self._root, self._app).run()

    def _disconnect(self):
        self._app.disconnect()

    def _start_data_collection(self):
        self._app.start_data_collection()
        self._setup_stop_button()

    def _stop_data_collection(self):
        self._app.stop_data_collection()
        self._setup_start_button()

    def _clear_plots(self):
        self._am_plot.clear()
        self._ss_plot.clear()

    def get_notes(self) -> str:
        return self._notes.get_notes()

    @property
    def _duration_ms(self) -> int:
        return int(self._duration_spinbox.get())

    @property
    def _youngs_modulus(self) -> float:
        return self._youngs_spinbox.get()
