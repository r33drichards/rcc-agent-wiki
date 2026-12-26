import argparse
from contextlib import closing
from pathlib import Path
import sqlite3
import tempfile


ROOT = Path(__file__).resolve().parent


def type_container_id(snapshot):
    """Give Datasette's text URL filters integer affinity on container IDs."""
    columns = {row[1]: row[2] for row in snapshot.execute("PRAGMA table_info(portal_full_chest_inventory)")}
    if "INT" in columns.get("container_id", "").upper():
        return

    view = snapshot.execute(
        "SELECT sql FROM sqlite_schema WHERE type='view' AND name='portal_full_chest_inventory'"
    ).fetchone()
    original = "COALESCE(d.left_chest_id,c.id) AS container_id"
    typed = "CAST(COALESCE(d.left_chest_id,c.id) AS INTEGER) AS container_id"
    if not view or view[0].count(original) != 1:
        raise ValueError("Unexpected container_id definition in the inventory view")
    snapshot.execute("DROP VIEW portal_full_chest_inventory")
    snapshot.execute(view[0].replace(original, typed, 1))


def prepare(source, destination):
    if source.resolve() == destination.resolve():
        raise ValueError("Source and destination must be different files")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent, prefix=".snapshot-") as directory:
        staging = Path(directory) / destination.name
        with closing(sqlite3.connect(staging)) as snapshot:
            with closing(sqlite3.connect(source.resolve().as_uri() + "?mode=ro", uri=True)) as original:
                original.backup(snapshot)
            report = snapshot.execute(
                "SELECT scan_status, COUNT(*) FROM portals GROUP BY scan_status"
            ).fetchall()
            if not report or any(status != "complete" for status, _ in report):
                raise ValueError(f"Inventory scans are incomplete: {report}")
            receipt = snapshot.execute(
                "SELECT value FROM metadata WHERE key='chest_pair_check'"
            ).fetchone()
            if not receipt or receipt[0] not in ("full","inside_only"):
                raise ValueError("Chest pairing is unverified. Finish the companion check for this snapshot first.")
            partial = snapshot.execute("""
                SELECT COUNT(*) FROM portals AS p
                WHERE p.expected_chunks IS NULL OR p.expected_chunks < 1
                   OR p.expected_chunks <> p.scanned_chunks
                   OR p.expected_chunks <> (SELECT COUNT(*) FROM portal_scan_chunks AS h
                                             WHERE h.portal_id=p.id AND h.scanned_at IS NOT NULL)
            """).fetchone()[0]
            if partial:
                raise ValueError("Chunk coverage is incomplete")
            unresolved = snapshot.execute(
                "SELECT COUNT(*) FROM chests WHERE inventory_status NOT IN ('empty','stocked','loot_pending')"
            ).fetchone()[0]
            if unresolved:
                raise ValueError("Unresolved storage observations remain")
            if snapshot.execute("SELECT COUNT(*) FROM chest_items WHERE slot NOT BETWEEN 0 AND 26 OR count<=0").fetchone()[0]:
                raise ValueError("Invalid item slots or counts in inventory")
            snapshot.execute("PRAGMA journal_mode=DELETE")
            with snapshot:
                type_container_id(snapshot)
                source_name = snapshot.execute(
                    "SELECT value FROM metadata WHERE key='source_waypoint_file'"
                ).fetchone()
                if source_name:
                    snapshot.execute(
                        "UPDATE metadata SET value=? WHERE key='source_waypoint_file'",
                        (Path(source_name[0]).name,),
                    )
                if snapshot.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                    raise RuntimeError("SQLite snapshot failed its integrity check")
                if snapshot.execute("PRAGMA foreign_key_check").fetchone():
                    raise RuntimeError("SQLite snapshot contains a broken inventory relationship")
            snapshot.execute("VACUUM")
        staging.replace(destination)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path, help="Database produced by the portal chest scanner")
    args = parser.parse_args()
    try:
        prepare(args.source.expanduser(), ROOT / "data" / "inventory.db")
    except (OSError, RuntimeError, ValueError, sqlite3.Error) as error:
        parser.exit(1, f"{error}\n")
