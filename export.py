from abc import ABC, abstractmethod
import csv
from data import DataPoint
import ui


class Exporter(ABC):
    def export(self, prefix, data: list[DataPoint]):
        return self._export(str(prefix), data)

    @abstractmethod
    def _export(self, prefix: str, data: list[DataPoint]):
        pass


class CsvExporter(Exporter):
    def _export(self, prefix: str, data: list[DataPoint]):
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
            for point in data:
                point_row = [
                    point.timestamp_us,
                    point.angle_rad,
                    point.moment_nm,
                    point.force_n,
                    point.rot_stiffness_nmpr,
                ]
                writer.writerow(point_row)


class PdfExporter(Exporter):
    def _export(self, prefix: str, data: list[DataPoint]):
        # TODO
        pass


class NotesExporter:
    def export(self, prefix: str, notes: str):
        path = prefix + "_notes.txt"
        with open(path, "w", newline="") as file:
            file.write(notes)
        


class ExportManager:
    def __init__(self):
        self._csv_exporter = CsvExporter()
        self._pdf_exporter = PdfExporter()
        self._notes_exporter = NotesExporter()

    def export_csv(self, name, data: list[DataPoint]):
        self._csv_exporter.export(name, data)

    def export_pdf(self, name, data: list[DataPoint]):
        self._pdf_exporter.export(name, data)

    def export_notes(self, name, notes: str):
        self._notes_exporter.export(name, notes)

    def export_all(self, name, data: list[DataPoint], notes: str):
        # TODO: This could use multithreading
        self.export_csv(name, data)
        self.export_pdf(name, data)
        self.export_notes(name, notes)