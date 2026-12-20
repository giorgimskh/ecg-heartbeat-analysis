"""Build the single-file explorer and offline ZIP from the Pages source."""
import io
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "docs"


def standalone():
    html = (WEB / "index.html").read_text(encoding="utf-8")
    assets = [
        ('<link rel="stylesheet" href="explorer.css">', "explorer.css", "style", ""),
        ('<script id="engine" src="engine.js"></script>', "engine.js", "script", ' id="engine"'),
        ('<script src="explorer.js"></script>', "explorer.js", "script", ""),
    ]
    for marker, name, tag, attrs in assets:
        if html.count(marker) != 1:
            raise ValueError(f"Expected one {name} in docs/index.html")
        code = (WEB / name).read_text(encoding="utf-8")
        html = html.replace(marker, f"<{tag}{attrs}>\n{code}</{tag}>")
    return html.replace("'self'", "'unsafe-inline'").encode("utf-8")


def package():
    html = standalone()
    buffer = io.BytesIO()
    with ZipFile(buffer, "w") as archive:
        for name, data in (("dashboard.html", html), ("LICENSE", (ROOT / "LICENSE").read_bytes())):
            entry = ZipInfo(name)
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, data, compress_type=ZIP_DEFLATED)
    (ROOT / "dashboard.html").write_bytes(html)
    (ROOT / "ECGbeats.zip").write_bytes(buffer.getvalue())


if __name__ == "__main__":
    package()
