"""Cache the 44 non-paced records, ordered for an alternating split."""
import sys
from pathlib import Path
from urllib.request import urlretrieve
root = Path(__file__).resolve().parents[1]
records = "100 101 103 105 106 108 109 111 112 113 114 115 116 117 118 119 121 122 123 124".split()
records += "200 201 202 203 205 207 208 209 210 212 213 214 215 219 220 221 222 223 228 230 231 232 233 234".split()
if __name__ == "__main__":
    (root / "data").mkdir(exist_ok=True)
    for name in sys.argv[1:] or records:
        for ext in ("hea", "dat", "atr"):
            path = root / "data" / f"{name}.{ext}"
            if not path.exists():
                part = path.with_suffix(path.suffix + ".part")
                urlretrieve("https://physionet.org/files/mitdb/1.0.0/" + path.name, part)
                part.replace(path)
