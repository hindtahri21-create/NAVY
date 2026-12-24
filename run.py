"""Starts NAVY and opens it in its own window:  python run.py"""
import logging
import os
import shutil
import socket
import subprocess
import sys
import threading
import time
import webbrowser

try:
    from navy import config as C, server
except ModuleNotFoundError as ex:
    sys.exit(f"Missing package: {ex.name}\nRun this first:  python -m pip install -r requirements.txt")

PORT = 8765


def window(url):
    time.sleep(1)
    pf = [os.environ.get(k, "") for k in ("ProgramFiles(x86)", "ProgramFiles", "LocalAppData")]
    paths = [os.path.join(p, x) for x in (r"Microsoft\Edge\Application\msedge.exe", r"Google\Chrome\Application\chrome.exe") for p in pf if p]
    exe = next((p for p in paths if os.path.exists(p)), None) or shutil.which("google-chrome") or shutil.which("chromium")
    if exe:
        subprocess.Popen([exe, f"--app={url}", f"--user-data-dir={C.DATA / 'window'}", "--window-size=1360,900", "--no-first-run"],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    else:
        webbrowser.open(url)


if __name__ == "__main__":
    url = f"http://127.0.0.1:{PORT}"
    with socket.socket() as s:
        if s.connect_ex(("127.0.0.1", PORT)) == 0:
            print("NAVY is already running. Opening the window.")
            window(url)
            sys.exit()
    server.boot()
    logging.getLogger("werkzeug").setLevel(logging.ERROR)
    print(f"\n  NAVY is open: {url}\n  {'DEMO MODE: add GEMINI_API_KEY to the .env file to start the real company.' if server.desk.demo else 'Real mode.'}\n  Keep this terminal open while the team works. Ctrl+C closes NAVY.\n")
    if "--no-window" not in sys.argv:
        threading.Thread(target=window, args=(url,), daemon=True).start()
    server.app.run("127.0.0.1", PORT, threaded=True)
