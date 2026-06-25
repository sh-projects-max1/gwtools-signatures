"""Portable entry point.

Validates the local config, picks a free loopback port, opens the browser, and
serves the Flask app on 127.0.0.1 only. Double-clicking the built .exe runs this.
"""
import socket
import threading
import webbrowser

from config import Config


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
        print(f"\n[config error] {e}\n")
        input("Press Enter to exit...")
        return

    # Sign in (keyless). First run opens a browser for Google consent; later runs
    # reuse the cached token silently.
    import auth
    try:
        print("Signing in to Google… (a browser window may open the first time)")
        auth.ensure_login()
        print("Signed in.")
    except Exception as e:
        print(f"\n[sign-in error] {e}\n")
        input("Press Enter to exit...")
        return

    # Import the app only after config + sign-in are good, so problems produce a
    # friendly message rather than an import-time crash.
    from app import app

    port = _free_port()
    url = f"http://127.0.0.1:{port}"
    print(f"\nGW Tools — Signatures is running at {url}")
    print(f"Tenant: {Config.GOOGLE_DOMAIN}  (admin: {Config.GOOGLE_ADMIN_EMAIL})")
    print("Leave this window open while you work. Close it to stop the tool.\n")

    threading.Timer(1.0, lambda: webbrowser.open(url)).start()
    # use_reloader=False: the reloader spawns a second process, which breaks under
    # a frozen single-file exe.
    app.run(host="127.0.0.1", port=port, debug=False, use_reloader=False)


if __name__ == "__main__":
    main()
