import tkinter as tk
from tkinter import ttk
from tkinter import messagebox
from tkinter import simpledialog
import datetime
import os
import matplotlib.pyplot as plt

# from arduino_read import *
import numpy as np
import sys
import time
import threading
from serial import SerialException
from arduino import Arduino, CalibrationException

YOUNGS_MODULUS_MAP = {
    "Carbon fiber reinforced plastic": 150,  # TODO
}

LOAD_CELL_AREA = 0.001225  # meters


class App:
    def __init__(self, root, arduino: Arduino):
        self.is_reading = False
        self.lock = threading.Lock()

        # Plotting format

        self.stiffness_label = "Stiffness (Nm/deg)"
        self.y_scale = 10

        # self.ax.set_title(self.session_folder_path) # TODO: set title to data file name

        # self.fig, self.ax = plt.subplots(figsize=(5, 4))  # Adjust figsize as needed
        # self.canvas = FigureCanvasTkAgg(self.fig, master=self.middle_frame)
        # self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

        self._youngs_spinbox = ttk.Spinbox(
            self.right_frame, from_=0.1, to=1000, increment=0.1
        )
        self._youngs_spinbox.grid(row=5, column=0, padx=5, pady=5, sticky="ew")

        self._material_listbox = tk.Listbox(self.right_frame, selectmode=tk.SINGLE)
        self._material_listbox.grid(row=5, column=1, padx=5, pady=5, sticky="ew")
        self._material_listbox.insert(tk.END, *list(YOUNGS_MODULUS_MAP.keys()))

        self._material_button = ttk.Button(
            self.right_frame,
            text="Apply",
            command=self._apply_selected_material,
        )
        self._material_button.grid(row=6, column=1, padx=5, pady=5, sticky="ew")


    def read_serial(self):
        while self.is_reading:
            try:
                self.arduino.send_measure_command()
                angle, force = self.arduino.recv_measurement()

                print("Received angle:", angle)  # Add this line for debugging
                print("Received force:", force)  # Add this line for debugging

                with self.lock:
                    self._processor.feed(time_us, angle_rad, force_n)

                time.sleep(0.1)

            except Exception as e:
                print("Error reading data:", e)

    def update_plot(self):
        with self.lock:
            if self.angle_data and self.moment_data:
                self._ma_plot.update(self.angle_data, self.moment_data)

            if self._stress_data:
                self._ss_plot.update(self._strain_data(), self._stress_data)

        if self.is_reading:
            self.root.after(100, self.update_plot)

    def start_process(self):
        if not self.directory_path_var.get():
            messagebox.showerror("Error", "Please enter a directory path.")
            return

        session_name = simpledialog.askstring("Session Name", "Enter session name:")
        if not session_name:
            messagebox.showerror("Error", "Please enter a session name.")
            return

        session_folder_path = os.path.join(self.directory_path_var.get(), session_name)
        os.makedirs(session_folder_path, exist_ok=True)
        self.session_folder_path = session_folder_path

        # Start plotting animation
        self.is_reading = True
        self.serial_thread = threading.Thread(target=self.read_serial)
        self.serial_thread.start()
        self.update_plot()

        # self.export_csv()  # Assuming this method exists

    def _selected_duration_ms(self) -> int:
        return min(10700, max(50, int(self._displacement_mm_var.get() / 0.014)))

    def _selected_youngs_modulus(self) -> float:
        return float(self._youngs_spinbox.get())

    def _strain_data(self):
        youngs = self._selected_youngs_modulus()
        # TODO: don't recalculate this every update
        return list(map(lambda stress: stress / youngs, self._stress_data))

    def _apply_selected_material(self):
        (mat_name,) = self._material_listbox.get(0, 0)
        youngs = 1e9 * YOUNGS_MODULUS_MAP[mat_name]
        self._youngs_spinbox.delete(0, tk.END)
        self._youngs_spinbox.insert(0, str(youngs))


def main():
    # port = "/dev/ttyACM0"  # "/dev/tty.usbmodem2101"  # Update with your port
    # except SerialException as e:
    #     print("Cannot connect to Arduino:", e)
    #     sys.exit(1)
    # except CalibrationException:
    #     print("a not recieved")
    #     sys.exit(1)
    pass


# TODO:

# 1. play/pause
# 2. gray out all buttons at start
# 3. change text field to directory label
# 4. change plot title to session name
# 4a. add session label and trial at the top
# 5. implement next session logic
# 6. format CSV to have session name as header
# 7. Get arduino timestamp
# 8. Arduino in real-time formatted plot & data export
# 9. Update UI layout
# 10. implement PDF
# 11. Format CSV to accomodate multiple sessions
