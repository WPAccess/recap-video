"""Puts everything a person needs for one style into downloads/STYLE.zip. Run it after any change: python3 make-zip.py paper-collage"""
import sys, zipfile
from pathlib import Path

root = Path(__file__).resolve().parent
style = sys.argv[1] if len(sys.argv) > 1 else "paper-collage"
folder = root / "styles" / style
files = [p for p in sorted(folder.iterdir()) if p.is_file() and not p.name.startswith(".")]
files += [root / "LICENSE", *sorted((folder / "source").glob("*-LICENSE.txt"))]
out = root / "downloads" / f"{style}.zip"
out.parent.mkdir(exist_ok=True)
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    for p in files:
        z.writestr(zipfile.ZipInfo(f"{style}/{p.name}", (2026, 12, 23, 0, 0, 0)), p.read_bytes(), zipfile.ZIP_DEFLATED)
print(out, out.stat().st_size, [p.name for p in files])
