# CLI guide

How to run each part of the kit, with every option. To just see the demo, use the [Quickstart](../README.md#quickstart).

## How the parts fit

`ee_mvp.py` is the viewer. It makes its own demo data, or reads a CSV file, or reads values that another program such as `test_stream_gen.py` sends over a local connection. The launchers set up what it needs and start it.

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

`run-demo.sh` runs the same script. The page uses the first free port from 8050 to 8052. Press Ctrl+C to stop.

### `run-demo.ps1` (Windows)

```powershell
./run-demo.ps1
./run-demo.ps1 -AutoBumpPorts
./run-demo.ps1 -Source generator -Uf 0.8
./run-demo.ps1 -Stop
```

| Option | Default | Meaning |
|---|---|---|
| `-Source` | `demo` | `demo`, or `generator` to start the separate [generator](#generator) and use its data |
| `-GenPort`, `-GenHost` | `9109`, `127.0.0.1` | Generator address |
| `-UiPort`, `-UiHost` | `8050`, `127.0.0.1` | Address of the page |
| `-AutoBumpPorts` | off | Try the next ports if one is in use |
| `-MaxPortAttempts` | `5` | How many ports to try |
| `-NoBrowser` | off | Do not open a browser |
| `-Stop` | | Stop the processes started by the last run |
| `-Datatype`, `-Clock`, `-Runtime`, `-Uf`, `-Seed`, `-Fmt` | `123`, `0.25`, `0`, `0.2`, `42`, `plain` | Passed to the [generator](#generator), only with `-Source generator` |
| `-Dt`, `-Bins`, `-Window`, `-Alpha` | `0`, `0`, `0`, `0.2` | Passed to the [viewer](#viewer). `0` uses the viewer's own default |
| `-VizArrowMode`, `-VizTail`, `-VizArrowGain`, `-VizYG`, `-VizZG`, `-VizAspect`, `-VizConeSizeRef`, `-VizConeSizeMode` | `cone`, off, `1`, `1`, `1`, `auto`, `0.6`, `absolute` | Appearance of the 3D arrow; see the [viewer](#viewer) |

## Generator

```bash
python test_stream_gen.py --mode stdout --datatype 123 --clock 0.1 --runtime 2
python test_stream_gen.py --mode tcp --datatype 123 --clock 0.25 --runtime 0 --port 9009
```

In `tcp` mode it waits for one viewer to connect, and stops when that viewer disconnects.

| Option | Default | Meaning |
|---|---|---|
| `--mode` | `tcp` | `tcp` or `stdout`. `module` is for use from Python code only |
| `--datatype` | `123` | `123` numbers, `abc` letters, `sym` symbols, `mix` all three. The viewer reads numbers only |
| `--clock` | `1.0` | Seconds between values |
| `--runtime` | `60` | Seconds to run; `0` runs until stopped |
| `--uf` | `0.2` | Unexpected Factor, from 0 to 1. Higher means more noise, spikes and shifts |
| `--seed` | `42` | Repeats the same random choices |
| `--host`, `--port` | `127.0.0.1`, `9009` | Address to listen on |
| `--fmt` | `plain` | `plain` or `json`. The viewer reads both |
| `--dt_for_module` | `1.0` | Used only from Python code |

## Viewer

```bash
python ee_mvp.py
python ee_mvp.py --source csv --path telemetry.csv
python ee_mvp.py --source tcp --tcp_host 127.0.0.1 --tcp_port 9009
```

Then open `http://127.0.0.1:8050/`. The viewer keeps running whether or not the page is open, and extra tabs do not change the reading.

**Limits matter.** Values are sorted into bars between a lowest and a highest value that stay fixed. That is what lets the reading tell calm data from wild data. If more than 5% of recent values fall outside the limits, the page says that the reading is not reliable.

| Option | Default | Meaning |
|---|---|---|
| `--source` | `demo` | `demo`, `csv` or `tcp` |
| `--path` | `telemetry.csv` | CSV file. Uses the `value` column, or the first column. Repeats at the end |
| `--tcp_host`, `--tcp_port` | `127.0.0.1`, `9009` | Where to read values with `tcp` |
| `--low`, `--high` | see below | Lowest and highest value to expect |
| `--dt` | `0.1` demo, `0.25` others | Seconds between values |
| `--window` | `12` demo, `60` others | Seconds of data in each reading |
| `--bins` | `20` demo, `24` others | Number of bars |
| `--alpha` | `0.2` | Smoothing of the reading, up to 1. Lower is smoother |
| `--ui_host`, `--ui_port` | `127.0.0.1`, `8050` | Address of the page |
| `--frames` | off | Print each reading as an EeFrame, in JSON |
| `--agent_id`, `--confidence`, `--mode_bias`, `--intensity`, `--caps_wip` | `101`, `0.999`, `0.02`, `1.0`, `3` | Fixed values copied into frames. They are not calculated from the data |

Default limits are 0 to 100 for the demo (always), the file's own lowest and highest number for `csv`, and -12 to 12 for `tcp`, which suits the generator. For any other `tcp` data, set your own.

These options change only the 3D arrow under **Advanced**:

| Option | Default | Meaning |
|---|---|---|
| `--trail_len` | `240` | Past points to draw, up to 240 |
| `--viz_y_gain`, `--viz_z_gain` | `1`, `1` | Enlarge slope and curvature |
| `--viz_arrow_gain` | `1` | Enlarge the whole arrow |
| `--viz_aspect` | `auto` | Axis proportions, such as `1,1,1.6` |
| `--viz_tail` | off | Draw a line along the arrow |
| `--viz_arrow_mode` | `cone` | `cone` or `line` |
| `--viz_cone_sizeref`, `--viz_cone_sizemode` | `0.6`, `absolute` | Arrowhead size; mode is `absolute` or `scaled` |

## Other tools

These use the same calculation as the viewer. They are not connected to the demo.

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
| "Values are outside" message | Set `--low` and `--high` to cover your data |
| "Waiting for data" message | Start the generator, and check that `--tcp_port` matches its `--port` |
| Reading seems slow to respond | That is the window. Try a smaller `--window` |

Keep the addresses at `127.0.0.1`. Other settings can expose the demo, which has no password, to your network.
