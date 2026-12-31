# CLI guide

How to run each part of the kit, with every option. To just see the demo, use the [Quickstart](../README.md#quickstart).

> [!WARNING]
> The entropy level shown by this kit has known defects. See the notice in the [README](../README.md).

## How the parts fit

`test_stream_gen.py` sends one value per tick over a local connection. `ee_mvp.py` reads the values, calculates entropy level, slope and curvature, and serves the 3D view to your browser. The launchers start both.

The commands below assume you are in the project folder with its environment active:

```bash
source venv/bin/activate   # Windows: .\venv\Scripts\Activate.ps1
```

## Launchers

### `run-demo.py` and `run-demo.sh`

```bash
python run-demo.py
python run-demo.py --no-browser   # start without opening a browser
```

`run-demo.sh` runs the same script. The generator uses port 9009. The view uses the first free port from 8050 to 8052. Press Ctrl+C to stop.

### `run-demo.ps1` (Windows)

```powershell
./run-demo.ps1
./run-demo.ps1 -AutoBumpPorts -VizTail -VizArrowGain 1.4 -VizYG 2 -VizZG 4 -VizAspect "1,1,1.6"
./run-demo.ps1 -Stop
```

| Option | Default | Meaning |
|---|---|---|
| `-GenPort`, `-GenHost` | `9109`, `127.0.0.1` | Generator address |
| `-UiPort`, `-UiHost` | `8050`, `127.0.0.1` | Address of the view |
| `-AutoBumpPorts` | off | Try the next ports if one is in use |
| `-MaxPortAttempts` | `5` | How many ports to try |
| `-NoBrowser` | off | Do not open a browser |
| `-Stop` | | Stop the processes started by the last run |
| `-Datatype`, `-Clock`, `-Runtime`, `-Uf`, `-Seed`, `-Fmt` | `123`, `0.25`, `0`, `0.2`, `42`, `plain` | Passed to the [generator](#generator) |
| `-Dt`, `-Bins`, `-Window`, `-Alpha`, `-Tstar` | `0.25`, `24`, `180`, `0.2`, `0` | Passed to the [viewer](#viewer) |
| `-VizArrowMode`, `-VizTail`, `-VizArrowGain`, `-VizYG`, `-VizZG`, `-VizAspect`, `-VizConeSizeRef`, `-VizConeSizeMode` | `cone`, off, `1`, `1`, `1`, `auto`, `0.6`, `absolute` | Appearance; see the [viewer](#viewer) |

The Windows launcher uses generator port 9109, and the Python launcher uses 9009.

## Generator

```bash
python test_stream_gen.py --mode stdout --datatype 123 --clock 0.1 --runtime 2
python test_stream_gen.py --mode tcp --datatype 123 --clock 0.25 --runtime 0 --port 9009
```

In `tcp` mode it waits for one viewer to connect, and stops when that viewer disconnects.

| Option | Default | Meaning |
|---|---|---|
| `--mode` | `tcp` | `tcp` or `stdout`. `module` is for use from Python code only |
| `--datatype` | `123` | `123` numbers, `abc` letters, `sym` symbols, `mix` all three |
| `--clock` | `1.0` | Seconds between values |
| `--runtime` | `60` | Seconds to run; `0` runs until stopped |
| `--uf` | `0.2` | Unexpected Factor, from 0 to 1. Higher means more noise, spikes and shifts |
| `--seed` | `42` | Repeats the same random choices |
| `--host`, `--port` | `127.0.0.1`, `9009` | Address to listen on |
| `--fmt` | `plain` | `plain` or `json`. The viewer needs `plain`: it accepts `json` without an error, but the readings are meaningless |
| `--dt_for_module` | `1.0` | Used only from Python code |

## Viewer

```bash
python ee_mvp.py --source csv --path telemetry.csv
python ee_mvp.py --source tcp --tcp_host 127.0.0.1 --tcp_port 9009 --viz_tail --viz_y_gain 2 --viz_z_gain 4
```

Then open `http://127.0.0.1:8050/`. Readings are calculated only while that page is open, and each extra open tab makes the data run faster.

| Option | Default | Meaning |
|---|---|---|
| `--source` | `csv` | `csv` or `tcp` |
| `--path` | `telemetry.csv` | CSV file. Uses the `value` column, or the first column. Repeats at the end |
| `--tcp_host`, `--tcp_port` | `127.0.0.1`, `9009` | Generator address |
| `--dt` | `0.25` | Seconds per tick |
| `--bins` | `24` | Number of groups that values are sorted into |
| `--window` | `180` | Seconds of data in each entropy calculation |
| `--alpha` | `0.2` | Smoothing of H~. Lower is smoother |
| `--Tstar` | `0` | Reserved; has no effect |
| `--ui_host`, `--ui_port` | `127.0.0.1`, `8050` | Address of the view. If the port is in use, choose another |
| `--trail_len` | `240` | Number of past points to draw |
| `--viz_y_gain`, `--viz_z_gain` | `1`, `1` | Enlarge slope and curvature in the drawing |
| `--viz_arrow_gain` | `1` | Enlarge the whole arrow |
| `--viz_aspect` | `auto` | Axis proportions, such as `1,1,1.6` |
| `--viz_tail` | off | Draw a thin line along the arrow |
| `--viz_arrow_mode` | `cone` | `cone` or `line` |
| `--viz_cone_sizeref`, `--viz_cone_sizemode` | `0.6`, `absolute` | Arrowhead size; mode is `absolute` or `scaled` |
| `--agent_id`, `--confidence`, `--mode_bias`, `--intensity`, `--caps_wip` | `101`, `0.999`, `0.02`, `1.0`, `3` | Fixed values copied into the printed frames. They are not calculated from the data |

## Other tools

These use the separate streaming version in `ee/`. They are not connected to the demo.

```bash
python tools/ee_bench.py           # time each calculation
python tools/make_scenarios.py     # rewrite the sample data in web/scenarios/
python ws/ee_stream_server.py      # stream readings as JSON at ws://127.0.0.1:8765
```

There is no working page for the WebSocket stream at present. The sample scenarios are hand-made shapes for display, not readings from the engine.

## Troubleshooting

| Problem | Try |
|---|---|
| Browser did not open | Open `http://127.0.0.1:8050/` yourself. If the launcher printed a different port, use that one |
| Port in use (Windows) | `./run-demo.ps1 -Stop`, or `./run-demo.ps1 -AutoBumpPorts` |
| Port in use (viewer) | Add `--ui_port 8060` |
| `run-demo.ps1` is blocked | `powershell -ExecutionPolicy Bypass -File run-demo.ps1` |
| Missing packages | `pip install -r requirements.txt` in the active environment |
| Arrow looks flat | Raise `--viz_y_gain` and `--viz_z_gain`, or `-VizYG` and `-VizZG` on Windows |
| View stutters | Raise `--dt`, for example to `0.5`, and use the same `--clock` on the generator |

Keep the addresses at `127.0.0.1`. Other settings can expose the demo, which has no password, to your network.
