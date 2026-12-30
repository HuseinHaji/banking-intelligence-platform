"""Community Cloud entry point. Always override any warehouse configuration."""
import os
from pathlib import Path
import sys

root = Path(__file__).resolve().parents[1]
if str(root) not in sys.path:
    sys.path.insert(0, str(root))
os.environ["BANK_DASHBOARD_SNAPSHOT"] = str(root / "hosted" / "fdic.csv.gz")
os.environ["FDIC_PUBLIC_DEMO"] = "1"

import runpy
runpy.run_path(str(root / "dashboard" / "app.py"), run_name="__main__")
