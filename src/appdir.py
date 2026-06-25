"""Path helpers for the portable build.

Two distinct locations matter:

* **app_dir()** — the folder that holds *user* files the operator edits or that
  must travel with the tool: ``config.json``, ``service-account.json`` and the
  ``gwtools.db`` SQLite file. When PyInstaller has frozen us into a single .exe,
  this is the directory the .exe lives in (NOT the temp extraction dir), so the
  "one portable folder" model works. Running from source, it's the ``src`` dir.

* **resource_path()** — bundled, read-only resources (the Jinja ``templates``
  folder). PyInstaller extracts these to ``sys._MEIPASS`` at runtime.
"""
import os
import sys


def app_dir() -> str:
    """Folder holding config.json, service-account.json and gwtools.db."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


def resource_path(rel: str) -> str:
    """Absolute path to a bundled resource (e.g. the templates folder)."""
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, rel)
