import multiprocessing
import os
import runpy
import sys
from pathlib import Path


def main():
    multiprocessing.freeze_support()
    if sys.stdout is None:
        sys.stdout = open(os.devnull, "w")
    if sys.stderr is None:
        sys.stderr = open(os.devnull, "w")

    script = Path(sys.argv[1]).name if len(sys.argv) > 1 else ""
    if script == "tasktray_ui.py":
        from PySide6.QtCore import QSettings

        central_repo_dir = QSettings("App", "oxoria").value("central_repo_dir", "")
        if central_repo_dir:
            os.environ["OXORIA_CENTRAL_REPO_DIR"] = central_repo_dir
        del sys.argv[1]
        runpy.run_module("oxoria.ui.tasktray.tasktray_ui", run_name="__main__")
        return
    if script == "__main__.py":
        del sys.argv[1]

    from oxoria.__main__ import main as oxoria_main

    oxoria_main()


if __name__ == "__main__":
    main()
