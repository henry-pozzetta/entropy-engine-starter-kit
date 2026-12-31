#!/usr/bin/env python3
import argparse, os, sys, subprocess, time, urllib.request, webbrowser

HERE = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable

def ensure_venv():
    venv = os.path.join(HERE, "venv")
    py = os.path.join(venv, "Scripts" if os.name=="nt" else "bin", "python")
    if not os.path.exists(py):
        print("[demo] creating venv …")
        subprocess.check_call([PY, "-m", "venv", "venv"], cwd=HERE)
    print("[demo] installing requirements (a few minutes the first time) …")
    subprocess.check_call([py, "-m", "pip", "install", "--quiet", "--disable-pip-version-check",
                           "-r", "requirements.txt"], cwd=HERE)
    return py

def pick_port(default=8050):
    import socket
    for p in (default, default+1, default+2):
        with socket.socket() as s:
            if os.name != "nt":  # allow the same port again right after a restart
                s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                s.bind(("127.0.0.1", p))
                return p
            except OSError:
                continue
    return default

def wait_for_ui(url, proc, timeout=60):
    """Return True once the UI answers; False if the MVP exits or time runs out."""
    # Ignore any system proxy: the UI is always on this machine.
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    deadline = time.time() + timeout
    while time.time() < deadline and proc.poll() is None:
        try:
            with opener.open(url, timeout=2):
                return True
        except OSError:
            time.sleep(0.25)
    return False

def main():
    ap = argparse.ArgumentParser(description="Set up what the viewer needs, then start it.")
    ap.add_argument("--no-browser", action="store_true", help="do not open a browser window")
    args = ap.parse_args()

    py = ensure_venv()
    dash_port = pick_port(8050)

    # The demo makes its own data. For a separate generator, see docs/CLI_GUIDE.md.
    url = f"http://127.0.0.1:{dash_port}/"
    print("[demo] starting the viewer …")
    mvp = subprocess.Popen([py, "ee_mvp.py", "--ui_port", str(dash_port)], cwd=HERE)

    try:
        if wait_for_ui(url, mvp):
            print(f"[demo] ready: {url}  (press Ctrl+C here to stop)")
            if not args.no_browser:
                webbrowser.open(url)
        elif mvp.poll() is None:
            print(f"[demo] not reachable yet; try {url} in a moment")
        # Wait for MVP; allow Ctrl+C to end both
        exit_code = 1 if mvp.wait() else 0  # a crash must not look like success
    except KeyboardInterrupt:
        exit_code = 0
    finally:
        print("\n[demo] shutting down …")
        if mvp.poll() is None:
            mvp.terminate()
            try:
                mvp.wait(timeout=5)
            except subprocess.TimeoutExpired:
                mvp.kill()
    return exit_code

if __name__ == "__main__":
    sys.exit(main())
