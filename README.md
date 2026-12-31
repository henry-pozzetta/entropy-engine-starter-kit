# Entropy Engine MVP – Evaluation Kit

> [!WARNING]
> **This is a 2025 proof of concept with known signal defects.** It shows the idea of plotting entropy level, slope and curvature. It is not a reference implementation.
>
> - The displayed level (H~) can **fall** when the input becomes more disordered. Do not rely on it for monitoring, alerting or decisions.
> - Early-warning performance has not been validated.

This kit starts a sample data stream and draws its entropy as a live 3D arrow in your browser. It runs on your own machine and sends no telemetry.

## Quickstart

You need [Python](https://www.python.org/downloads/) (tested with 3.12) and [Git](https://git-scm.com/downloads).

```bash
git clone https://github.com/henry-pozzetta/entropy-engine-starter-kit.git
cd entropy-engine-starter-kit
python run-demo.py
```

On Linux and macOS, the command may be `python3`. The first run downloads the packages it needs into a local `venv` folder, so it takes longer. Your browser then opens at `http://127.0.0.1:8050/`. Press **Ctrl+C** in the terminal to stop.

There are also launchers for each system:

| System | Start | Stop |
|---|---|---|
| Linux, macOS | `./run-demo.sh` | Ctrl+C |
| Windows (PowerShell) | `./run-demo.ps1` | `./run-demo.ps1 -Stop` |

If Windows blocks the script, run `powershell -ExecutionPolicy Bypass -File run-demo.ps1`, or use `python run-demo.py`.

## What you will see

| Axis | Meaning |
|---|---|
| **X** | H~, the entropy level, scaled from 0 to 1 |
| **Y** | Slope: how fast the level is changing |
| **Z** | Curvature: how fast the slope is changing |

The arrow starts at the origin and points to the current reading. A faint trail shows where it has been. For the first three minutes, much of the movement comes from the data window filling up.

**Looks flat?** Slope and curvature are usually small. On Windows, enlarge them with `./run-demo.ps1 -VizYG 2 -VizZG 4`. This changes only the drawing, not the values.

## Use your own data

Put numbers in a CSV file with a `value` column, then run the viewer from the `venv` that the demo created:

```bash
source venv/bin/activate   # Windows: .\venv\Scripts\Activate.ps1
python ee_mvp.py --source csv --path telemetry.csv
```

The file repeats when it reaches the end. All options are in the **[CLI guide](docs/CLI_GUIDE.md)**.

## What's in here

| Path | Purpose |
|---|---|
| `run-demo.py`, `run-demo.sh`, `run-demo.ps1` | Start the demo |
| `ee_mvp.py` | Viewer and entropy calculation |
| `test_stream_gen.py` | Sample data generator |
| `ee/`, `ws/`, `tools/` | A separate streaming version, with a local WebSocket server and a speed test |
| `web/` | Early web page and sample scenario data, not connected to the demo |
| `tests/` | Checks that the demo starts and the documentation is accurate |
| `archive/` | [Older files](archive/README.md), kept for history |

## Get involved

Spend 30 minutes with the demo and tell us what you noticed in [Discussions](https://github.com/henry-pozzetta/entropy-engine-starter-kit/discussions). Bugs go in [Issues](https://github.com/henry-pozzetta/entropy-engine-starter-kit/issues). See [CONTRIBUTING](CONTRIBUTING.md), the [changelog](CHANGELOG.md) and the original [2025 roadmap](docs/ROADMAP.md).

## License

[MIT](LICENSE)
