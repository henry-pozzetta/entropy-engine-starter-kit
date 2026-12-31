# Entropy Engine – Starter Kit

**See what information entropy is by playing with it.** Choose Calm, Busy or Wild data and watch the entropy reading respond. You don't need any math.

![The viewer with wild data: dots scattered from 0 to 100, short bars at every height, and an entropy reading near 1](docs/img/viewer.png)

Entropy measures how spread out the possibilities are. If values keep landing in the same few places, entropy is low. If they could land almost anywhere, it is high.

> [!NOTE]
> This is a learning tool, not a monitoring product. It measures how *spread out* values are, not whether they follow a pattern: numbers that climb steadily from 0 to 100, over and over, read as high entropy even though they are easy to predict. Its use for early warning has not been validated.

## Quickstart

You need [Python](https://www.python.org/downloads/) (tested with 3.12) and [Git](https://git-scm.com/downloads).

```bash
git clone https://github.com/henry-pozzetta/entropy-engine-starter-kit.git
cd entropy-engine-starter-kit
python run-demo.py
```

On Linux and macOS, the command may be `python3`. The first run downloads what it needs into a local `venv` folder, so it takes longer. Your browser then opens the viewer. Press **Ctrl+C** in the terminal to stop.

There are also launchers for each system:

| System | Start | Stop |
|---|---|---|
| Linux, macOS | `./run-demo.sh` | Ctrl+C |
| Windows (PowerShell) | `./run-demo.ps1` | `./run-demo.ps1 -Stop` |

If Windows blocks the script, run `powershell -ExecutionPolicy Bypass -File run-demo.ps1`, or use `python run-demo.py`.

## What you will see

1. **Values arriving.** Each dot is a new number between 0 and 100.
2. **Landing spots.** The bars count how many recent dots landed at each height.
3. **The entropy reading.** Near 0 when the dots share a few bars, and near 1 when they fill all the bars evenly.

**Try this:** start with Calm, and guess what the bars will do before you choose Wild. The reading takes about 12 seconds to catch up, because it looks at the last 12 seconds of data.

To see the original 3D arrow, tick **Advanced** at the bottom of the page.

## Use your own data

Put numbers in a CSV file with a `value` column, then run the viewer from the `venv` that the demo created:

```bash
source venv/bin/activate   # Windows: .\venv\Scripts\Activate.ps1
python ee_mvp.py --source csv --path telemetry.csv
```

The bars run from the lowest to the highest number in your file, and the file repeats at the end. All options are in the **[CLI guide](docs/CLI_GUIDE.md)**.

## What's in here

| Path | Purpose |
|---|---|
| `run-demo.py`, `run-demo.sh`, `run-demo.ps1` | Start the demo |
| `ee_mvp.py` | The viewer |
| `ee/` | The entropy calculation, and where the numbers come from |
| `test_stream_gen.py` | A separate data generator, for experimenting |
| `ws/`, `tools/` | A local WebSocket server and a speed test |
| `web/` | Early web page and sample scenario data, not connected to the demo |
| `tests/` | Checks that the reading, the demo and the documentation are right |
| `archive/` | [Older files](archive/README.md), kept for history |

## Get involved

Spend 15 minutes with the demo and tell us what you noticed in [Discussions](https://github.com/henry-pozzetta/entropy-engine-starter-kit/discussions). Bugs go in [Issues](https://github.com/henry-pozzetta/entropy-engine-starter-kit/issues). See [CONTRIBUTING](CONTRIBUTING.md), the [changelog](CHANGELOG.md) and the original [2025 roadmap](docs/ROADMAP.md).

## License

[MIT](LICENSE)
