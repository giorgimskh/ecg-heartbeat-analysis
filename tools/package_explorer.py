"""Create the standalone download. Only the HTML and its license belong here."""
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]


def package():
    with ZipFile(ROOT / "ECGbeats.zip", "w") as archive:
        for name in ("dashboard.html", "LICENSE"):
            entry = ZipInfo(name)
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, (ROOT / name).read_bytes(), compress_type=ZIP_DEFLATED)


if __name__ == "__main__":
    package()
