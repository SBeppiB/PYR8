"""PYR8 windowed launcher (no console window).

Double-click this file, or run it with pythonw:
    pythonw PYR8.pyw
"""

import os
import runpy

if __name__ == "__main__":
    runpy.run_path(
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "PYR8.py"),
        run_name="__main__",
    )
