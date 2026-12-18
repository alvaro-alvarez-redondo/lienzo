"""The core's tests run in a workspace of their own, made before lienzo is imported here (lienzo reads the workspace
when it is first imported): a blank pack and the demo project, written by lienzo's own commands (T228). Nothing of any
user's workspace is read."""

import os

os.environ.setdefault("MPLBACKEND", "Agg")
import subprocess
import sys
import tempfile
from pathlib import Path

WORKSPACE = Path(tempfile.mkdtemp(prefix="lienzo-tests-"))
os.environ["LIENZO_WORKSPACE"] = str(WORKSPACE)
for args in (["pack", "new", "blank", "--use"], ["demo"]):
    subprocess.run([sys.executable, "-B", "-m", "lienzo", *args], check=True, capture_output=True, cwd=WORKSPACE)
