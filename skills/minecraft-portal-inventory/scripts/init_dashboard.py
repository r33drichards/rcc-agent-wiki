#!/usr/bin/env python3
"""Create a local Datasette project from a completed portal inventory."""

import argparse
from pathlib import Path
import re
import runpy
import shutil
import sqlite3


TEMPLATE = Path(__file__).resolve().parents[1] / "assets" / "datasette-template"


def slug(value):
    if not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]*[a-z0-9])?", value):
        raise argparse.ArgumentTypeError("use lowercase letters, numbers, and interior hyphens")
    return value


def init_dashboard(database, output, owner, name):
    if not database.is_file():
        raise FileNotFoundError(f"Inventory database does not exist: {database}")
    if output.resolve().is_relative_to(TEMPLATE):
        raise ValueError("Choose a project directory outside the skill template")
    output.mkdir(parents=True)
    try:
        shutil.copytree(
            TEMPLATE, output, dirs_exist_ok=True,
            ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
        )
        for filename in ("app.yaml", "wasmer.toml"):
            config = output / filename
            contents = config.read_text(encoding="utf-8")
            config.write_text(
                contents.replace("__WASMER_OWNER__", owner).replace("__WASMER_APP__", name),
                encoding="utf-8",
            )
        prepare = runpy.run_path(str(output / "prepare_snapshot.py"))["prepare"]
        prepare(database, output / "data" / "inventory.db")
    except (Exception, KeyboardInterrupt):
        shutil.rmtree(output)
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, required=True, help="Completed scan SQLite database")
    parser.add_argument("--output", type=Path, required=True, help="New project directory")
    parser.add_argument("--owner", type=slug, required=True, help="Wasmer account or namespace")
    parser.add_argument("--name", type=slug, required=True, help="Wasmer app and package name")
    args = parser.parse_args()
    output = args.output.expanduser().absolute()
    try:
        init_dashboard(args.database.expanduser(), output, args.owner, args.name)
    except (OSError, RuntimeError, ValueError, sqlite3.Error) as error:
        parser.exit(1, f"{error}\n")
    print(f"Created {output} with data/inventory.db")


if __name__ == "__main__":
    main()
