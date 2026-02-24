from abc import ABC
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.pyplot as plt
import tkinter as tk
from tkinter import Tk, ttk, filedialog, simpledialog, messagebox

DEFAULT_WIDTH = 1350
DEFAULT_HEIGHT = 800

FIGURE_WIDTH = 5
FIGURE_HEIGHT = 4

DEFAULT_DURATION_MS = 150
MIN_DURATION_MS = 1
MAX_DURATION_MS = 10700

MIN_YOUNGS_MODULUS = 0.1
MAX_YOUNGS_MODULUS = 1000
YOUNGS_MODULUS_INCREMENT = 0.1

PLACEHOLDER_DIRECTORY_TEXT = "Enter directory path"

YOUNGS_MODULUS_MAP = {
    "Carbon fiber reinforced plastic": 150,  # TODO
}


class Plot(ABC):
    def __init__(self, **kwargs):
        parent = kwargs["parent"]
        width = kwargs["width"]
        height = kwargs["height"]
        self._fig, self._ax = plt.subplots(figsize=(width, height))
        self._canvas = FigureCanvasTkAgg(self._fig, master=parent)
        self._canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        self._x_label = kwargs["x_label"]
        self._y_label = kwargs["y_label"]

    def update(self, x_data, y_data):
        self._ax.clear()
        self._ax.scatter(x_data, y_data)
        self._ax.set_xlabel(self._x_label)
        self._ax.set_ylabel(self._y_label)
        self._ax.set_xlim(min(x_data) - 2, max(x_data) + 2)
        self._ax.set_ylim(min(y_data) - 0.2, max(y_data) + 0.2)
        self._canvas.draw()


class AngleMomentPlot(Plot):
    def __init__(self, parent, width, height):
        super().__init__(
            parent=parent,
            width=width,
            height=height,
            x_label="Angle (rad)",
            y_label="Moment (Nm)",
        )


class StrainStressPlot(Plot):
    def __init__(self, parent, width, height):
        super().__init__(
            parent=parent,
            width=width,
            height=height,
            x_label="Stress (Pa)",
            y_label="Strain",
        )


class DirectoryEntry:
    def __init__(self, parent):
        self._var = tk.StringVar()
        self._var.set(PLACEHOLDER_DIRECTORY_TEXT)
        self._entry = ttk.Entry(parent, textvariable=self._var)
        self._entry.config(foreground="grey")
        self._entry.grid(row=0, column=0)

    def set(self, text: str):
        self._var.set(text)

    def get(self) -> str:
        return self._var.get()


class DurationScale:
    def __init__(self, parent):
        self._var = tk.IntVar(value=DEFAULT_DURATION_MS)
        # TODO: Add label
        self._scale = ttk.Scale(
            parent,
            variable=self._var,
            from_=MIN_DURATION_MS,
            to=MAX_DURATION_MS,
            orient=tk.HORIZONTAL,
        )
        self._scale.grid(row=3, column=0, rowspan=2)

    def get(self) -> int:
        return self._var.get()


class YoungsModulusSpinbox:
    def __init__(self, parent):
        self._spinbox = ttk.Spinbox(
            parent,
            from_=MIN_YOUNGS_MODULUS,
            to=MAX_YOUNGS_MODULUS,
            increment=YOUNGS_MODULUS_INCREMENT,
        )
        self._spinbox.grid(row=5, column=0)

    def get(self) -> float:
        return float(self._spinbox.get())

    def set(self, val: float):
        self._spinbox.delete(0, tk.END)
        self._spinbox.insert(0, str(val))

class MaterialListbox:
    def __init__(self, parent):
        self._listbox = tk.Listbox(parent, selectmode=tk.SINGLE)
        self._listbox.grid(row=5, column=1)
        self._listbox.insert(tk.END, *list(YOUNGS_MODULUS_MAP.keys()))

    def get(self) -> str:
        return self._listbox.get(0, 0)


class Ui:
    def __init__(self, app):
        self._app = app
        self._tk = Tk()

        # Top Frame

        self._top_frame = ttk.Frame(self._tk)
        self._top_frame.grid(row=0, column=0, sticky="ew")

        self._dir_entry = DirectoryEntry(self._top_frame)

        ttk.Button(self._top_frame, text="Browse", command=self._browse_directory).grid(
            row=0, column=1
        )

        # Middle Frame

        self._mid_frame = ttk.Frame(self._tk)
        self._mid_frame.grid(row=1, column=0, sticky="nsew")

        self._am_plot = AngleMomentPlot(self._mid_frame, FIGURE_WIDTH, FIGURE_HEIGHT)
        self._ss_plot = StrainStressPlot(self._mid_frame, FIGURE_WIDTH, FIGURE_HEIGHT)

        # Right Frame

        self._right_frame = ttk.Frame(self._tk)
        self._right_frame.grid(row=1, column=1, rowspan=2, sticky="ns")

        self._duration_scale = DurationScale(self._right_frame)
        self._youngs_spinbox = YoungsModulusSpinbox(self._right_frame)
        self._mat_listbox = MaterialListbox(self._right_frame)

        ttk.Button(self._right_frame, text="Export", command=app.export_all).grid(
            row=0, column=0, columnspan=2
        )
        ttk.Button(
            self._right_frame, text="Stop", command=app.stop_data_collection
        ).grid(row=1, column=1)

        ttk.Button(
            self._right_frame, text="Extend", command=self._extend_actuator
        ).grid(row=4, column=0)
        ttk.Button(
            self._right_frame, text="Retract", command=self._retract_actuator
        ).grid(row=4, column=1)

        ttk.Button(self._right_frame, text="Apply", command=self._apply_material).grid(row=6, column=1)

  #left and right arrows 
        
        self.right_arrow = tk.Button(
            self._right_frame, text="<", command=self._extend_actuator, bg="#eb6b34"
        )
        self.right_arrow.grid(row=10, column=0, padx=5, pady=5, sticky="ew")

        self.left_arrow = tk.Button(
            self._right_frame, text=">", command=self._retract_actuator, bg="#eb6b34"
        )
        self.left_arrow.grid(row=10, column=1, padx=5, pady=5, sticky="ew")

        #Add new materials
        
        # Add new material section
        tk.Label(self._right_frame, text="Material Name:").grid(
            row=7, column=0, padx=5, pady=5, sticky="w"
        )
        self._new_material_name = tk.Entry(self._right_frame)
        self._new_material_name.grid(row=7, column=1, padx=5, pady=5, sticky="ew")

        tk.Label(self._right_frame, text="Young's Modulus (GPa):").grid(
            row=8, column=0, padx=5, pady=5, sticky="w"
        )
        self._new_material_youngs = tk.Entry(self._right_frame)
        self._new_material_youngs.grid(row=8, column=1, padx=5, pady=5, sticky="ew")

        self._add_material_button = tk.Button(
            self._right_frame, text="Add Material", command=self._add_new_material, bg="#eb6b34"
        )
        self._add_material_button.grid(row=9, column=0, columnspan=2, padx=5, pady=5, sticky="ew")

        # notes section at bottom
        tk.Label(self._right_frame, text="Notes:").grid(
            row=11, column=0, columnspan=2, sticky="w", padx=5, pady=(10, 0)
        )
        self._notes_text = tk.Text(self._right_frame, height=5, width=30)
        self._notes_text.grid(row=12, column=0, columnspan=2, padx=5, pady=5, sticky="ew")

        self._configure_tk()
        
    def _add_new_material(self):
            mat_name = self._new_material_name.get().strip()
            youngs_str = self._new_material_youngs.get().strip()
            
            if not mat_name or not youngs_str:
                messagebox.showerror("Error", "Please enter both material name and Young's modulus")
                return
            
            try:
                youngs = float(youngs_str)
            except ValueError:
                messagebox.showerror("Error", "Young's modulus must be a number")
                return
            
            # Add to dictionary (convert from GPa to Pa)
            YOUNGS_MODULUS_MAP[mat_name] = youngs
            
            # Add to listbox
            self._material_listbox.insert(tk.END, mat_name)
            
            # Clear input fields
            self._new_material_name.delete(0, tk.END)
            self._new_material_youngs.delete(0, tk.END)
            
            messagebox.showinfo("Success", f"Material '{mat_name}' added successfully")


    def _configure_tk(self):
        self._tk.title("Data Visualizer")
        self._tk.resizable(width=True, height=True)
        self._tk.grid_rowconfigure(1, weight=1)
        self._tk.grid_columnconfigure(1, weight=1)
        self._tk.protocol("WM_DELETE_WINDOW", self._app.close)
        self._configure_tk_geom()

    def _configure_tk_geom(self):
        screen_width = self._tk.winfo_screenwidth()
        screen_height = self._tk.winfo_screenheight()
        align = "%dx%d+%d+%d" % (
            DEFAULT_WIDTH,
            DEFAULT_HEIGHT,
            (screen_width - DEFAULT_WIDTH) / 2,
            (screen_height - DEFAULT_HEIGHT) / 2,
        )
        self._tk.geometry(align)

    def close(self):
        self._tk.quit()

    def run(self):
        self._tk.mainloop()

    def show_export_success_msg(self, prefix):
        messagebox.showinfo(
            "Export",
            f"Exported successfully to {prefix}",
        )

    def _browse_directory(self):
        self._dir_entry.set(filedialog.askdirectory())

    def _extend_actuator(self):
        self._app.extend_actuator(self._duration_ms)

    def _retract_actuator(self):
        self._app.retract_actuator(self._duration_ms)

    def _apply_material(self):
        (mat,) = self._mat_listbox.get()
        youngs = 1e9 * YOUNGS_MODULUS_MAP[mat]
        self._youngs_spinbox.set(youngs)

    def get_notes(self) -> str:
        """Return the text currently entered in the notes field."""
        return self._notes_text.get("1.0", tk.END).rstrip("\n")

    def set_notes(self, text: str):
        """Replace the contents of the notes field."""
        self._notes_text.delete("1.0", tk.END)
        self._notes_text.insert(tk.END, text)

    @property
    def _duration_ms(self) -> int:
        return self._duration_scale.get()

    @property
    def _youngs_modulus(self) -> float:
        return self._youngs_spinbox.get()
