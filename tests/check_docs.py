#!/usr/bin/env python3
"""Check the documentation: links work, and documented options really exist.

Standard library only. External web links are not visited.
"""
import pathlib
import re
import subprocess
import sys
from urllib.parse import unquote

ROOT = pathlib.Path(__file__).resolve().parents[1]
DOCS = ["README.md", "CONTRIBUTING.md", "CHANGELOG.md", "docs/CLI_GUIDE.md", "archive/README.md"]
LINKS_ONLY = ["docs/ROADMAP.md"]  # a 2025 plan: its options were never built
SCRIPTS = ["ee_mvp.py", "test_stream_gen.py", "run-demo.py", "tools/ee_bench.py"]
problems = []


def slug(heading):
    text = re.sub(r"[^\w\- ]", "", heading.replace("`", "").strip().lower())
    return text.replace(" ", "-")


def without_code(text):
    return re.sub(r"^```.*?^```", "", text, flags=re.S | re.M)


def anchors(path):
    text = without_code(path.read_text(encoding="utf-8"))
    return {slug(h) for h in re.findall(r"^#+ (.+)$", text, flags=re.M)}


def script_options(script):
    source = (ROOT / script).read_text(encoding="utf-8")
    return set(re.findall(r"""add_argument\(\s*["'](--[\w-]+)""", source))


def powershell_options():
    text = (ROOT / "run-demo.ps1").read_text(encoding="utf-8")
    block = text[text.index("param("):text.index("# --- Helpers")]
    return {n.lower() for n in re.findall(r"^\s*\[\w+\]\s*\$(\w+)", block, flags=re.M)}


options = {s: script_options(s) for s in SCRIPTS}
options["run-demo.sh"] = options["run-demo.py"]
ps_options = powershell_options()
known = set().union(*options.values()) | {"--help"}

for name in DOCS + LINKS_ONLY:
    path = ROOT / name
    text = path.read_text(encoding="utf-8")
    if text.count("\n```") % 2:
        problems.append(f"{name}: a code block is not closed")
    prose = re.sub(r"`[^`\n]*`", "", without_code(text))
    targets = re.findall(r"\]\(([^)\s]+)\)", prose) + re.findall(r"^\[[^\]]+\]: (\S+)", prose, flags=re.M)
    for target in targets:
        if re.match(r"https?:", target):
            continue
        file, _, anchor = target.partition("#")
        dest = (path.parent / unquote(file)).resolve() if file else path
        if not dest.exists():
            problems.append(f"{name}: broken link {target}")
        elif anchor and anchor not in anchors(dest):
            problems.append(f"{name}: no heading for {target}")
    if name in LINKS_ONLY:
        continue
    if "OWNER/REPO" in text:
        problems.append(f"{name}: placeholder OWNER/REPO")

    # Command lines: each option must belong to the script on that line.
    for line in text.splitlines():
        for script, opts in options.items():
            m = re.search(re.escape(script) + r"\b([^`#|]*)", line)
            if m:
                for opt in re.findall(r"(?<!\S)--[\w-]+", m.group(1)):
                    if opt not in opts:
                        problems.append(f"{name}: {script} has no option {opt}")
        m = re.search(r"run-demo\.ps1\b([^`#|]*)", line)
        if m:
            for opt in re.findall(r"(?<!\S)-([A-Za-z]\w*)", m.group(1)):
                if opt.lower() not in ps_options:
                    problems.append(f"{name}: run-demo.ps1 has no option -{opt}")
    # Options mentioned on their own, such as in tables.
    for opt in re.findall(r"`(--[\w-]+)[^`]*`", text):
        if opt not in known:
            problems.append(f"{name}: no script has option {opt}")

# The guide must also cover every option of the scripts people run.
guide = (ROOT / "docs/CLI_GUIDE.md").read_text(encoding="utf-8")
for script in ["ee_mvp.py", "test_stream_gen.py", "run-demo.py"]:
    for opt in sorted(options[script]):
        if not re.search(re.escape(opt) + r"(?![\w-])", guide):
            problems.append(f"docs/CLI_GUIDE.md: {script} {opt} is not documented")
for opt in sorted(ps_options):
    if not re.search(r"`-" + opt + r"`", guide, flags=re.I):
        problems.append(f"docs/CLI_GUIDE.md: run-demo.ps1 -{opt} is not documented")

if (ROOT / "LICENSE").read_text(encoding="utf-8").splitlines()[0] != "MIT License":
    problems.append("LICENSE: should start with 'MIT License'")
tracked = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True).stdout.splitlines()
for f in tracked:
    if re.search(r"\bcopy\b", f) and not f.startswith("archive/"):
        problems.append(f"{f}: move copies to archive/")

print("\n".join("FAIL: " + p for p in problems) or f"OK: {len(DOCS + LINKS_ONLY)} documents checked")
sys.exit(1 if problems else 0)
