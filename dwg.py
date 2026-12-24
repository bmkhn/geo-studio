"""Optional sidecar. Only use an existing AutoCAD 2021 installation."""

import shutil
import subprocess
import tempfile
from pathlib import Path

CONSOLE = Path(r"C:\Program Files\Autodesk\AutoCAD 2021\accoreconsole.exe")


def available():
    return CONSOLE.is_file()


def run(src, dest):
    if not available():
        raise ValueError(
            "DWG requires installed AutoCAD 2021 Core Console. Save a DXF copy instead."
        )
    to_dwg = dest.suffix.lower() == ".dwg"
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        folder = Path(tmp)
        source = folder / ("input.dxf" if to_dwg else "input.dwg")
        shutil.copyfile(src, source)
        result = folder / ("result.dwg" if to_dwg else "result.dxf")
        script = folder / "convert.scr"
        cmd = "_.saveas\n2018\nresult.dwg" if to_dwg else "_.dxfout\nresult.dxf\n16"
        script.write_text(cmd + "\n_.quit\n_Yes\n", encoding="ascii")
        try:
            job = subprocess.run(
                [str(CONSOLE), "/i", str(source), "/s", str(script), "/l", "en-US"],
                check=False,
                cwd=folder,
                timeout=90,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                creationflags=subprocess.CREATE_NO_WINDOW,
            )
        except subprocess.TimeoutExpired:
            raise ValueError("AutoCAD timed out. Check activation or try a DXF copy.")
        if job.returncode or not result.exists() or result.stat().st_size < 100:
            raise ValueError(
                "AutoCAD could not convert this drawing. Verify the licence and open a copy in AutoCAD to check for errors."
            )
        if to_dwg:
            with result.open("rb") as f:
                if f.read(6) != b"AC1032":
                    raise ValueError(
                        "AutoCAD did not produce the requested DWG 2018 format."
                    )
        shutil.copyfile(result, dest)
