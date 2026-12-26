"""Check the portable wiki and rebuild a clean Verona plan. Python 3.11+, no network."""
from __future__ import annotations

import ast
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parent
SKILLS = ROOT / "skills"
VERONA = ROOT / "verona"


def require(ok, message):
    if not ok:
        raise SystemExit("FAIL | " + str(message))


def sources():
    yield from ROOT.glob("*.md")
    yield from ROOT.glob("*.py")
    for folder in (ROOT / "wiki", SKILLS, VERONA):
        for p in sorted(folder.rglob("*")):
            if any(t in ("out", ".venv", "__pycache__") for t in p.relative_to(folder).parts):
                continue
            if p.is_file():
                require(p.resolve().is_relative_to(ROOT) and not p.is_symlink(), p)
                yield p


def check_pages():
    entries = sorted(SKILLS.glob("*/SKILL.md"))
    index = (ROOT / "wiki/Skills.md").read_text(encoding="utf-8")
    listed = re.findall(r"\(\.\./skills/([^/]+)/SKILL\.md\)", index)
    require(len(entries) == 20 and sorted(listed) == [p.parent.name for p in entries],
            "Skill folders and index disagree")
    for entry in entries:
        names = entry.read_text(encoding="utf-8").split("---", 2)
        require(len(names) == 3 and not names[0].strip(), entry)
        header = dict(line.split(": ", 1) for line in names[1].strip().splitlines())
        require(header["name"] == entry.parent.name, entry)
        require(re.fullmatch("[a-z0-9]+(?:-[a-z0-9]+)*", header["name"]), entry)
        require(1 <= len(header["description"]) <= 1024, entry)
    links = 0
    for p in sources():
        if p.suffix == ".py":
            ast.parse(p.read_text(encoding="utf-8"), filename=str(p))
        elif p.suffix == ".json":
            json.loads(p.read_text(encoding="utf-8"))
        elif p.suffix == ".md":
            s = p.read_text(encoding="utf-8")
            for raw in re.findall(r"\]\(([^)\n]+)\)", s):
                u = urlsplit(raw)
                if u.scheme in ("https", "http") or not u.path:
                    continue
                dest = (p.parent / unquote(u.path)).resolve()
                require(dest.is_relative_to(ROOT) and dest.exists(),
                        f"Broken link in {p.relative_to(ROOT)} to {raw}")
                if dest.is_dir():
                    require((dest / "README.md").exists(), f"Missing landing page in {dest}")
                links += 1
    print(f"PASS | {len(entries)} skills, {links} internal links, Python and JSON syntax", flush=True)


def run(directory, *args, capture=False):
    result = subprocess.run([sys.executable, "-E", "-B", "-S", *args], cwd=directory, check=True,
                            stdout=subprocess.PIPE if capture else None, text=True, timeout=120)
    return result.stdout


def exercise():
    run(SKILLS / "rpc-conventions", "check_reply.py")
    run(SKILLS / "building-command-highways", "highway.py", "--test")
    with tempfile.TemporaryDirectory(prefix="verona-wiki-") as tmp:
        scratch = Path(tmp)
        for path in VERONA.iterdir():
            if path.is_file() and path.suffix in (".json", ".py", ".csv"):
                shutil.copyfile(path, scratch / path.name)
        build = run(scratch, "rebuild.py", capture=True)
        require("PASS |" in build, "Rebuild did not finish its reference checks")
        run(scratch, "test_offline.py")
        out = scratch / "out"
        summary = json.loads((out / "remaining.json").read_text())
        require((summary["matched"], summary["routed"], summary["next_blocks"]) == (3886,18571,6170),
                "Review wiki totals against checkpoint")
        require((out / "Verona.html").stat().st_size > 0, "No field book")
        for lane in ("west","mid","east"):
            run(scratch, "reconcile.py", lane, "--templates", lane, capture=True)
            result = json.loads(run(scratch, "reconcile.py", lane, "--chest", f"{lane}/chest.csv",
                                    "--blocks", f"{lane}/preflight.csv", capture=True))
            pre = result["preflight"]
            require(not pre["all_explicit_air"] and pre["needed"] == pre["unknown"] > 0, lane)
            require(not result["feed"]["exact_54"] and len(result["feed"]["unknown_slots"]) == 54, lane)
        print("PASS | Reference build, field book, all three blank survey and chest templates")


if __name__ == "__main__":
    require(sys.version_info >= (3, 11), "Use Python 3.11 or newer")
    check_pages()
    exercise()
