"""Check the actual offline archive linked from the README."""
import unittest
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]


class DownloadTests(unittest.TestCase):
    def test_offline_bundle_matches_checkout(self):
        with ZipFile(ROOT / "ECGbeats.zip") as archive:
            self.assertCountEqual(archive.namelist(), ["dashboard.html", "LICENSE"])
            for name in archive.namelist():
                self.assertEqual(archive.read(name), (ROOT / name).read_bytes())

    def test_readme_links_to_archive(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("https://raw.githubusercontent.com/giorgimskh/"
                      "ecg-heartbeat-analysis/main/ECGbeats.zip", readme)
        self.assertNotIn("/raw/refs/heads/main/dashboard.html", readme)
