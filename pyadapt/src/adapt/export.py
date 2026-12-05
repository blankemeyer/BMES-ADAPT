from .data import DEGS_PER_RAD, LBS_PER_NEWTON, Data
from .session import Session

from abc import ABC, abstractmethod
import csv
from typing import override


class Exporter(ABC):
    """
    Handles exporting of data as a given file type.
    """

    @abstractmethod
    def export(self, session: Session, data: Data):
        """
        Exports data to a file.

        The exported file location is provided by the session.
        """
        pass


class CSVExporter(Exporter):
    """
    Exports data as comma-separated values (CSV), i.e., a spreadsheet.
    """

    @override
    def export(self, session: Session, data: Data):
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
            for p in data:
                data_row = [
                    p.timestamp_us,
                    p.angle_deg / DEGS_PER_RAD,
                    p.moment_nm,
                    p.force_lb / LBS_PER_NEWTON,
                    p.rot_stiffness_nmpr,
                ]
                writer.writerow(data_row)


class PDFExporter(Exporter):
    """
    Exports data as an Adobe PDF. (TODO)
    """
    @override
    def export(self, session: Session, data: Data):
        path = session.get_export_path(".pdf")
        # TODO
        pass


class NotesExporter:
    def export(self, session: Session, notes: str):
        path = session.get_export_path("_notes.txt")
        with open(path, "w", newline="") as file:
            file.write(notes)


class ExportManager:
    """
    Owns all data exporters.
    """

    def __init__(self):
        # TODO: Should use lookup table
        self._csv_exporter = CSVExporter()
        self._pdf_exporter = PDFExporter()
        self._notes_exporter = NotesExporter()

    def export_csv(self, session: Session, data: Data):
        self._csv_exporter.export(session, data)

    def export_pdf(self, session: Session, data: Data):
        self._pdf_exporter.export(session, data)

    def export_notes(self, session: Session, notes: str):
        self._notes_exporter.export(session, notes)

    def export_all(self, session: Session, data: Data, notes: str):
        # TODO: This could use multithreading
        # TODO: Exporters should be in lookup table (list) so we can iterate
        #       over them
        self.export_csv(session, data)
        self.export_pdf(session, data)
        self.export_notes(session, notes)
