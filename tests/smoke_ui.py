#!/usr/bin/env python3
"""Launch check: is the demo UI up, and is live data reaching the engine?

This checks that the demo STARTS. It does not check that the entropy values
are correct; tests/check_reading.py does that. Standard library only, so any Python 3 can run it.

  python tests/smoke_ui.py --port 8050          # expect a working demo
  python tests/smoke_ui.py --port 8050 --down   # expect the port to be closed
"""
import argparse
import json
import re
import socket
import sys
import time
import urllib.request

OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def get(url, payload=None):
    data = None if payload is None else json.dumps(payload).encode()
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    with OPENER.open(req, timeout=10) as r:
        return r.read().decode("utf-8")


def tick(base, dependency, n):
    """Do what the browser does every tick; return the status line."""
    parts = [o.rsplit(".", 1) for o in dependency["output"].strip(".").split("...")]
    body = get(base + "/_dash-update-component", {
        "output": dependency["output"],
        "outputs": [{"id": i, "property": p} for i, p in parts],
        "inputs": [{"id": "tick", "property": "n_intervals", "value": n}],
        "changedPropIds": ["tick.n_intervals"],
    })
    return json.loads(body)["response"]["status"]["children"]


def port_open(port):
    with socket.socket() as s:
        s.settimeout(1)
        return s.connect_ex(("127.0.0.1", port)) == 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8050)
    ap.add_argument("--timeout", type=float, default=300)
    ap.add_argument("--down", action="store_true")
    a = ap.parse_args()
    deadline = time.time() + a.timeout

    if a.down:
        while time.time() < deadline:
            if not port_open(a.port):
                print(f"OK: port {a.port} is closed")
                return 0
            time.sleep(0.5)
        print(f"FAIL: port {a.port} is still open")
        return 1

    base = f"http://127.0.0.1:{a.port}"
    last, values = "no response", set()
    n = 0
    while time.time() < deadline:
        try:
            dependency = next(d for d in json.loads(get(base + "/_dash-dependencies"))
                              if "status.children" in d["output"])
            n += 1
            last = tick(base, dependency, n)
            m = re.match(r"(\d+) values so far", last)
            if m:
                values.add(m.group(1))
            if len(values) >= 3:
                print("OK: UI is up and live data is arriving:", last)
                return 0
        except (OSError, ValueError, KeyError, StopIteration) as e:
            last = f"{type(e).__name__}: {e}"
        time.sleep(0.5)
    print("FAIL:", last)
    return 1


if __name__ == "__main__":
    sys.exit(main())
