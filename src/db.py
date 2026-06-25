"""SQLite connection layer — mirrors the GKE app's ``cursor()`` contract.

The database is a single ``gwtools.db`` file in the app folder, so it travels
with the tool when the folder is copied.
"""
import os
import sqlite3
from contextlib import contextmanager

from appdir import data_dir

DB_PATH = os.path.join(data_dir(), "gwtools.db")


@contextmanager
def cursor():
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        yield cur
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
