#!/usr/bin/env python3
"""Run the commands shown in the CLI guide and check that each one works.

Needs the packages in requirements.txt. This checks that commands run,
not that the entropy values are correct.
"""
import asyncio
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
ENV = {**os.environ, "PYTHONUTF8": "1", "PYTHONUNBUFFERED": "1"}
ENV.pop("PYTHONPATH", None)  # commands must work without special setup


def run(*args, cwd=ROOT):
    p = subprocess.run([sys.executable, *args], cwd=cwd, env=ENV, capture_output=True,
                       text=True, encoding="utf-8", timeout=120)
    if p.returncode:
        raise RuntimeError(f"exit code {p.returncode}\n{p.stderr[-800:]}")
    return p.stdout


def background(args, check):
    """Start a command that keeps running, check it, then stop it."""
    with tempfile.TemporaryFile() as log:
        p = subprocess.Popen([sys.executable, *args], cwd=ROOT, env=ENV, stdout=log, stderr=log)
        try:
            check()
        except Exception as e:
            log.seek(0)
            raise RuntimeError(f"{e}\n{log.read().decode('utf-8', 'replace')[-800:]}") from e
        finally:
            p.kill()
            p.wait()


def generator():
    lines = run("test_stream_gen.py", "--mode", "stdout", "--datatype", "123",
                "--clock", "0.1", "--runtime", "2").split()
    assert len(lines) > 10, f"only {len(lines)} values"
    [float(x) for x in lines]


def viewer_csv():
    background(["ee_mvp.py", "--source", "csv", "--path", "telemetry.csv", "--ui_port", "8060"],
               lambda: run("tests/smoke_ui.py", "--port", "8060", "--timeout", "60"))


def viewer_tcp():
    g = subprocess.Popen([sys.executable, "test_stream_gen.py", "--mode", "tcp", "--clock", "0.25", "--runtime", "0",
                          "--port", "9010"], cwd=ROOT, env=ENV, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        background(["ee_mvp.py", "--source", "tcp", "--tcp_port", "9010", "--ui_port", "8061"],
                   lambda: run("tests/smoke_ui.py", "--port", "8061", "--timeout", "60"))
    finally:
        g.kill()
        g.wait()


def bench():
    assert "'finite_ok': True" in run("tools/ee_bench.py")


def scenarios():
    with tempfile.TemporaryDirectory() as d:  # do not overwrite the sample data
        shutil.copytree(ROOT / "tools", pathlib.Path(d) / "tools")
        run("tools/make_scenarios.py", cwd=d)
        for f in ["step", "bursts", "drift"]:
            for line in (pathlib.Path(d) / f"web/scenarios/{f}.jsonl").read_text().splitlines():
                json.loads(line)


def stream_server():
    async def read_one():
        from websockets.asyncio.client import connect
        for _ in range(60):
            try:
                async with connect("ws://127.0.0.1:8765", proxy=None) as ws:
                    return json.loads(await asyncio.wait_for(ws.recv(), 10))
            except OSError:
                await asyncio.sleep(0.5)
        raise RuntimeError("the server did not answer")

    def check():
        assert {"H", "Y", "Z"} <= set(asyncio.run(read_one()))
    background(["ws/ee_stream_server.py"], check)


failed = 0
for test in [generator, viewer_csv, viewer_tcp, bench, scenarios, stream_server]:
    try:
        test()
        print("OK:", test.__name__)
    except Exception as e:
        failed += 1
        print(f"FAIL: {test.__name__}: {type(e).__name__}: {e}")
sys.exit(1 if failed else 0)
