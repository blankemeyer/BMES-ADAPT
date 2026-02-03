import tkinter as tk
import tkinter.font as tkFont
from tkinter import *
from tkinter import ttk
from tkinter import messagebox
from tkinter import filedialog
from tkinter import filedialog, messagebox, simpledialog
import csv
from tkinter.ttk import *
import datetime
import os
import matplotlib.pyplot as plt
from matplotlib.figure import Figure
from matplotlib.animation import FuncAnimation
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.backends.backend_pdf import PdfPages

# from arduino_read import *
import numpy as np
import sys
import time
import threading
from serial import SerialException
from arduino_main import Arduino, CalibrationException

ANGLE_LABEL = "Angle (deg)"
MOMENT_LABEL = "Moment (Nm)"

STRAIN_LABEL = "Strain"
STRESS_LABEL = "Stress (Pa)"

YOUNGS_MODULUS_MAP = {
  "Carbon fiber reinforced plastic": 150, # TODO  
}

LOAD_CELL_AREA = .001225 # meters


class MomentAnglePlot:
    def __init__(self, root, middle_frame, width, height):
        self._root = root
        self._fig, self._ax = plt.subplots(figsize=(width, height))
        self._ax.set_xlabel(ANGLE_LABEL)
        self._ax.set_ylabel(MOMENT_LABEL)
        self._canvas = FigureCanvasTkAgg(self._fig, master=middle_frame)
        self._canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

    def update(self, angle_data, moment_data):
        self._ax.clear()
        self._ax.scatter(angle_data, moment_data)
        self._ax.set_xlabel(ANGLE_LABEL)
        self._ax.set_ylabel(MOMENT_LABEL)
        self._ax.set_xlim(min(angle_data) - 2, max(angle_data) + 2)
        self._ax.set_ylim(min(moment_data) - 0.2, max(moment_data) + 0.2)
        self._canvas.draw()


class StressStrainPlot:
    def __init__(self, root, middle_frame, width, height):
        self._root = root
        self._fig, self._ax = plt.subplots(figsize=(width, height))
        self._ax.set_xlabel(STRAIN_LABEL)
        self._ax.set_ylabel(STRESS_LABEL)
        self._canvas = FigureCanvasTkAgg(self._fig, master=middle_frame)
        self._canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

    def update(self, strain_data, stress_data):
        self._ax.clear()
        self._ax.scatter(strain_data, stress_data)
        self._ax.set_xlabel(STRAIN_LABEL)
        self._ax.set_ylabel(STRESS_LABEL)
        self._ax.set_xlim(min(strain_data) - 2, max(strain_data) + 2)
        self._ax.set_ylim(min(stress_data) - 0.2, max(stress_data) + 0.2)
        self._canvas.draw()
        

class App:
    def __init__(self, root, arduino: Arduino):
        # setting title
        self.arduino = arduino
        self.time_list = []
        self.timestamp_label = "Timestamp"
        self.angle_data = []
        self.force_data = []
        self.stiffness_data = []
        self.moment_data = []
        self._stress_data = []
        self.root = root
        self.root.title("Data Visualizer")
        mainWinBgColor = "#eb6b34"
        self.root.configure(bg=mainWinBgColor)

        self.is_reading = False
        self.lock = threading.Lock()

        # setting window size
        # width=956
        # height=644
        width = 1350
        height = 800
        screenwidth = self.root.winfo_screenwidth()
        screenheight = self.root.winfo_screenheight()
        alignstr = "%dx%d+%d+%d" % (
            width,
            height,
            (screenwidth - width) / 2,
            (screenheight - height) / 2,
        )
        self.root.geometry(alignstr)
        self.root.resizable(width=True, height=True)

        # Set the font size to 12
        style = Style()
        style.configure("TButton", font=("calibri", 20, "bold"), borderwidth="4")
        style.map(
            "TButton",
            foreground=[("active", "!disabled", "green")],
            background=[("active", "black")],
        )

        # --- Top Section ---
        self.top_frame = tk.Frame(self.root)
        self.top_frame.grid(row=0, column=0, sticky="ew")

        top_frame = self.top_frame

        # Directory path entry
        placeholder_text = "Enter directory path"
        self.directory_path_var = tk.StringVar()
        self.directory_path_var.set(placeholder_text)

        self.directory_path_entry = tk.Entry(
            top_frame, textvariable=self.directory_path_var
        )
        self.directory_path_entry.config(fg="grey")
        self.directory_path_entry.grid(row=0, column=0, padx=5, pady=5)

        self.browse_button = tk.Button(
            top_frame, text="Browse", command=self.browse_directory, bg="#eb6b34"
        )
        self.browse_button.grid(row=0, column=1, padx=5, pady=5)

        # --- Middle Section ---
        self.middle_frame = ttk.Frame(self.root)
        self.middle_frame.grid(row=1, column=0, sticky="nsew")

        # Plotting format

        self.force_label = "Force (lbs)"
        self.stiffness_label = "Stiffness (Nm/deg)"
        self.y_scale = 10
        self.fig_width = 5
        self.fig_height = 4
        self._ma_plot = MomentAnglePlot(self, self.middle_frame, self.fig_width, self.fig_height)
        self._ss_plot = StressStrainPlot(self, self.middle_frame, self.fig_width, self.fig_height)

        # self.ax.set_title(self.session_folder_path) # TODO: set title to data file name

        # self.fig, self.ax = plt.subplots(figsize=(5, 4))  # Adjust figsize as needed
        # self.canvas = FigureCanvasTkAgg(self.fig, master=self.middle_frame)
        # self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)


        # --- Right Section ---
        self.right_frame = tk.Frame(self.root)
        self.right_frame.grid(row=0, column=1, rowspan=2, sticky="ns")

        self.export_button = tk.Button(
            self.right_frame, text="Export", command=self.export_data, bg="#eb6b34"
        )
        self.export_button.grid(
            row=0, column=0, columnspan=2, padx=5, pady=5, sticky="ew"
        )

        self.start_button = tk.Button(
            self.right_frame, text="Start", command=self.start_process, bg="#eb6b34"
        )
        self.start_button.grid(
            row=1, column=0, padx=5, pady=5, sticky="ew"
        )

        self.stop_button = tk.Button(
            self.right_frame, text="Stop", command=self.stop_process, bg="#eb6b34"
        )
        self.stop_button.grid(
            row=1, column=1, padx=5, pady=5, sticky="ew"
        )

        self._youngs_spinbox = tk.Spinbox(
            self.right_frame, from_=.1, to=1000, increment=.1
        )
        self._youngs_spinbox.grid(
            row=5, column=0, padx=5, pady=5, sticky="ew"
        )

        self._material_listbox = tk.Listbox(
            self.right_frame, selectmode=tk.SINGLE
        )
        self._material_listbox.grid(
            row=5, column=1, padx=5, pady=5, sticky="ew"
        )
        self._material_listbox.insert(tk.END, *list(YOUNGS_MODULUS_MAP.keys()))

        self._material_button = tk.Button(
            self.right_frame, text="Apply", command=self._apply_selected_material, 
        )
        self._material_button.grid(
            row=6, column=1, padx=5, pady=5, sticky="ew"
        )

        self._displacement_mm_var = tk.IntVar(value=150)
        self._displacement_scale = tk.Scale(
            self.right_frame,
            variable=self._displacement_mm_var,
            label="Displacement (mm)",
            from_=1,
            to=150,
            orient=HORIZONTAL,
        )
        self._displacement_scale.grid(row=3, column=0, columnspan=2, padx=5, pady=5, sticky="ew")

        self._extend_button = tk.Button(
            self.right_frame,
            text="Extend",
            command=self._extend_linear_actuator,
            bg="#eb6b34",
        )
        self._extend_button.grid(row=4, column=0, padx=5, pady=5, sticky="ew")

        self._retract_button = tk.Button(
            self.right_frame,
            text="Retract",
            command=self._retract_linear_actuator,
            bg="#eb6b34",
        )
        self._retract_button.grid(row=4, column=1, padx=5, pady=5, sticky="ew")

        # self.next_button = tk.Button(self.right_frame, text="Next", command=self.next_step, bg="#eb6b34")
        # self.next_button.grid(row=3, column=0, padx=5, pady=5, sticky="ew")

        # Configure Grid Weight to Allow Resizing
        self.root.grid_rowconfigure(1, weight=1)
        self.root.grid_columnconfigure(0, weight=1)

        # Clean up when the window is closed.
        self.root.protocol("WM_DELETE_WINDOW", self.close)

    def close(self):
        # TODO: join serial thread if it's running
        self.root.quit()

    def read_serial(self):
        while self.is_reading:
            try:
                self.arduino.send_measure_command()
                angle, force = self.arduino.recv_measurement()

                print("Received angle:", angle)  # Add this line for debugging
                print("Received force:", force)  # Add this line for debugging

                with self.lock:
                    self.time_list.append(time.time())

                    # add adjusted angle

                    # calculate moment
                    X_m = 0.3683  # meters (from knee)
                    force_newtons = force * 4.448222  # convert to knewtons
                    moment = X_m * force_newtons
                    stress = force_newtons / LOAD_CELL_AREA

                    self.angle_data.append(angle)
                    self.moment_data.append(moment)
                    self.force_data.append(force)
                    self._stress_data.append(stress)
                    self.stiffness_data.append(np.abs(moment / (angle + 0.0001)))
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

    # def update_plot(self):
    #     with self.lock:
    #         if self.angle_data and self.force_data:
    #             self.scatter.set_offsets(np.c_[self.angle_data[-100:], self.force_data[-100:]])  # Update the last 100 points
    #             self.ax.set_xlim(min(self.angle_data[-100:]), max(self.angle_data[-100:]))
    #             self.ax.set_ylim(min(self.force_data[-100:]), max(self.force_data[-100:]))
    #             self.canvas.draw()
    #     if self.is_reading:
    #         self.root.after(100, self.update_plot)

    # -- Plotting Logic --

    def browse_directory(self):
        directory_path = filedialog.askdirectory()
        self.directory_path_var.set(directory_path)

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

    def export_data(self):
        x = datetime.datetime.now()
        filename = x.strftime("%Y-%m-%d_%H-%M-%S")
        self.csv_filename = filename + ".csv"
        self.pdf_filename = filename + ".pdf"
        # if not filename.endswith('.csv'):
        #     filename += '.csv'
        # self.data_file_name = filename
        self.is_reading = False
        # self.serial_thread.join()

        # Export data to CSV & PDF
        self.export_csv()
        self.export_pdf()

        messagebox.showinfo(
            "Export",
            f"CSV & PDF files exported successfully in {self.session_folder_path}",
        )

    def stop_process(self):
        # Stop recording
        self.is_reading = False
        self.serial_thread.join()

    def _selected_duration_ms(self) -> int:
        return min(10700, max(50, int(self._displacement_mm_var.get() / .014)))

    def _extend_linear_actuator(self):
        self.arduino.send_extend_command(self._selected_duration_ms())

    def _retract_linear_actuator(self):
        self.arduino.send_retract_command(self._selected_duration_ms())

    def _selected_youngs_modulus(self) -> float:
        return float(self._youngs_spinbox.get())

    def _strain_data(self):
        youngs = self._selected_youngs_modulus()
        # TODO: don't recalculate this every update
        return list(map(lambda stress: stress/youngs, self._stress_data))

    def _apply_selected_material(self):
        mat_name, = self._material_listbox.get(0, 0)
        youngs = 1e9 * YOUNGS_MODULUS_MAP[mat_name]
        self._youngs_spinbox.delete(0, tk.END)
        self._youngs_spinbox.insert(0, str(youngs))

    def next_step(self):
        # Implement next step functionality here

        # TODO: save time and force columns to same CSV for "n" sessions
        # for this, we should append all the data to a dataframe and then
        pass

    def export_csv(self):
        file_path = os.path.join(self.session_folder_path, self.csv_filename)
        with open(file_path, "w", newline="") as data_file:
            csv_writer = csv.writer(data_file)
            csv_writer.writerow(
                [
                    self.timestamp_label,
                    self.x_axis_label,
                    self.y_axis_label,
                    self.force_label,
                    self.stiffness_label,
                ]
            )

            for t, x, y, force, stiffness in zip(
                self.time_list,
                self.angle_data,
                self.moment_data,
                self.force_data,
                self.stiffness_data,
            ):
                csv_writer.writerow([t, x, y, force, stiffness])
                # for i in range(len(self.time_list)):

    def export_pdf(self):

        # Plot figure

        self.fig, self.ax = plt.subplots(figsize=(self.fig_width, self.fig_height))
        # self.line, = self.ax.scatter(self.angle_data, self.force_data, lw=2)
        self.ax.scatter(self.angle_data, self.moment_data)
        self.ax.set_xlim(min(self.angle_data) - 3, max(self.angle_data) + 3)
        self.ax.set_ylim(min(self.moment_data) - 0.2, max(self.moment_data) + 0.2)
        self.ax.set_xlabel(self.x_axis_label)
        self.ax.set_ylabel(self.y_axis_label)

        plt.tight_layout()
        file_path = os.path.join(self.session_folder_path, self.pdf_filename)
        with PdfPages(file_path) as pdf:
            pdf.savefig()


def main():
    root = tk.Tk()
    port = "/dev/ttyACM0"  # "/dev/tty.usbmodem2101"  # Update with your port
    try:
        arduino = Arduino(port)
    except SerialException as e:
        print("Cannot connect to Arduino:", e)
        sys.exit(1)
    except CalibrationException:
        print("a not recieved")
        sys.exit(1)

    with arduino:
        App(root, arduino)
        root.mainloop()
        root.destroy()


if __name__ == "__main__":
    main()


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
