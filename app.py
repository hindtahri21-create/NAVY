"""NAVY as an app on this computer. In VS Code: open this file and press Run (or F5).

It needs only Python: nothing to install. The office opens in its own window, without tabs or an address bar.
Everything you do is kept in the NAVY folder of your Windows account (see HOME below), outside this folder,
so you can replace this folder with a newer one and lose nothing.
"""
import http.server
import os
import shutil
import subprocess
import sys
import threading
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PAGES = ROOT / "docs"
PORT = 47815  # never change it: the browser ties the saved office to this number
URL = f"http://127.0.0.1:{PORT}/index.html"
HOME = Path(os.environ.get("LOCALAPPDATA") or Path.home() / ".local" / "share") / "NAVY"
WINDOWS = os.name == "nt"


class Pages(http.server.SimpleHTTPRequestHandler):
    # Windows sometimes calls .js files plain text, and then the office stays empty
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, "": "application/octet-stream",
                      ".js": "text/javascript", ".mjs": "text/javascript", ".json": "application/json", ".css": "text/css", ".html": "text/html",
                      ".svg": "image/svg+xml", ".png": "image/png", ".jpg": "image/jpeg", ".webp": "image/webp", ".mp3": "audio/mpeg",
                      ".webmanifest": "application/manifest+json", ".bin": "application/octet-stream"}

    def __init__(self, *a, **k):
        super().__init__(*a, directory=str(PAGES), **k)

    def do_GET(self):
        if self.headers.get("Host") != f"127.0.0.1:{PORT}":
            return self.send_error(403)
        if self.path == "/navy-is-open":
            self.send_response(200)
            self.end_headers()
            return self.wfile.write(b"NAVY")
        super().do_GET()

    def end_headers(self):
        self.send_header("Cache-Control", "no-cache")
        super().end_headers()

    def log_message(self, *a):
        pass


class Server(http.server.ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = not WINDOWS  # on Windows this would let two programs share one port

    def handle_error(self, request, client_address):
        pass  # a closed window is not a problem


def tell(text):
    print("\n" + text + "\n", flush=True)
    if WINDOWS:
        import ctypes
        ctypes.windll.user32.MessageBoxW(0, text, "NAVY", 0x40)


def browser():
    """Edge is part of Windows; Chrome works the same way."""
    if WINDOWS:
        for base in ("PROGRAMFILES(X86)", "PROGRAMFILES", "LOCALAPPDATA"):
            for exe in (r"Microsoft\Edge\Application\msedge.exe", r"Google\Chrome\Application\chrome.exe"):
                p = Path(os.environ.get(base, "C:\\")) / exe
                if p.exists():
                    return str(p)
    names = ("msedge", "chrome", "google-chrome", "microsoft-edge", "chromium")
    return next((p for p in map(shutil.which, names) if p), None)


def window(exe):
    return subprocess.Popen([exe, f"--app={URL}", f"--user-data-dir={HOME / 'window'}", "--window-size=1440,900", "--start-maximized",
                             "--no-first-run", "--no-default-browser-check", "--disable-background-mode", "--disable-background-timer-throttling",
                             "--disable-renderer-backgrounding", "--disable-backgrounding-occluded-windows", *sys.argv[1:]],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def already_open():
    try:
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(f"http://127.0.0.1:{PORT}/navy-is-open", timeout=2) as r:
            return r.read() == b"NAVY"
    except OSError:
        return False


def main():
    if not (PAGES / "index.html").exists():
        return tell("The docs folder is missing. Extract the whole ZIP file first, then open the NAVY folder.")
    exe = browser()
    if not exe:
        return tell("NAVY needs Microsoft Edge or Google Chrome to draw its window. Install one of them and try again.")
    HOME.mkdir(parents=True, exist_ok=True)
    if already_open():
        window(exe)
        return print("NAVY is already open.")
    try:
        server = Server(("127.0.0.1", PORT), Pages)
    except OSError:
        return tell("Another program is using the place NAVY needs. Restart the computer and try again.")
    threading.Thread(target=server.serve_forever, daemon=True).start()
    print("NAVY is open in its own window. Close that window to stop it.", flush=True)
    t = time.time()
    try:
        window(exe).wait()
        if time.time() - t < 5:  # the window was handed to a copy that was still running
            print("Press Ctrl+C here when you have finished.", flush=True)
            while True:
                time.sleep(1)
    except KeyboardInterrupt:
        pass
    server.shutdown()
    print("NAVY is closed.")


if __name__ == "__main__":
    main()
