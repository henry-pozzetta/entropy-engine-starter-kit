#!/usr/bin/env python3
"""Check that the entropy reading behaves as the kit teaches: more disorder, higher reading."""
import math
import pathlib
import random
import socket
import sys
import tempfile
import threading
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import ee_mvp  # noqa: E402
import test_stream_gen as gen  # noqa: E402
from ee.sources import CSVSource, DemoSource, TCPSource, to_number  # noqa: E402
from ee.stream import EntropyStream  # noqa: E402


def settled(values, low, high, bins=20, window=120):
    """The average reading over the last window."""
    e = EntropyStream(low=low, high=high, bins=bins, window=window, dt=0.1)
    out = [e.update(x)["H"] for x in values]
    return sum(out[-window:]) / window


def calm_busy_wild_always_rises():
    for seed in range(30):
        calm, busy, wild = (settled([s.next() for _ in range(600)], 0, 100)
                            for s in (DemoSource(m, seed) for m in ("calm", "busy", "wild")))
        assert calm + 0.2 < busy and busy + 0.15 < wild, (seed, calm, busy, wild)
        assert [ee_mvp.describe(r)[0] for r in (calm, busy, wild)] == ["Low", "Medium", "High"]


def generator_disorder_rises():
    """The separate generator's own dial, --uf, with the viewer's limits for it."""
    low, high = ee_mvp.DEFAULTS["tcp"]["limits"]
    means = []
    for uf in (0.0, 0.5, 1.0):
        total = 0
        for seed in range(10):
            g = gen.Generator(gen.StreamConfig("123", 0.25, 0, uf, seed=seed, dt_for_module=0.25))
            total += settled([g.next_for_module(i) for i in range(1500)], low, high, 24, 240)
        means.append(total / 10)
    assert means[0] + 0.02 < means[1] and means[1] + 0.02 < means[2], means


def known_answers():
    assert settled([7] * 300, 0, 100) == 0
    assert abs(settled([10, 90] * 200, 0, 100) - math.log(2) / math.log(20)) < 0.01
    assert settled([2.5 + 5 * (i % 20) for i in range(400)], 0, 100) > 0.99


def one_odd_value_changes_little():
    s = DemoSource("calm", 1)
    values = [s.next() for _ in range(600)]
    before = settled(values, 0, 100)
    values[-60] = 99
    assert abs(settled(values, 0, 100) - before) < 0.05


def values_beyond_the_limits_are_noticed():
    e = EntropyStream(low=0, high=1, bins=10, window=50)
    for i in range(50):
        e.update(5.0 if i % 2 else 0.5)
    assert e.outside_share == 0.5
    for _ in range(50):
        e.update(0.5)
    assert e.outside_share == 0


def browser_tabs_do_not_change_the_reading():
    monitor, about = ee_mvp.build_monitor(ee_mvp.build_arg_parser().parse_args([]))
    ui = ee_mvp.ViewerUI(ee_mvp.build_arg_parser().parse_args([]), monitor, about)
    seen, reading = monitor.engine.seen, monitor.engine.H
    for n in range(20):
        ui.refresh(n)
    assert (monitor.engine.seen, monitor.engine.H) == (seen, reading)


def tcp_values_stay_in_order():
    with socket.create_server(("127.0.0.1", 0)) as server:
        def send():
            c, _ = server.accept()
            c.sendall(b'1\n2\nnot a number\n{"value": 3}\n4\n')
            time.sleep(1)
            c.close()
        threading.Thread(target=send, daemon=True).start()
        source = TCPSource(*server.getsockname())
        got = [x for x in (source.next(2) for _ in range(5)) if x is not None]
    assert got == [1, 2, 3, 4] and source.skipped == 1, (got, source.skipped)


def csv_files_are_read():
    cases = {"value\n1\n2\n": [1, 2], "a,value\n9,1\n9,x\n9,3\n": [1, 3], "5\n6\n": [5, 6]}
    with tempfile.TemporaryDirectory() as d:
        f = pathlib.Path(d) / "t.csv"
        for text, want in cases.items():
            f.write_text(text)
            assert CSVSource(str(f)).values == want, text
    assert to_number("nan") is None and to_number("abc") is None and to_number(" 1.5 ") == 1.5


random.seed(0)
failed = 0
for test in [calm_busy_wild_always_rises, generator_disorder_rises, known_answers, one_odd_value_changes_little,
             values_beyond_the_limits_are_noticed, browser_tabs_do_not_change_the_reading,
             tcp_values_stay_in_order, csv_files_are_read]:
    try:
        test()
        print("OK:", test.__name__)
    except Exception as e:
        failed += 1
        print(f"FAIL: {test.__name__}: {type(e).__name__}: {e}")
sys.exit(1 if failed else 0)
