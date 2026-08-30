import os
import sys
from pathlib import Path


bundle_dir = Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent))
os.environ["TCL_LIBRARY"] = str(bundle_dir / "_tcl_data")
os.environ["TK_LIBRARY"] = str(bundle_dir / "_tk_data")
