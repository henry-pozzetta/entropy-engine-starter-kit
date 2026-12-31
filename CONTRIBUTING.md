# Contributing

Thanks for helping evolve the Entropy Engine!

## How to contribute

1. **Try the demo.** Run `python run-demo.py`, then post a screenshot in [Discussions](https://github.com/henry-pozzetta/entropy-engine-starter-kit/discussions).
2. **Report bugs and ideas** as [Issues](https://github.com/henry-pozzetta/entropy-engine-starter-kit/issues), using the templates.
3. **Send changes** as a pull request, with a clear description and steps to reproduce.

## Set up

```bash
python -m venv venv
source venv/bin/activate   # Windows: .\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Check your change

```bash
python tests/check_reading.py    # more disorder reads higher
python tests/check_docs.py       # links work, and documented options exist
python tests/check_commands.py   # documented commands run
```

GitHub runs these, and starts the demo on Linux, macOS and Windows, for every pull request.
