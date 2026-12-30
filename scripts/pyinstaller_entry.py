# Modified for OXORIA-NUBIUM, 2026. See CHANGES.md.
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
        from oxoria.branding import DATA_DIR_ENV, app_settings

        central_repo_dir = app_settings().value("central_repo_dir", "")
        if central_repo_dir:
            os.environ[DATA_DIR_ENV] = central_repo_dir
        del sys.argv[1]
        runpy.run_module("oxoria.ui.tasktray.tasktray_ui", run_name="__main__")
        return
    if script == "__main__.py":
        del sys.argv[1]

    from oxoria.__main__ import main as oxoria_main

    oxoria_main()


if __name__ == "__main__":
    main()
