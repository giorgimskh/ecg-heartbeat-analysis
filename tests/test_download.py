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

    def test_readme_opens_live_demo_from_link_and_preview(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        live = "https://giorgimskh.github.io/ecg-heartbeat-analysis/"
        self.assertIn(f"[Launch live demo]({live})", readme)
        self.assertIn(f"](docs/explorer.svg)]({live})", readme)

    def test_readme_links_to_archive(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("https://raw.githubusercontent.com/giorgimskh/"
                      "ecg-heartbeat-analysis/main/ECGbeats.zip", readme)
        self.assertNotIn("/raw/refs/heads/main/dashboard.html", readme)

    def test_pages_and_offline_build_are_in_sync(self):
        from tools.package_explorer import standalone

        html = standalone()
        self.assertEqual(html, (ROOT / "dashboard.html").read_bytes())
        self.assertNotIn(b'<script src=', html)
        self.assertNotIn(b' rel="stylesheet"', html)
