#!/usr/bin/env python3
"""
Entropy viewer: watch the entropy of a stream of numbers, live in your browser.

  python ee_mvp.py                                      # built-in demo
  python ee_mvp.py --source csv --path telemetry.csv    # your own numbers
  python ee_mvp.py --source tcp --tcp_port 9009         # test_stream_gen.py

The calculation is in ee/stream.py, and the data sources are in ee/sources.py.
"""
import argparse
import json
import logging
import math
import socket
import sys
import threading
import time
import uuid
from collections import deque

import flask.cli
import plotly.graph_objects as go
from dash import Dash, dcc, html
from dash.dependencies import Input, Output
from plotly.subplots import make_subplots

from ee.sources import CSVSource, DemoSource, TCPSource
from ee.stream import EntropyStream

INK, MUTED, LINE, BLUE = "#191919", "#5f5f5f", "#e4e4e4", "#257de0"
MODES = [("calm", "Calm"), ("busy", "Busy"), ("wild", "Wild")]
# Where limits come from when --low and --high are not given, plus timing defaults.
DEFAULTS = {
    "demo": {"dt": 0.1, "window": 12.0, "bins": 20},
    "csv": {"dt": 0.25, "window": 60.0, "bins": 24},
    "tcp": {"dt": 0.25, "window": 60.0, "bins": 24, "limits": (-12.0, 12.0)},
}


def describe(reading):
    if reading < 0.45:
        return "Low", "The next value is fairly easy to guess."
    if reading < 0.85:
        return "Medium", "The next value is harder to guess."
    return "High", "The next value could land almost anywhere."


class Monitor:
    """Reads values on its own clock, so open browser tabs cannot affect the result."""

    def __init__(self, source, engine, frame=None, history=600):
        self.source, self.engine, self.frame = source, engine, frame
        self.lock = threading.Lock()
        self.values = deque(maxlen=engine.window)
        self.readings = deque(maxlen=history)
        self.tips = deque(maxlen=240)
        self.changed_at = None
        self.error = None

    def start(self):
        threading.Thread(target=self._run, daemon=True).start()

    def _run(self):
        try:
            due = time.monotonic()
            while True:
                x = self.source.next()
                if x is not None:
                    self.add(x)
                if not isinstance(self.source, TCPSource):  # a TCP source sets its own pace
                    due = max(due + self.engine.dt, time.monotonic() - 1)
                    time.sleep(max(0.0, due - time.monotonic()))
        except Exception as e:  # show the problem instead of freezing silently
            self.error = f"{type(e).__name__}: {e}"
            raise

    def add(self, x):
        with self.lock:
            r = self.engine.update(x)
            self.values.append(x)
            self.readings.append(r["H"])
            self.tips.append((r["H"], r["Y"], r["Z"]))
        if self.frame:
            print(json.dumps(self.frame(r)), flush=True)

    def set_mode(self, mode):
        with self.lock:
            if mode != self.source.mode:
                self.source.mode = mode
                self.changed_at = self.engine.seen

    def snapshot(self):
        with self.lock:
            e = self.engine
            stale = 0
            if self.changed_at is not None:
                stale = max(0, self.changed_at + e.window - e.seen)
            return {
                "values": list(self.values), "counts": e.counts.tolist(),
                "readings": list(self.readings), "tips": list(self.tips),
                "reading": e.H, "slope": e.Y, "curve": e.Z, "seen": e.seen,
                "filled": e.filled, "outside": e.outside_share, "stale": stale,
            }


# ---------------------------------------------------------------- charts

def base_layout(fig, height):
    fig.update_layout(
        height=height, margin=dict(l=38, r=8, t=34, b=36), showlegend=False,
        paper_bgcolor="white", plot_bgcolor="white", uirevision="keep",
        font=dict(family="system-ui, Segoe UI, sans-serif", size=13, color=MUTED),
        hoverlabel=dict(bgcolor="white"))
    fig.update_xaxes(showgrid=False, zeroline=False, linecolor=LINE)
    fig.update_yaxes(gridcolor=LINE, zeroline=False)
    return fig


def data_figure(snap, engine):
    """Dots on the left; on the right, a bar for each height the dots can land in."""
    fig = make_subplots(rows=1, cols=2, shared_yaxes=True, horizontal_spacing=0.03,
                        column_widths=[0.56, 0.44])
    values, n = snap["values"], len(snap["values"])
    ages = [(i - n + 1) * engine.dt for i in range(n)]
    shown = [min(engine.high, max(engine.low, v)) for v in values]
    fig.add_trace(go.Scatter(
        x=ages, y=shown, customdata=values, mode="markers",
        marker=dict(size=7, color=BLUE, opacity=0.65),
        hovertemplate="value %{customdata:.1f}<br>%{x:.1f} s ago<extra></extra>"), 1, 1)
    width = (engine.high - engine.low) / engine.bins
    centers = [engine.low + (i + 0.5) * width for i in range(engine.bins)]
    fig.add_trace(go.Bar(
        x=snap["counts"], y=centers, orientation="h", width=width * 0.86,
        marker=dict(color=BLUE), customdata=[[c - width / 2, c + width / 2] for c in centers],
        hovertemplate="%{x} values between %{customdata[0]:.1f} and %{customdata[1]:.1f}<extra></extra>"), 1, 2)
    base_layout(fig, 340)
    pad = (engine.high - engine.low) * 0.02
    fig.update_yaxes(range=[engine.low - pad, engine.high + pad])
    fig.update_xaxes(range=[-engine.window * engine.dt * 1.02, engine.dt], title="seconds ago",
                     tickformat=".0f", nticks=7, row=1, col=1)
    # A fixed scale, so the same number of values visibly spreads thinner.
    most = max(0.6 * engine.window, 1.05 * max(snap["counts"]))
    fig.update_xaxes(title="how many", range=[0, most], nticks=5, row=1, col=2)
    for text, x in (("1. Values arriving", 0), ("2. Landing spots", 0.575)):
        fig.add_annotation(text=f"<b>{text}</b>", x=x, y=1.12, xref="paper", yref="paper",
                           xanchor="left", showarrow=False, font=dict(color=INK, size=15))
    return fig


def history_figure(snap, engine, length):
    y = snap["readings"]
    x = [(i - len(y) + 1) * engine.dt for i in range(len(y))]
    fig = go.Figure(go.Scatter(x=x, y=y, mode="lines", line=dict(color=BLUE, width=2.5),
                               hovertemplate="entropy %{y:.2f}<extra></extra>"))
    base_layout(fig, 150)
    fig.update_layout(margin=dict(l=38, r=8, t=8, b=36))
    fig.update_yaxes(range=[-0.03, 1.03], tickvals=[0, 0.5, 1])
    fig.update_xaxes(range=[-length * engine.dt, 0], title="seconds ago", tickformat=".0f")
    return fig


def arrow_figure(snap, args):
    """The original 3D view: X is the reading, Y its slope, Z its curvature."""
    gain, gy, gz = args.viz_arrow_gain, args.viz_y_gain, args.viz_z_gain

    def scale(tip):
        return tip[0] * gain, tip[1] * gy * gain, tip[2] * gz * gain

    x, y, z = scale((snap["reading"] or 0.0, snap["slope"], snap["curve"]))
    fig = go.Figure()
    if args.viz_arrow_mode == "cone":
        if math.hypot(x, y, z) < 1e-9:
            x = 1e-3
        fig.add_trace(go.Cone(x=[0], y=[0], z=[0], u=[x], v=[y], w=[z], anchor="tail",
                              sizemode=args.viz_cone_sizemode, sizeref=args.viz_cone_sizeref,
                              showscale=False, colorscale=[[0, BLUE], [1, BLUE]]))
    if args.viz_tail or args.viz_arrow_mode == "line":
        fig.add_trace(go.Scatter3d(x=[0, x], y=[0, y], z=[0, z], mode="lines",
                                   line=dict(width=6, color=BLUE)))
    trail = [scale(t) for t in snap["tips"][-args.trail_len:]]
    if len(trail) > 1:
        tx, ty, tz = zip(*trail)
        fig.add_trace(go.Scatter3d(x=tx, y=ty, z=tz, mode="lines",
                                   line=dict(width=3, color="rgba(60,60,60,0.45)")))
    scene = dict(xaxis_title="Entropy", yaxis_title="Slope", zaxis_title="Curvature")
    scene["xaxis"] = dict(range=[0, max(1.0, gain)])
    try:
        ax, ay, az = (float(v) for v in args.viz_aspect.split(","))
        scene.update(aspectmode="manual", aspectratio=dict(x=ax, y=ay, z=az))
    except ValueError:
        scene.update(aspectmode="cube")
    fig.update_layout(height=460, margin=dict(l=0, r=0, t=0, b=0), scene=scene, showlegend=False,
                      paper_bgcolor="white", uirevision="keep")
    return fig


# ---------------------------------------------------------------- page

CSS = """
*{box-sizing:border-box}
:root{--Dash-Fill-Interactive-Strong:#257de0;--Dash-Text-Primary:#191919;accent-color:#257de0}
body{margin:0;background:#f6f6f4;color:#191919;font:17px/1.5 system-ui,"Segoe UI",sans-serif}
main{max-width:1040px;margin:0 auto;padding:24px 20px 48px}
h1{font-size:30px;margin:0 0 4px} h2{font-size:15px;margin:0 0 6px}
.lead{margin:0 0 18px;color:#444;max-width:44em}
.card{background:#fff;border:1px solid #e4e4e4;border-radius:12px;padding:16px;margin-bottom:14px}
.modes{border:0;margin:0 0 14px;padding:0;display:flex;gap:10px;align-items:center;flex-wrap:wrap}
.modes label{display:inline-flex;align-items:center;gap:8px;margin-right:10px;padding:9px 18px;border:1px solid #bdbdbd;border-radius:999px;background:#fff;cursor:pointer}
.modes label:has(input:checked){border-color:#257de0;box-shadow:inset 0 0 0 1px #257de0;font-weight:600}
.modes label:focus-within{outline:3px solid #a9cdf6}
.result>div{min-width:0}.result{display:grid;grid-template-columns:minmax(230px,1fr) 2fr;gap:20px;align-items:center}
@media(max-width:700px){.result{grid-template-columns:1fr}.card{padding:12px}main{padding:16px 12px 40px}
.modes label{margin:0 6px 8px 0;padding:8px 14px}}
.number{font-size:52px;font-weight:700;line-height:1.1;font-variant-numeric:tabular-nums}
.track{height:12px;border-radius:6px;background:#e4e4e4;overflow:hidden;margin:6px 0 2px}
.fill{height:100%;background:#257de0;transition:width .4s}
.ends{display:flex;justify-content:space-between;font-size:13px;color:#5f5f5f}
.note{min-height:1.5em;margin-bottom:8px;color:#5f5f5f;font-size:15px}.note.alert{color:#9a3b00;font-weight:600}
.small{font-size:13px;color:#5f5f5f}
"""


class ViewerUI:
    def __init__(self, args, monitor, about):
        self.args, self.monitor, self.about = args, monitor, about
        self.app = Dash(__name__, title="Entropy, live", update_title=None)
        self.app.index_string = self.app.index_string.replace("{%css%}", "{%css%}<style>" + CSS + "</style>")
        self.app.layout = self.layout  # a function, so a new tab shows the current setting
        self.app.callback(
            Output("data", "figure"), Output("history", "figure"), Output("number", "children"),
            Output("fill", "style"), Output("word", "children"), Output("meaning", "children"),
            Output("note", "children"), Output("note", "className"), Output("status", "children"),
            Input("tick", "n_intervals"))(self.refresh)
        self.app.callback(Output("arrow", "figure"), Output("arrow-box", "style"),
                          Input("tick", "n_intervals"), Input("advanced", "value"))(self.advanced)
        if isinstance(monitor.source, DemoSource):
            self.app.callback(Output("mode-set", "children"), Input("mode", "value"),
                              prevent_initial_call=True)(self.choose)

    def layout(self):
        source = self.monitor.source
        data, history = self.refresh(None)[:2]
        controls = []
        if isinstance(source, DemoSource):
            controls = [html.Div(className="modes", role="group", **{"aria-label": "How spread out is the data?"}, children=[
                html.Strong("Make the data:"),
                dcc.RadioItems(id="mode", value=source.mode, inline=True,
                               options=[{"label": text, "value": key} for key, text in MODES]),
                html.Span(id="mode-set", hidden=True)])]
        return html.Main([
            html.H1("Entropy, live"),
            html.P("Entropy measures how spread out the possibilities are. When values keep landing in the "
                   "same few places, it is low. When they could land anywhere, it is high.", className="lead"),
            *controls,
            html.Div(id="note", className="note", role="status"),
            html.Div(className="card", children=[
                dcc.Graph(id="data", figure=data, config={"displayModeBar": False}),
                html.Div(self.about, className="small")]),
            html.Div(className="card result", children=[
                html.Div([
                    html.H2("3. The entropy reading"),
                    html.Div("–", id="number", className="number"),
                    html.Div(html.Div(id="fill", className="fill", style={"width": "0%"}), className="track"),
                    html.Div([html.Span("0 = all in one place"), html.Span("1 = spread evenly")], className="ends"),
                    html.Div([html.Strong(id="word"), " ", html.Span(id="meaning")], style={"marginTop": "10px"})]),
                html.Div([html.H2("The reading over the last minute" if isinstance(source, DemoSource)
                                  else "The reading over time"),
                          dcc.Graph(id="history", figure=history, config={"displayModeBar": False})])]),
            dcc.Checklist(id="advanced", value=[], options=[{"label": " Advanced: show the 3D arrow", "value": "on"}]),
            html.Div(id="arrow-box", className="card", style={"display": "none"}, children=[
                dcc.Graph(id="arrow"),
                html.Div("X is the reading, Y is how fast it is changing, and Z is how fast that change is changing. "
                         "Drag to turn it.", className="small")]),
            html.P(id="status", className="small"),
            dcc.Interval(id="tick", interval=500)])

    def choose(self, mode):
        if mode in DemoSource.SPREAD:
            self.monitor.set_mode(mode)
        return mode

    def note(self, snap):
        """The one thing the reader most needs to know right now."""
        source, dt = self.monitor.source, self.monitor.engine.dt
        if self.monitor.error:
            return f"The viewer stopped reading data. {self.monitor.error}", True
        if isinstance(source, TCPSource) and not source.connected:
            return f"Waiting for data from {source.host}:{source.port}. Is the generator running?", True
        if getattr(source, "skipped", 0) and not snap["seen"]:
            return "Data is arriving, but it is not numbers. This viewer reads numbers only.", True
        if snap["outside"] > 0.05:
            return (f"{snap['outside']:.0%} of recent values are outside {self.monitor.engine.low:g} to "
                    f"{self.monitor.engine.high:g}, so the reading is not reliable. Set wider limits with "
                    "--low and --high."), True
        if snap["filled"] < 1:
            return f"Warming up: collecting the first values ({snap['filled']:.0%}).", False
        if snap["stale"]:
            return (f"Catching up: about {math.ceil(snap['stale'] * dt)} more seconds until all the values "
                    "shown are from the new setting."), False
        return "", False

    def refresh(self, _):
        snap = self.monitor.snapshot()
        engine = self.monitor.engine
        r = snap["reading"]
        word, meaning = describe(r) if r is not None else ("", "")
        text, alert = self.note(snap)
        skipped = getattr(self.monitor.source, "skipped", 0)
        status = f"{snap['seen']} values so far" + (f", {skipped} skipped because they are not numbers" if skipped else "")
        return (data_figure(snap, engine), history_figure(snap, engine, self.monitor.readings.maxlen),
                "–" if r is None else f"{r:.2f}", {"width": f"{100 * (r or 0):.0f}%"},
                word and word + ".", meaning, text, "note alert" if alert else "note", status)

    def advanced(self, _, value):
        if not value:
            return go.Figure(), {"display": "none"}
        return arrow_figure(self.monitor.snapshot(), self.args), {}


# ---------------------------------------------------------------- start

def build_arg_parser():
    p = argparse.ArgumentParser(description="Watch the entropy of a stream of numbers, live in your browser.")
    p.add_argument("--source", choices=["demo", "csv", "tcp"], default="demo", help="where the numbers come from")
    p.add_argument("--path", default="telemetry.csv", help="CSV file, with --source csv")
    p.add_argument("--tcp_host", default="127.0.0.1", help="with --source tcp")
    p.add_argument("--tcp_port", type=int, default=9009, help="with --source tcp")
    p.add_argument("--low", type=float, help="lowest value to expect")
    p.add_argument("--high", type=float, help="highest value to expect")
    p.add_argument("--dt", type=float, help="seconds between values")
    p.add_argument("--window", type=float, help="seconds of data in each reading")
    p.add_argument("--bins", type=int, help="number of bars the values are sorted into")
    p.add_argument("--alpha", type=float, default=0.2, help="smoothing, from 0 to 1; lower is smoother")
    p.add_argument("--ui_host", default="127.0.0.1", help="address of the web page")
    p.add_argument("--ui_port", type=int, default=8050, help="port of the web page")
    p.add_argument("--trail_len", type=int, default=240, help="3D arrow: past points to draw, up to 240")
    p.add_argument("--viz_y_gain", type=float, default=1.0, help="3D arrow: enlarge slope")
    p.add_argument("--viz_z_gain", type=float, default=1.0, help="3D arrow: enlarge curvature")
    p.add_argument("--viz_arrow_gain", type=float, default=1.0, help="3D arrow: enlarge everything")
    p.add_argument("--viz_aspect", default="auto", help="3D arrow: axis proportions, such as 1,1,1.6")
    p.add_argument("--viz_tail", action="store_true", help="3D arrow: draw a line along it")
    p.add_argument("--viz_arrow_mode", choices=["cone", "line"], default="cone")
    p.add_argument("--viz_cone_sizeref", type=float, default=0.6)
    p.add_argument("--viz_cone_sizemode", choices=["absolute", "scaled"], default="absolute")
    p.add_argument("--frames", action="store_true", help="print each reading as an EeFrame (JSON)")
    p.add_argument("--agent_id", type=int, default=101, help="fixed value copied into frames")
    p.add_argument("--confidence", type=float, default=0.999, help="fixed value copied into frames")
    p.add_argument("--mode_bias", type=float, default=0.02, help="fixed value copied into frames")
    p.add_argument("--intensity", type=float, default=1.0, help="fixed value copied into frames")
    p.add_argument("--caps_wip", type=int, default=3, help="fixed value copied into frames")
    return p


def make_frame(args):
    def frame(r):
        return {
            "event": "ee.nudge", "schema_version": "ee-0.3", "frame_id": str(uuid.uuid4()),
            "agent_id": args.agent_id, "issued_at_ms": int(time.time() * 1000), "ttl_ms": 2000,
            "confidence": args.confidence, "mode_bias": args.mode_bias, "intensity": args.intensity,
            "constraints": {"caps_wip": args.caps_wip, "queue_policy": "OldestFirst", "emergency": False},
            "Htilde": round(r["H"], 3), "Y": round(r["Y"], 3), "Z": round(r["Z"], 3)}
    return frame


def build_monitor(args):
    """Return the monitor, and a sentence that says what the page is showing."""
    d = DEFAULTS[args.source]
    dt, window, bins = args.dt or d["dt"], args.window or d["window"], args.bins or d["bins"]
    if args.source == "demo":
        source, limits = DemoSource(), DemoSource.LIMITS
        origin = "Made-up numbers from 0 to 100, for learning."
        args.low = args.high = None
    elif args.source == "csv":
        source = CSVSource(args.path)
        limits = source.limits()
        origin = f"Numbers from {args.path}, repeating."
    else:
        source, limits = TCPSource(args.tcp_host, args.tcp_port), d["limits"]
        origin = f"Numbers from {args.tcp_host}:{args.tcp_port}."
    low = limits[0] if args.low is None else args.low
    high = limits[1] if args.high is None else args.high
    engine = EntropyStream(low=low, high=high, bins=bins, window=max(2, round(window / dt)), dt=dt, ema=args.alpha)
    about = f"{origin} Each reading uses the last {engine.window} values, sorted into {bins} bars from {low:g} to {high:g}."
    monitor = Monitor(source, engine, make_frame(args) if args.frames else None)
    if args.source == "demo":        # start with a full window, so there is nothing to wait for
        for _ in range(engine.window):
            monitor.add(source.next())
        monitor.readings.clear()
        monitor.tips.clear()
    return monitor, about


def port_is_free(host, port):
    with socket.socket() as s:
        if sys.platform != "win32":
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            s.bind((host, port))
            return True
        except OSError:
            return False


def main():
    args = build_arg_parser().parse_args()
    try:
        monitor, about = build_monitor(args)
    except (OSError, ValueError) as e:
        sys.exit(f"Could not start: {e}")
    if not port_is_free(args.ui_host, args.ui_port):
        sys.exit(f"Port {args.ui_port} is already in use. Try: python ee_mvp.py --ui_port {args.ui_port + 1}")
    ui = ViewerUI(args, monitor, about)
    monitor.start()
    logging.getLogger("werkzeug").setLevel(logging.ERROR)  # no line for every page update
    ui.app.logger.setLevel(logging.WARNING)
    flask.cli.show_server_banner = lambda *_: None  # our own message below is enough
    print(f"Open http://{args.ui_host}:{args.ui_port}/ in your browser. Press Ctrl+C here to stop.", flush=True)
    ui.app.run(debug=False, host=args.ui_host, port=args.ui_port)


if __name__ == "__main__":
    main()
