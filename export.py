from data import DataPoint
from session import Session

from abc import ABC, abstractmethod
import csv


class Exporter(ABC):
    @abstractmethod
    def export(self, session: Session, data: list[DataPoint]):
        pass


class CSVExporter(Exporter):
    def export(self, session: Session, data: list[DataPoint]):
        path = session.get_export_path(".csv")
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


class PDFExporter(Exporter):
    def export(self, session: Session, data: list[DataPoint]):
        path = session.get_export_path(".pdf")
        # TODO
        pass


class NotesExporter:
    def export(self, session: Session, notes: str):
        path = session.get_export_path("_notes.txt")
        with open(path, "w", newline="") as file:
            file.write(notes)


class ExportManager:
    def __init__(self):
        self._csv_exporter = CSVExporter()
        self._pdf_exporter = PDFExporter()
        self._notes_exporter = NotesExporter()

    def export_csv(self, session: Session, data: list[DataPoint]):
        self._csv_exporter.export(session, data)

    def export_pdf(self, session: Session, data: list[DataPoint]):
        self._pdf_exporter.export(session, data)

    def export_notes(self, session: Session, notes: str):
        self._notes_exporter.export(session, notes)

    def export_all(self, session: Session, data: list[DataPoint], notes: str):
        # TODO: This could use multithreading
        self.export_csv(session, data)
        self.export_pdf(session, data)
        self.export_notes(session, notes)
