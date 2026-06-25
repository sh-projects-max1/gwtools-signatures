"""Portable entry point.

Validates config, signs in (keyless), picks a free loopback port, opens the
browser, and serves the Flask app on 127.0.0.1 only.

Works both as a Windows console .exe (prints + waits on errors) and as a macOS
.app bundle (no console: errors go to a log file and a native dialog instead of
a blocking prompt).
"""
import json
import os
import socket
import sys
import threading
import webbrowser

from config import Config


def _has_console() -> bool:
    return bool(sys.stdin) and sys.stdin.isatty()


def _fatal(title: str, msg: str):
    """Report a startup failure on whatever UI is available, then exit."""
    print(f"\n[{title}] {msg}\n")
    try:
        from appdir import data_dir
        with open(os.path.join(data_dir(), "error.log"), "a", encoding="utf-8") as f:
            f.write(f"{title}: {msg}\n")
    except Exception:
        pass
    # macOS .app has no console — show a dialog so the user sees what's wrong.
    if sys.platform == "darwin" and not _has_console():
        try:
            import subprocess
            text = json.dumps(f"{title}\n\n{msg}")
            subprocess.run(
                ["osascript", "-e",
                 f'display dialog {text} with title "Signature Manager" buttons {{"OK"}} default button 1'],
                check=False,
            )
        except Exception:
            pass
    if _has_console():
        input("Press Enter to exit...")


def _free_port(preferred: int = 5000) -> int:
    for p in (preferred, 5001, 5002, 5050, 8765, 0):
        try:
            s = socket.socket()
            s.bind(("127.0.0.1", p))
            port = s.getsockname()[1]
            s.close()
            return port
        except OSError:
            continue
    return preferred


def main():
    try:
        Config.validate()
    except SystemExit as e:
        _fatal("Configuration error", str(e))
        return

    # Sign in (keyless). First run opens a browser for Google consent; later runs
    # reuse the cached token silently.
    import auth
    try:
        print("Signing in to Google… (a browser window may open the first time)")
        auth.ensure_login()
        print("Signed in.")
    except Exception as e:
        _fatal("Sign-in error", str(e))
        return

    from app import app

    port = _free_port()
    url = f"http://127.0.0.1:{port}"
    print(f"\nGW Tools — Signatures is running at {url}")
    print(f"Tenant: {Config.GOOGLE_DOMAIN}  (admin: {Config.GOOGLE_ADMIN_EMAIL})")
    print("Leave this running while you work.\n")

    threading.Timer(1.0, lambda: webbrowser.open(url)).start()
    app.run(host="127.0.0.1", port=port, debug=False, use_reloader=False)


if __name__ == "__main__":
    main()
