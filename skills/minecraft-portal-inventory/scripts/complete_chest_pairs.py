"""Link double chests and complete companions at a portal's scan boundary."""

import argparse
from collections import defaultdict
from contextlib import closing
import math
from pathlib import Path
import re
import sqlite3
import time

from mc_bridge import blocks, configure, state
from scan_inventory import (
    BATCH_SIZE, ensure_portal_dimensions, extra_stops, nearby_visit, restore, retry_read, store_result,
)
from server_chest_reads import ChestFeedback, parse_chest


CLOCKWISE = {"north": (1, 0), "east": (0, 1), "south": (-1, 0), "west": (0, -1)}
CHESTS = {"minecraft:chest", "minecraft:trapped_chest"}
CONFIRMED_STATUSES = ("stocked", "empty", "loot_pending")

PAIR_TABLE = """
CREATE TABLE IF NOT EXISTS double_chest_pairs (
    left_chest_id INTEGER PRIMARY KEY REFERENCES chests(id),
    right_chest_id INTEGER NOT NULL UNIQUE REFERENCES chests(id),
    CHECK(left_chest_id <> right_chest_id)
)
"""

PAIR_VIEW = """
CREATE VIEW portal_full_chest_inventory AS
WITH blocks AS (
    SELECT portal_id, chest_id FROM portal_chests
    {companions}
)
SELECT p.name AS waypoint, c.dimension,
       CAST(COALESCE(d.left_chest_id,c.id) AS INTEGER) AS container_id,
       c.id AS chest_block_id, c.x, c.y, c.z, c.block_id, c.chest_type,
       (pc.chest_id IS NOT NULL) AS within_radius, c.inventory_status,
       i.slot, i.item_id, i.count, i.components_snbt
FROM blocks b
JOIN portals p ON b.portal_id=p.id
JOIN chests c ON b.chest_id=c.id
LEFT JOIN portal_chests pc ON b.portal_id=pc.portal_id AND b.chest_id=pc.chest_id
LEFT JOIN double_chest_pairs d ON c.id=d.left_chest_id OR c.id=d.right_chest_id
LEFT JOIN chest_items i ON c.id=i.chest_id
"""

COMPANIONS = """
UNION
SELECT pc.portal_id, d.right_chest_id FROM portal_chests pc
JOIN double_chest_pairs d ON pc.chest_id=d.left_chest_id
UNION
SELECT pc.portal_id, d.left_chest_id FROM portal_chests pc
JOIN double_chest_pairs d ON pc.chest_id=d.right_chest_id
"""


def mate_of(chest):
    direction = CLOCKWISE.get(chest["facing"])
    if direction is None or chest["chest_type"] not in ("left", "right"):
        return None
    dx, dz = direction
    if chest["chest_type"] == "right":
        dx, dz = -dx, -dz
    return chest["x"] + dx, chest["y"], chest["z"] + dz


def matches(chest, mate):
    return (
        mate is not None
        and mate["block_id"] == chest["block_id"]
        and mate["facing"] == chest["facing"]
        and mate["chest_type"] != chest["chest_type"]
        and mate_of(mate) == (chest["x"], chest["y"], chest["z"])
    )


def live_row(pos, block):
    if block[0] not in CHESTS:
        return None
    half = re.search("type=(single|left|right)", block[1])
    facing = re.search("facing=(north|east|south|west)", block[1])
    if not (half and facing):
        return None
    x, y, z = pos
    return {
        "x": x,
        "y": y,
        "z": z,
        "block_id": block[0],
        "chest_type": half[1],
        "facing": facing[1],
    }


def pending_visits(db, rows, dimension):
    visits = defaultdict(list)
    unresolved = set()
    coverage = db.execute(
        """SELECT scan_center_x, scan_center_z, radius_blocks, min_y, max_y
           FROM portals WHERE dimension=? AND min_y IS NOT NULL AND max_y IS NOT NULL""",
        (dimension,),
    ).fetchall()
    for pos, chest in rows.items():
        if chest["chest_type"] not in ("left", "right"):
            continue
        mate = mate_of(chest)
        other = rows.get(mate)
        if matches(chest, other) and other["inventory_status"] in CONFIRMED_STATUSES:
            continue
        if mate is not None:
            x, y, z = mate
            if other is None and any(
                lo <= y <= hi and math.hypot(x + 0.5 - cx, z + 0.5 - cz) <= radius
                for cx, cz, radius, lo, hi in coverage
            ):
                # The completed radius survey already observed the mate's position.
                continue
            if (
                other is not None
                and not matches(chest, other)
                and (other["chest_type"] == "single" or mate_of(other) is not None)
            ):
                continue
        portal = db.execute(
            """SELECT p.name,p.overworld_x,p.overworld_y,p.overworld_z
                             FROM portals p JOIN portal_chests pc ON pc.portal_id=p.id
                             WHERE p.dimension=? AND pc.chest_id=? ORDER BY p.id LIMIT 1""",
            (dimension, chest["id"]),
        ).fetchone()
        if portal is None:
            continue
        if mate is None:
            print(
                f"{portal['name']} chest at {pos} has an unknown orientation",
                flush=True,
            )
            unresolved.add(pos)
            continue
        visits[tuple(portal)].append((pos, mate))
    return visits, unresolved


def companion_states(positions, dimension):
    states = blocks(positions, include_states=True, loaded_only=True)
    if not all(states.values()):
        time.sleep(0.65)
        states = blocks(positions, include_states=True, loaded_only=True)
    visited = set()
    for _ in range(4):
        missing = {(x // 16, z // 16) for (x, _, z), block in states.items() if not block}
        if not missing:
            break
        center = (
            sum(cx * 16 + 8 for cx, _ in missing) / len(missing),
            sum(cz * 16 + 8 for _, cz in missing) / len(missing),
        )
        stops = extra_stops(center, missing, visited, dimension)
        if not stops:
            break
        stop = tuple(stops[0][:3])
        visited.add(stop)
        nearby_visit(stop, dim=dimension)
        time.sleep(0.65)
        states = blocks(positions, include_states=True, loaded_only=True)
    return states


def read_companions(db, rows, visits, unresolved, dimension):
    portals = db.execute(
        "SELECT id,scan_center_x,scan_center_z,radius_blocks FROM portals WHERE dimension=?",
        (dimension,),
    ).fetchall()
    feedback = ChestFeedback()
    origin = state()
    filled = 0
    try:
        if not feedback.start():
            raise RuntimeError("Minecraft chat feedback stream was unavailable")
        for (name, x, y, z), pairs in visits.items():
            nearby_visit((x, y, z), dim=dimension)
            positions = sorted({point for pair in pairs for point in pair})
            states = companion_states(positions, dimension)
            pending = {}
            for pos, mate in pairs:
                if not (states[pos] and states[mate]):
                    print(
                        f"{name} companion check at {mate} requires loaded chunks",
                        flush=True,
                    )
                    unresolved.add(mate)
                    continue
                chest = live_row(pos, states[pos])
                other = live_row(mate, states[mate])
                captured = rows[pos]
                if (
                    chest is None
                    or mate_of(chest) != mate
                    or any(
                        chest[key] != captured[key]
                        for key in ("block_id", "chest_type", "facing")
                    )
                ):
                    print(
                        f"{name} could not verify the companion at {mate} of chest {pos}",
                        flush=True,
                    )
                    unresolved.add(mate)
                    continue
                if other is None and states[mate][0] in CHESTS:
                    print(
                        f"{name} companion at {mate} has unknown chest properties",
                        flush=True,
                    )
                    unresolved.add(mate)
                    continue
                if not matches(chest, other):
                    print(
                        f"{name} chest at {pos} has no reciprocal companion", flush=True
                    )
                    unresolved.discard(mate)
                    continue
                saved = rows.get(mate)
                if (
                    matches(chest, saved)
                    and saved["inventory_status"] in CONFIRMED_STATUSES
                ):
                    unresolved.discard(mate)
                    continue
                pending[mate] = other
            points = sorted(pending)
            for start in range(0, len(points), BATCH_SIZE):
                batch = points[start : start + BATCH_SIZE]
                replies = feedback.batch(batch)
                for pos in batch:
                    raw = replies.get(pos)
                    try:
                        result = (
                            parse_chest(pos, raw)
                            if raw is not None
                            else retry_read(pos, None, "No direct response")
                        )
                    except (ValueError, KeyError, TypeError, RecursionError) as error:
                        result = retry_read(pos, raw, str(error))
                    other = pending[pos]
                    with db:
                        db.execute(
                            """INSERT INTO chests(dimension,x,y,z,block_id,chest_type,facing)
                                      VALUES(?,?,?,?,?,?,?) ON CONFLICT(dimension,x,y,z)
                                      DO UPDATE SET block_id=excluded.block_id,chest_type=excluded.chest_type,
                                      facing=excluded.facing""",
                            (
                                dimension,
                                *pos,
                                other["block_id"],
                                other["chest_type"],
                                other["facing"],
                            ),
                        )
                        saved = db.execute(
                            "SELECT id FROM chests WHERE dimension=? AND x=? AND y=? AND z=?",
                            (dimension, *pos),
                        ).fetchone()
                        store_result(db, saved["id"], result)
                        rows[pos] = db.execute(
                            "SELECT * FROM chests WHERE id=?", (saved["id"],)
                        ).fetchone()
                        for portal in portals:
                            distance = math.hypot(
                                pos[0] + 0.5 - portal["scan_center_x"],
                                pos[2] + 0.5 - portal["scan_center_z"],
                            )
                            if distance <= portal["radius_blocks"]:
                                db.execute(
                                    "INSERT OR IGNORE INTO portal_chests VALUES (?,?,?)",
                                    (portal["id"], saved["id"], distance),
                                )
                    if result["status"] == "unreadable":
                        print(
                            f"{name} companion at {pos} needs another inventory read. {result['error']}",
                            flush=True,
                        )
                        unresolved.add(pos)
                    else:
                        unresolved.discard(pos)
                        filled += 1
    finally:
        feedback.close()
        returned = restore(origin)
        print(
            "Restored starting position",
            returned["dim"],
            returned["blockPos"],
            flush=True,
        )
    return filled


def begin_pairs(db):
    """Invalidate any old receipt before a possible interruption or field read."""
    with db:
        db.execute("INSERT OR REPLACE INTO metadata VALUES('chest_pair_check','pending')")


def save_pairs(db, dimensions, inside_only, *, verified=False):
    pairs = []
    for rows in dimensions.values():
        for chest in rows.values():
            if chest["chest_type"] == "left":
                other = rows.get(mate_of(chest))
                if matches(chest, other):
                    pairs.append((chest["id"], other["id"]))
    db.execute(PAIR_TABLE)
    description = (
        "Only blocks within each portal radius appear in portal_full_chest_inventory."
        if inside_only
        else "Both halves appear in portal_full_chest_inventory when either is within the scan radius. "
        "portal_chests contains only the blocks within the requested radius."
    )
    with db:
        db.execute("DELETE FROM double_chest_pairs")
        db.executemany("INSERT INTO double_chest_pairs VALUES (?,?)", pairs)
        db.execute("DROP VIEW IF EXISTS portal_full_chest_inventory")
        db.execute(PAIR_VIEW.format(companions="" if inside_only else COMPANIONS))
        db.execute(
            "INSERT OR REPLACE INTO metadata VALUES(?,?)",
            ("boundary_double_chests", description),
        )
        receipt = ("inside_only" if inside_only else "full") if verified else "incomplete"
        db.execute("INSERT OR REPLACE INTO metadata VALUES('chest_pair_check',?)",(receipt,))
    return len(pairs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bridge-config", type=Path, required=True)
    parser.add_argument(
        "--database", type=Path, required=True, help="Completed scan database"
    )
    parser.add_argument(
        "--inside-only",
        action="store_true",
        help="Restrict companion rows to each portal radius",
    )
    args = parser.parse_args()
    try:
        with closing(
            sqlite3.connect(f"{args.database.resolve().as_uri()}?mode=rw", uri=True)
        ) as db:
            db.row_factory = sqlite3.Row
            db.execute("PRAGMA foreign_keys=ON")
            ensure_portal_dimensions(db)
            if db.execute("""
                SELECT NOT EXISTS (SELECT 1 FROM portals) OR EXISTS (
                    SELECT 1 FROM portals WHERE scan_status<>'complete'
                         OR scan_center_x IS NULL OR scan_center_z IS NULL
                )
            """).fetchone()[0]:
                raise ValueError("Complete the portal scan before linking chest pairs")
            if (
                args.inside_only
                and db.execute("""SELECT EXISTS
                   (SELECT 1 FROM chests c WHERE NOT EXISTS (SELECT 1 FROM portal_chests pc WHERE pc.chest_id=c.id))
            """).fetchone()[0]
            ):
                raise ValueError(
                    "--inside-only requires a snapshot without previous boundary companion reads"
                )
            dimensions = defaultdict(dict)
            for row in db.execute("SELECT * FROM chests"):
                dimensions[row["dimension"]][row["x"], row["y"], row["z"]] = row
            filled = 0
            unresolved = set()
            begin_pairs(db)
            verified = False
            try:
                if not args.inside_only:
                    for dimension, rows in dimensions.items():
                        visits, missing = pending_visits(db, rows, dimension)
                        if visits:
                            configure(args.bridge_config)
                            filled += read_companions(db, rows, visits, missing, dimension)
                        unresolved.update((dimension, pos) for pos in missing)
                verified = not unresolved
            finally:
                pairs = save_pairs(db, dimensions, args.inside_only, verified=verified)
                db.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        print(
            f"Linked {pairs} double chests. Read {filled} new companion inventories.",
            flush=True,
        )
        if unresolved:
            parser.exit(
                1,
                f"{len(unresolved)} unresolved companion locations. Retry this command in the same world.\n",
            )
    except (OSError, KeyError, RuntimeError, ValueError, sqlite3.Error) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
