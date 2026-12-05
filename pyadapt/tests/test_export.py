import csv
import tempfile
import unittest
from pathlib import Path

from adapt.data import (
    DEGS_PER_RAD,
    LBS_PER_NEWTON,
    DataBuilder,
    DataProcessor,
    DataPoint,
    Measurement,
)
from adapt.export import CSVExporter
from adapt.session import Session


class CSVExporterTests(unittest.TestCase):
    def test_exports_requested_columns_in_appropriate_units(self):
        builder = DataBuilder()
        builder.append(
            DataPoint(
                timestamp_us=1234,
                angle_deg=DEGS_PER_RAD,
                force_lb=LBS_PER_NEWTON,
                moment_nm=2.5,
                stress_pa=100.0,
                rot_stiffness_nmpr=2.5,
            )
        )

        with tempfile.TemporaryDirectory() as temp_dir:
            session = Session()
            session.directory = Path(temp_dir)

            CSVExporter().export(session, builder.data)
            csv_path = next(Path(temp_dir).glob("*.csv"))
            with csv_path.open(newline="") as csv_file:
                rows = list(csv.reader(csv_file))

        self.assertEqual(
            rows[0],
            [
                "Timestamp (us)",
                "Angle (rad)",
                "Moment (Nm)",
                "Force (N)",
                "Rot. Stiffness (Nm/rad)",
            ],
        )
        self.assertEqual(rows[1][0], "1234")
        self.assertAlmostEqual(float(rows[1][1]), 1.0)
        self.assertEqual(float(rows[1][2]), 2.5)
        self.assertAlmostEqual(float(rows[1][3]), 1.0)
        self.assertEqual(float(rows[1][4]), 2.5)

    def test_processor_calculates_rotational_stiffness_per_radian(self):
        processor = DataProcessor(lever_arm_m=0.5, force_area_m2=1.0)
        processor.feed(Measurement(timestamp_us=1234, angle_rad=0.25, force_n=2.0))

        point = next(iter(processor.data))
        self.assertAlmostEqual(point.rot_stiffness_nmpr, 4.0)


if __name__ == "__main__":
    unittest.main()
