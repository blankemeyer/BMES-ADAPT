from data import Data

from abc import ABC, abstractmethod
import csv


class Exporter(ABC):
    def export(self, prefix, data: Data):
        return self._export(str(prefix), data)

    @abstractmethod
    def _export(self, prefix: str, data: Data):
        pass


class CSVExporter(Exporter):
    def _export(self, prefix: str, data: Data):
        path = prefix + ".csv"
        with open(path, "w", newline="") as file:
            writer = csv.writer(file)
            title_row = [
                "Timestamp (us)",
                "Angle (rad)",
                "Moment (Nm)",
                "Force (N)",
                "Rot. Stiffness (Nm/rad)",
            ]
            writer.writerow(title_row)
            for row in zip(
                data.timestamps_us,
                data.angles_rad,
                data.moments_nm,
                data.forces_n,
                data.rot_stiffnesses_nmpr,
            ):
                writer.writerow(list(row))


class PDFExporter(Exporter):
    def _export(self, prefix: str, data: Data):
        # TODO
        pass


class NotesExporter:
    def export(self, prefix: str, notes: str):
        path = prefix + "_notes.txt"
        with open(path, "w", newline="") as file:
            file.write(notes)


class ExportManager:
    def __init__(self):
        self._csv_exporter = CSVExporter()
        self._pdf_exporter = PDFExporter()
        self._notes_exporter = NotesExporter()

    def export_csv(self, name, data: Data):
        self._csv_exporter.export(name, data)

    def export_pdf(self, name, data: Data):
        self._pdf_exporter.export(name, data)

    def export_notes(self, name, notes: str):
        self._notes_exporter.export(name, notes)

    def export_all(self, name, data: Data, notes: str):
        # TODO: This could use multithreading
        self.export_csv(name, data)
        self.export_pdf(name, data)
        self.export_notes(name, notes)
