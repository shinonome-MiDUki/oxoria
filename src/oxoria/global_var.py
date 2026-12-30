# Modified for OXORIA-NUBIUM, 2026. See CHANGES.md.
class GBVar:
    DATA_DIR = None
    OPENED_FILE = None
    LOADED_FILE = None  # the file the canvas was opened from, until it is saved elsewhere
    MAIN_APP = None
    COMMAND_STACK = []