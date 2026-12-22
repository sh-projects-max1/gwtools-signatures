"""Path helpers.

Two packaging models are supported:

* **Portable folder (Windows .exe):** ``config.json`` / ``oauth_client.json`` sit
  beside the executable, and writable state (``token.json``, ``gwtools.db``) stays
  there too — copy the folder, move the tool.

* **Baked bundle (macOS .app):** ``config.json`` / ``oauth_client.json`` are
  compiled into the read-only bundle (provided at build time), so the user gets a
  single double-clickable file. Writable state then goes to a per-user app-data
  directory because the bundle itself is read-only.
"""
import os
import sys


def app_dir() -> str:
    """Folder containing the executable (or ``src/`` when run from source)."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


def resource_dir() -> str:
    """Read-only bundled resources (templates + baked-in config/oauth).

    ``sys._MEIPASS``: inside the .app bundle (macOS onedir) or PyInstaller's extraction folder (onefile).
    """
    return getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))


def resource_path(rel: str) -> str:
    return os.path.join(resource_dir(), rel)


def _portable_config_present() -> bool:
    """True when config.json sits beside the executable (portable-folder model)."""
    return os.path.exists(os.path.join(app_dir(), "config.json"))


def data_dir() -> str:
    """Writable location for ``token.json`` and ``gwtools.db``.

    Portable-folder model → beside the exe (keeps the folder self-contained).
    Baked-bundle model → a per-user app-data directory (bundle is read-only).
    """
    if _portable_config_present():
        return app_dir()
    if sys.platform == "darwin":
        base = os.path.expanduser("~/Library/Application Support")
    elif sys.platform.startswith("win"):
        base = os.environ.get("LOCALAPPDATA", os.path.expanduser("~"))
    else:
        base = os.path.expanduser("~/.local/share")
    d = os.path.join(base, "gwtools-signatures")
    os.makedirs(d, exist_ok=True)
    return d
