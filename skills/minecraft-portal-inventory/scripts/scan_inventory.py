"""Survey chests and placed shulkers near portals or bases and save them to SQLite."""

import argparse
from contextlib import closing
from datetime import datetime, timezone
import json
import math
from pathlib import Path
import re
import sqlite3
import time

import nbtlib

from chest_scan_core import circle_chunks, scan_loaded
from mc_bridge import OVERWORLD, PRE, arr, configure, group, lua, state, tp, xyz
from server_chest_reads import ChestFeedback, feedback_path, parse_chest

BATCH_SIZE = 5
COORDS = re.compile(r"([+-]?\d+)\s*,\s*([+-]?\d+)\s*,\s*([+-]?\d+)")
RULE = re.compile(r":?-{3,}:?")
DIMENSION = re.compile(r"[a-z0-9_.-]+:[a-z0-9_./-]+")

SCHEMA = """
CREATE TABLE IF NOT EXISTS metadata (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS portals (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    nether_x INTEGER,
    nether_y INTEGER,
    nether_z INTEGER,
    overworld_x INTEGER NOT NULL,
    overworld_y INTEGER NOT NULL,
    overworld_z INTEGER NOT NULL,
    scan_center_x REAL,
    scan_center_z REAL,
    frame_min_y INTEGER,
    center_source TEXT,
    radius_blocks INTEGER NOT NULL CHECK(radius_blocks > 0),
    min_y INTEGER,
    max_y INTEGER,
    expected_chunks INTEGER,
    scanned_chunks INTEGER NOT NULL DEFAULT 0,
    visited_at TEXT,
    scanned_at TEXT,
    scan_status TEXT NOT NULL DEFAULT 'pending',
    detail TEXT,
    dimension TEXT NOT NULL DEFAULT 'minecraft:overworld',
    center_on_waypoint INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS portal_scan_chunks (
    portal_id INTEGER NOT NULL REFERENCES portals(id),
    chunk_x INTEGER NOT NULL,
    chunk_z INTEGER NOT NULL,
    scanned_at TEXT,
    PRIMARY KEY(portal_id, chunk_x, chunk_z)
);

CREATE TABLE IF NOT EXISTS chests (
    id INTEGER PRIMARY KEY,
    dimension TEXT NOT NULL DEFAULT 'minecraft:overworld',
    x INTEGER NOT NULL,
    y INTEGER NOT NULL,
    z INTEGER NOT NULL,
    block_id TEXT NOT NULL,
    chest_type TEXT NOT NULL,
    facing TEXT NOT NULL,
    inventory_status TEXT NOT NULL DEFAULT 'pending',
    captured_at TEXT,
    source TEXT,
    loot_table TEXT,
    custom_name_snbt TEXT,
    block_nbt_snbt TEXT,
    inventory_snbt TEXT,
    error TEXT,
    UNIQUE(dimension, x, y, z)
);

CREATE TABLE IF NOT EXISTS portal_chests (
    portal_id INTEGER NOT NULL REFERENCES portals(id),
    chest_id INTEGER NOT NULL REFERENCES chests(id),
    horizontal_distance_blocks REAL NOT NULL,
    PRIMARY KEY(portal_id, chest_id)
);

CREATE TABLE IF NOT EXISTS chest_items (
    chest_id INTEGER NOT NULL REFERENCES chests(id),
    slot INTEGER NOT NULL,
    item_id TEXT NOT NULL,
    count INTEGER NOT NULL,
    components_snbt TEXT,
    item_snbt TEXT NOT NULL,
    PRIMARY KEY(chest_id, slot)
);

CREATE INDEX IF NOT EXISTS chest_items_by_item ON chest_items(item_id);
CREATE INDEX IF NOT EXISTS portal_chests_by_chest ON portal_chests(chest_id);

CREATE VIEW IF NOT EXISTS portal_chest_inventory AS
SELECT p.name AS waypoint, c.dimension, c.x, c.y, c.z, c.block_id, c.chest_type, c.facing,
       pc.horizontal_distance_blocks, c.inventory_status, c.captured_at,
       i.slot, i.item_id, i.count, i.components_snbt
FROM portals p
JOIN portal_chests pc ON p.id=pc.portal_id
JOIN chests c ON c.id=pc.chest_id
LEFT JOIN chest_items i ON i.chest_id=c.id;

CREATE VIEW IF NOT EXISTS portal_summary AS
SELECT p.name AS waypoint, p.overworld_x, p.overworld_y, p.overworld_z,
       p.radius_blocks, p.min_y, p.max_y, p.scan_status, p.expected_chunks, p.scanned_chunks,
       (SELECT COUNT(*) FROM portal_chests pc WHERE pc.portal_id=p.id) AS chest_blocks,
       (SELECT COUNT(*) FROM portal_chests pc JOIN chests c ON c.id=pc.chest_id
         WHERE pc.portal_id=p.id AND c.inventory_status IN ('stocked','empty')) AS inventories_read,
       (SELECT COUNT(*) FROM portal_chests pc JOIN chests c ON c.id=pc.chest_id
         WHERE pc.portal_id=p.id AND c.inventory_status='loot_pending') AS unopened_loot_chests,
       (SELECT COUNT(*) FROM portal_chests pc JOIN chest_items i ON pc.chest_id=i.chest_id
         WHERE pc.portal_id=p.id) AS occupied_slots
FROM portals p;
"""

FRAME_QUERY = (
    PRE
    + """assert(api:dim()=='minecraft:overworld')
local K=L:loadClass('net.minecraft.world.level.block.Blocks')
local x,y,z=table.unpack(ORIGIN)
local found={}
for a=x-6,x+6 do
 for b=y-5,y+7 do
  for c=z-6,z+6 do
   local s=world:getBlockState(B:containing(a,b,c))
   if s:is(K.NETHER_PORTAL) then
    found[#found+1]={a,b,c,tostring(s):match('axis=(%a+)')}
   end
  end
 end
end
return found
"""
)

SAFE_SURFACES = (
    PRE
    + """assert(api:dim()==SCAN_DIMENSION)
local H=L:loadClass('net.minecraft.world.level.levelgen.Heightmap$Types')
local S=L:loadClass('net.minecraft.world.level.chunk.status.ChunkStatus')
local out={}
for _,p in ipairs(TARGETS) do
 local x,z=table.unpack(p)
 local ch=world:getChunkSource():getChunk(math.floor(x/16),math.floor(z/16),S.FULL,false)
 if ch then
  local y=world:getHeight(H.MOTION_BLOCKING_NO_LEAVES,x,z)
  local q=B:containing(x,y-1,z)
  local floor=world:getBlockState(q)
  local feet=world:getBlockState(B:containing(x,y,z))
  local head=world:getBlockState(B:containing(x,y+1,z))
  local f=tostring(Reg.BLOCK:getKey(floor:getBlock()))
  if y>ch:getMinY() and floor:isFaceSturdy(world,q,D.UP) and feet:isAir() and head:isAir()
   and not (f:find('magma') or f:find('cactus') or f:find('campfire') or f:find('powder_snow')) then
   out[#out+1]={x,y,z,f}
  end
 end
end
return out
"""
)


def stamp():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def parse_portals(path):
    """Read Overworld portal arrivals and dimension-specific base waypoints."""
    rows = []
    names = set()
    columns = None
    base_table = False
    for line_number, line in enumerate(
        path.read_text(encoding="utf-8").splitlines(), 1
    ):
        if "|" not in line:
            columns = None
            continue
        cells = [
            part.strip().strip("`").strip()
            for part in line.strip().removeprefix("|").removesuffix("|").split("|")
        ]
        labels = [cell.casefold() for cell in cells]
        if labels[-1].startswith("overworld") and (
            len(labels) == 2 or (len(labels) == 3 and labels[1].startswith("nether"))
        ):
            columns = len(labels)
            base_table = False
            continue
        if labels == ["waypoint", "dimension", "coordinates"]:
            columns = len(labels)
            base_table = True
            continue
        if columns is None or all(RULE.fullmatch(cell) for cell in cells):
            continue
        if len(cells) != columns:
            raise ValueError(
                f"{path.name}:{line_number} has the wrong number of waypoint columns"
            )
        name = cells[0]
        if not name or name in names:
            raise ValueError(
                f"{path.name}:{line_number} has a blank or duplicate waypoint name"
            )
        coordinates = parse_coords(cells[-1], path, line_number)
        nether = (None, None, None)
        dimension = cells[1] if base_table else OVERWORLD
        if not DIMENSION.fullmatch(dimension):
            raise ValueError(f"{path.name}:{line_number} requires a namespaced dimension ID")
        if not base_table and columns == 3 and cells[1] not in ("", "-", "–", "—"):
            nether = parse_coords(cells[1], path, line_number)
        rows.append((name, *nether, *coordinates, dimension, int(base_table)))
        names.add(name)
    if not rows:
        raise ValueError(
            f"{path.name} has no rows in an Overworld portal or dimension waypoint table"
        )
    return rows


def parse_coords(cell, path, line_number):
    match = COORDS.fullmatch(cell)
    if match is None:
        raise ValueError(
            f"{path.name}:{line_number} requires three comma-delimited integer coordinates"
        )
    return tuple(map(int, match.groups()))


def portal_info_from_ledger(path):
    if path is None:
        return {}
    frames = {}
    for line_number, line in enumerate(
        path.read_text(encoding="utf-8").splitlines(), 1
    ):
        if not line.strip():
            continue
        try:
            record = json.loads(line)
            if record.get("tag") != "overworld_waypoint":
                continue
            entry = record["state"]
            entrance = tuple(entry["entrance"]["position"])
            frame = tuple(entry["actual_frame"])
            if not all(
                len(point) == 3 and all(type(v) is int for v in point)
                for point in (entrance, frame)
            ):
                raise ValueError("Expected integer coordinate triples")
            frames[entrance] = frame
        except (AttributeError, KeyError, TypeError, ValueError) as error:
            raise ValueError(
                f"{path.name}:{line_number} is not a valid portal ledger entry"
            ) from error
    return frames


def ensure_portal_dimensions(db):
    columns = {row[1] for row in db.execute("PRAGMA table_info(portals)")}
    with db:
        if "dimension" not in columns:
            db.execute("ALTER TABLE portals ADD COLUMN dimension TEXT NOT NULL DEFAULT 'minecraft:overworld'")
        if "center_on_waypoint" not in columns:
            db.execute("ALTER TABLE portals ADD COLUMN center_on_waypoint INTEGER NOT NULL DEFAULT 0")


def init_db(path, radius, resume, waypoints, radius_overrides=None):
    rows = parse_portals(waypoints)
    radius_overrides = radius_overrides or {}
    unknown = radius_overrides.keys() - {row[0] for row in rows}
    if unknown:
        raise ValueError(f"Unknown waypoints in radius overrides: {', '.join(sorted(unknown))}")
    rows = [(*row, radius_overrides.get(row[0], radius)) for row in rows]
    if resume and not path.is_file():
        raise FileNotFoundError(f"No scan database to resume at {path}")
    if not resume:
        with path.open("xb"):
            pass
    db = sqlite3.connect(path)
    try:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        if resume:
            ensure_portal_dimensions(db)
            previous = [
                tuple(row)
                for row in db.execute("""SELECT name,nether_x,nether_y,nether_z,
                           overworld_x,overworld_y,overworld_z,dimension,center_on_waypoint,
                           radius_blocks FROM portals""")
            ]
            if set(previous) != set(rows):
                raise ValueError(
                    "Resume requires the same waypoint names, dimensions, coordinates, and radii"
                )
        else:
            db.execute("PRAGMA journal_mode=WAL")
            db.executescript(SCHEMA)
            metadata = {
                "source_waypoint_file": waypoints.name,
                "horizontal_radius_blocks": str(radius),
                "scan_center": "Horizontal center of the portal frame or saved base waypoint",
                "vertical_coverage": "Full loaded chunk build range in each waypoint's dimension",
                "included_blocks": "minecraft:chest, minecraft:trapped_chest, placed shulker boxes",
                "double_chests": "Each block half has its own coordinates and slots",
                "inventory_status": "stocked and empty are server snapshots; loot_pending records an ungenerated loot table; unreadable marks a failed read",
                "started_at": stamp(),
            }
            if radius_overrides:
                metadata["portal_radius_overrides"] = json.dumps(radius_overrides, sort_keys=True)
            with db:
                db.executemany(
                    "INSERT INTO metadata(key,value) VALUES(?,?)", metadata.items()
                )
                db.executemany(
                    """INSERT INTO portals
                       (name,nether_x,nether_y,nether_z,overworld_x,overworld_y,overworld_z,
                        dimension,center_on_waypoint,radius_blocks)
                       VALUES (?,?,?,?,?,?,?,?,?,?)""",
                    rows,
                )
    except BaseException:
        db.close()
        raise
    return db


def portal_center(waypoint, expected):
    query = FRAME_QUERY.replace("ORIGIN", arr([waypoint])[1:-1])
    deadline = time.monotonic() + 3.0
    candidates = []
    while True:
        raw = lua(query, 4000) or []
        if raw:
            candidates = group([tuple(r) for r in raw])
            if expected is None or any(expected in candidate[2] for candidate in candidates):
                break
        if time.monotonic() >= deadline:
            break
        time.sleep(0.2)
    if not candidates:
        return waypoint[0] + 0.5, waypoint[1], waypoint[2] + 0.5, "waypoint"
    nearest = min(
        candidates,
        key=lambda r: (
            0 if expected and expected in r[2] else 1,
            min(math.dist(waypoint, p) for p in r[2]),
        ),
    )
    cells = nearest[2]
    x = min(p[0] for p in cells) + max(p[0] for p in cells) + 1
    z = min(p[2] for p in cells) + max(p[2] for p in cells) + 1
    return x / 2, min(p[1] for p in cells), z / 2, "portal_frame"


def attempt_scan(center, radius, required, known, seconds, dimension=OVERWORLD):
    expires = time.monotonic() + seconds
    heights = None
    found = {}
    while required - known:
        rows, loaded, bounds = scan_loaded(*center, radius, required - known, dimension)
        known.update(loaded)
        if bounds:
            heights = bounds
        found.update({p[:3]: p for p in rows})
        if required <= known or time.monotonic() >= expires:
            break
        time.sleep(0.2)
    return found, heights


def nearby_visit(waypoint, dim=OVERWORLD, slack=5.0):
    target = (waypoint[0] + 0.5, waypoint[1], waypoint[2] + 0.5)
    for attempt in range(2):
        tp(target, dim=dim if state()["dim"] != dim else None)
        for _ in range(8):
            seen = state()
            if seen["dim"] == dim and math.dist(xyz(seen), target) <= slack:
                return seen
            time.sleep(0.18)
    raise RuntimeError(
        ("Could not verify arrival near", waypoint, seen["dim"], seen["blockPos"])
    )


def safe_surfaces(positions, dimension=OVERWORLD):
    code = SAFE_SURFACES.replace("SCAN_DIMENSION", json.dumps(dimension))
    return lua(code.replace("TARGETS", arr(sorted(positions))), 5000) or []


def extra_stops(center, missing, visited, dimension=OVERWORLD):
    positions = set()
    for cx, cz in missing:
        for a, b in (
            (1, 0),
            (-1, 0),
            (0, 1),
            (0, -1),
            (0, 0),
            (1, 1),
            (-1, 1),
            (1, -1),
            (-1, -1),
        ):
            for offset in (4, 8, 12):
                positions.add(((cx + a) * 16 + offset, (cz + b) * 16 + offset))
    if not positions:
        return []
    candidates = safe_surfaces(positions, dimension)

    def priority(row):
        x, y, z, floor = row
        reachable = sum(
            math.hypot(x - (cx * 16 + 8), z - (cz * 16 + 8)) <= 46 for cx, cz in missing
        )
        return (-reachable, math.hypot(x - center[0], z - center[1]))

    return sorted(
        (row for row in candidates if tuple(row[:3]) not in visited), key=priority
    )


def scan_area(center, radius, scanned, dimension=OVERWORLD):
    expected = circle_chunks(*center, radius)
    loaded = expected & scanned
    all_rows, height = attempt_scan(center, radius, expected, loaded, 3.2, dimension)
    supplements = set()
    for _ in range(4):
        missing = expected - loaded
        if not missing:
            break
        stops = extra_stops(center, missing, supplements, dimension)
        if not stops:
            break
        x, y, z, floor = stops[0]
        supplements.add((x, y, z))
        nearby_visit((x, y, z), dim=dimension, slack=5.5)
        rows, h = attempt_scan(center, radius, expected, loaded, 2.6, dimension)
        all_rows.update(rows)
        if h:
            height = h
    return expected, loaded, all_rows, height


def record_scan(
    db, portal, center, source, depth, required, loaded, chests, reuse_coverage
):
    portal_id = portal["id"]
    at = stamp()
    with db:
        db.execute("DELETE FROM metadata WHERE key='chest_pair_check'")
    if depth is None and reuse_coverage:
        depth = (portal["min_y"], portal["max_y"])
    with db:
        db.execute(
            """UPDATE portals SET scan_center_x=?,scan_center_z=?,frame_min_y=?,center_source=?,
                      min_y=?,max_y=?,expected_chunks=?,scanned_chunks=?,scan_status='reading'
                      WHERE id=?""",
            (
                center[0],
                center[2],
                center[1],
                source,
                *(depth or (None, None)),
                len(required),
                len(loaded),
                portal_id,
            ),
        )
        previous = []
        if not reuse_coverage:
            previous = [
                r[0]
                for r in db.execute(
                    "SELECT chest_id FROM portal_chests WHERE portal_id=?", (portal_id,)
                )
            ]
            db.execute("DELETE FROM portal_scan_chunks WHERE portal_id=?", (portal_id,))
            db.execute("DELETE FROM portal_chests WHERE portal_id=?", (portal_id,))
        db.executemany(
            """INSERT INTO portal_scan_chunks VALUES (?,?,?,?)
                       ON CONFLICT(portal_id,chunk_x,chunk_z) DO UPDATE SET
                       scanned_at=COALESCE(portal_scan_chunks.scanned_at,excluded.scanned_at)""",
            [
                (portal_id, x, z, at if (x, z) in loaded else None)
                for x, z in sorted(required)
            ],
        )
        for x, y, z, block_id, half, facing in sorted(chests.values()):
            db.execute(
                """INSERT INTO chests(dimension,x,y,z,block_id,chest_type,facing)
                          VALUES(?,?,?,?,?,?,?) ON CONFLICT(dimension,x,y,z)
                          DO UPDATE SET block_id=excluded.block_id,chest_type=excluded.chest_type,facing=excluded.facing""",
                (portal["dimension"], x, y, z, block_id, half, facing),
            )
            chest_id = db.execute(
                "SELECT id FROM chests WHERE dimension=? AND x=? AND y=? AND z=?",
                (portal["dimension"], x, y, z),
            ).fetchone()[0]
            distance = math.hypot(x + 0.5 - center[0], z + 0.5 - center[2])
            db.execute(
                "INSERT OR IGNORE INTO portal_chests VALUES (?,?,?)",
                (portal_id, chest_id, distance),
            )
        # When a portal center changes, discard its old chest data only if no
        # scanned portal still references that chest.
        db.executemany(
            """DELETE FROM chest_items WHERE chest_id=? AND NOT EXISTS
                       (SELECT 1 FROM portal_chests WHERE chest_id=?)""",
            [(chest_id, chest_id) for chest_id in previous],
        )
        db.executemany(
            """DELETE FROM chests WHERE id=? AND NOT EXISTS
                       (SELECT 1 FROM portal_chests WHERE chest_id=?)""",
            [(chest_id, chest_id) for chest_id in previous],
        )


def store_result(db, chest_id, result):
    db.execute("DELETE FROM metadata WHERE key='chest_pair_check'")
    db.execute(
        """UPDATE chests SET inventory_status=?,captured_at=?,source=?,loot_table=?,
                 custom_name_snbt=?,block_nbt_snbt=?,inventory_snbt=?,error=? WHERE id=?""",
        (
            result["status"],
            stamp(),
            result.get("source"),
            result.get("loot_table"),
            result.get("custom_name_snbt"),
            result.get("raw_nbt"),
            result.get("inventory_snbt"),
            result.get("error"),
            chest_id,
        ),
    )
    db.execute("DELETE FROM chest_items WHERE chest_id=?", (chest_id,))
    db.executemany(
        "INSERT INTO chest_items VALUES (?,?,?,?,?,?)",
        [(chest_id, *item) for item in result.get("items", ())],
    )


def item_rows(inventory):
    if not isinstance(inventory, nbtlib.List):
        raise ValueError("Server Items output is not a list")
    result = []
    for r in inventory:
        slot = int(r["Slot"] if "Slot" in r else r["slot"])
        itemid = str(r["id"])
        count = int(r.get("count", r.get("Count", 1)))
        if not 0 <= slot < 27 or count <= 0 or not itemid.strip():
            raise ValueError("Invalid storage half slot, count or item")
        tags = r.get("components", r.get("tag"))
        result.append(
            (slot, itemid, count, tags.snbt() if tags is not None else None, r.snbt())
        )
    if len({r[0] for r in result}) != len(result):
        raise ValueError("Server inventory repeated a slot")
    return result


def retry_read(pos, raw, reason):
    retry, error = feedback_path(pos, timeout=1.45)
    if retry is not None:
        raw = retry
        try:
            return parse_chest(pos, raw)
        except (ValueError, KeyError, TypeError, RecursionError) as exc:
            reason = str(exc)
    else:
        reason = error or reason
    items, items_error = feedback_path(pos, "Items", timeout=1.35)
    if items is not None:
        try:
            decoded = item_rows(nbtlib.parse_nbt(items))
            return {
                "status": "stocked" if decoded else "empty",
                "items": decoded,
                "raw_nbt": raw,
                "inventory_snbt": items,
                "source": "server_items_path",
            }
        except (ValueError, KeyError, TypeError, RecursionError) as exc:
            reason = str(exc)
    # An unopened loot chest yields metadata instead of a materialized item
    # list. A failed read alone is never treated as an empty inventory.
    if items_error and "elements matching" in items_error.lower():
        loot, _ = feedback_path(pos, "LootTable", timeout=1.3)
        if loot is not None:
            try:
                return {
                    "status": "loot_pending",
                    "items": [],
                    "raw_nbt": raw,
                    "loot_table": str(nbtlib.parse_nbt(loot)),
                    "source": "server_loot_table_path",
                }
            except (ValueError, TypeError) as exc:
                reason = str(exc)
    return {
        "status": "unreadable",
        "items": [],
        "raw_nbt": raw,
        "inventory_snbt": items,
        "error": reason[:600],
    }


def read_inventories(db, portal, feedback, waypoint=None, chunks=None):
    dimension = portal["dimension"]
    initial = db.execute(
        """SELECT c.id,c.x,c.y,c.z FROM portal_chests pc JOIN chests c ON c.id=pc.chest_id
                          WHERE pc.portal_id=? AND c.inventory_status IN ('pending','unreadable')
                          ORDER BY pc.horizontal_distance_blocks,c.y,c.x,c.z""",
        (portal["id"],),
    ).fetchall()
    ids = {
        (r["x"], r["y"], r["z"]): r["id"] for r in initial
        if chunks is None or (r["x"] // 16, r["z"] // 16) in chunks
    }
    missing = {}
    pos = list(ids)
    if not pos:
        return
    for i in range(0, len(pos), BATCH_SIZE):
        if waypoint is not None and i % 15 == 0:
            current = state()
            distance = math.hypot(
                current["pos"]["x"] - (waypoint[0] + 0.5),
                current["pos"]["z"] - (waypoint[2] + 0.5),
            )
            if current["dim"] != dimension or distance > 12:
                nearby_visit(waypoint, dim=dimension)
        if state()["dim"] != dimension:
            raise RuntimeError("Player changed dimensions during an inventory read")
        points = pos[i : i + BATCH_SIZE]
        received = feedback.batch(points)
        with db:
            for p in points:
                raw = received.get(p)
                if raw is None:
                    missing[p] = (None, "No batched server response")
                    continue
                try:
                    result = parse_chest(p, raw)
                except (ValueError, KeyError, TypeError, RecursionError) as exc:
                    missing[p] = (raw, str(exc))
                    continue
                store_result(db, ids[p], result)
        if i and i % 50 == 0:
            print(
                f"  {portal['name']} inventory requests sent {min(i + BATCH_SIZE, len(pos))}/{len(pos)}",
                flush=True,
            )

    if missing:
        print(
            f"  Retrying {len(missing)} inventory responses at {portal['name']}",
            flush=True,
        )
    for p, (raw, error) in missing.items():
        result = retry_read(p, raw, error)
        with db:
            store_result(db, ids[p], result)
        if result["status"] == "unreadable":
            print("  Inventory needs follow-up", p, result["error"], flush=True)


def outstanding_chunks(db, portal_id, expected, loaded):
    pending_positions = db.execute("""
        SELECT c.x,c.z FROM portal_chests pc JOIN chests c ON c.id=pc.chest_id
        WHERE pc.portal_id=? AND c.inventory_status IN ('pending','unreadable')
    """, (portal_id,))
    return (expected - loaded) | {(x // 16, z // 16) for x, z in pending_positions}


def transit_stop(player_chunk, needed, visited, dimension=OVERWORLD):
    # Move through already scanned chunks when the nearest gap is beyond local view.
    target_x, target_z = min(needed, key=lambda chunk: (math.dist(player_chunk, chunk), chunk))
    cx, cz = player_chunk
    candidates = {
        (x * 16 + offset, z * 16 + offset)
        for x in range(cx - 4, cx + 5)
        for z in range(cz - 4, cz + 5)
        if (x, z) not in visited
        for offset in (4, 8, 12)
    }
    return min(
        safe_surfaces(candidates, dimension),
        key=lambda row: math.hypot(row[0] - (target_x * 16 + 8), row[2] - (target_z * 16 + 8)),
        default=None,
    )


def scan_wide_area(db, portal, center, source, scanned, reuse_coverage, feedback):
    radius = portal["radius_blocks"]
    dimension = portal["dimension"]
    horizontal = center[0], center[2]
    expected = circle_chunks(*horizontal, radius)
    loaded = expected & scanned
    covered_depth = (portal["min_y"], portal["max_y"]) if reuse_coverage else None
    stop_chunks = set()
    last_report = len(loaded)
    for _ in range(len(expected)):
        position = state()["blockPos"]
        player_chunk = position["x"] // 16, position["z"] // 16
        stop_chunks.add(player_chunk)
        needed = outstanding_chunks(db, portal["id"], expected, loaded)
        nearby = {
            (cx, cz) for cx, cz in needed
            if abs(cx - player_chunk[0]) <= 4 and abs(cz - player_chunk[1]) <= 4
        }
        observed = set()
        discovered, depth = attempt_scan(horizontal, radius, nearby, observed, 1.1, dimension)
        if observed:
            loaded.update(observed)
            covered_depth = depth or covered_depth
            record_scan(db, portal, center, source, covered_depth, expected, loaded, discovered, reuse_coverage)
            reuse_coverage = True
            read_inventories(db, portal, feedback, chunks=observed)
        if len(loaded) - last_report >= 75 or len(loaded) == len(expected) > last_report:
            print(f"  {portal['name']} covered {len(loaded)}/{len(expected)} chunks", flush=True)
            last_report = len(loaded)
        needed = outstanding_chunks(db, portal["id"], expected, loaded)
        if not needed:
            break
        stops = extra_stops(horizontal, needed, set(), dimension)
        stop = next((row for row in stops if (row[0] // 16, row[2] // 16) not in stop_chunks), None)
        if stop is None:
            stop = transit_stop(player_chunk, needed, stop_chunks, dimension)
        if stop is None:
            break
        stop_chunks.add((stop[0] // 16, stop[2] // 16))
        nearby_visit(tuple(stop[:3]), dim=dimension)
    if not reuse_coverage:
        record_scan(db, portal, center, source, covered_depth, expected, loaded, {}, False)
    return expected, loaded


def finish_portal(db, portal, expected, loaded):
    summary = db.execute(
        "SELECT * FROM portal_summary WHERE waypoint=?", (portal["name"],)
    ).fetchone()
    block_count = summary["chest_blocks"]
    unresolved = (
        block_count - summary["inventories_read"] - summary["unopened_loot_chests"]
    )
    status = "complete" if expected <= loaded and unresolved == 0 else "partial"
    detail = (
        None
        if status == "complete"
        else f"{len(expected - loaded)} missing chunks, {unresolved} unresolved container inventories"
    )
    with db:
        db.execute(
            "UPDATE portals SET scanned_at=?,scan_status=?,detail=? WHERE id=?",
            (stamp(), status, detail, portal["id"]),
        )
    print(
        f"  {portal['name']} {status}. {len(loaded)}/{len(expected)} chunks, {block_count} storage blocks, "
        f"{summary['occupied_slots']} item slots, {summary['unopened_loot_chests']} unopened loot tables.",
        flush=True,
    )


def restore(s):
    actual = state()
    if actual["dim"] == s["dim"] and math.dist(xyz(actual), xyz(s)) < 0.35:
        return actual
    tp(xyz(s), dim=s["dim"], rotation=(s["rot"]["yaw"], s["rot"]["pitch"]))
    for _ in range(16):
        a = state()
        if a["dim"] == s["dim"] and math.dist(xyz(a), xyz(s)) < 3.5:
            return a
        time.sleep(0.3)
    raise RuntimeError("Could not verify return to the starting position")


def run_scan(db, portals, ledger):
    initial = state()
    feedback = ChestFeedback()
    try:
        if not feedback.start():
            raise RuntimeError("Minecraft chat feedback stream was unavailable")
        with db:
            db.execute(
                "INSERT OR REPLACE INTO metadata VALUES('last_attempt_started_at',?)",
                (stamp(),),
            )
            db.execute(
                "DELETE FROM metadata WHERE key IN ('last_attempt_finished_at','player_restored_at')"
            )
        for i, entry in enumerate(portals, 1):
            name = entry["name"]
            dimension = entry["dimension"]
            wp = tuple(entry["overworld_" + axis] for axis in "xyz")
            print(f"[{i}/{len(portals)}] Visiting {name} at {wp} in {dimension}", flush=True)
            try:
                with db:
                    db.execute(
                        "UPDATE portals SET scan_status='visiting' WHERE id=?",
                        (entry["id"],),
                    )
                nearby_visit(wp, dim=dimension)
                with db:
                    db.execute(
                        "UPDATE portals SET visited_at=? WHERE id=?",
                        (stamp(), entry["id"]),
                    )
                if entry["center_on_waypoint"]:
                    x, y, z, source = wp[0] + 0.5, wp[1], wp[2] + 0.5, "waypoint"
                else:
                    x, y, z, source = portal_center(wp, ledger.get(wp))
                reuse_coverage = (x, z) == (
                    entry["scan_center_x"],
                    entry["scan_center_z"],
                )
                scanned = set()
                if reuse_coverage:
                    scanned = {
                        tuple(row)
                        for row in db.execute(
                            """SELECT chunk_x,chunk_z FROM portal_scan_chunks
                               WHERE portal_id=? AND scanned_at IS NOT NULL""",
                            (entry["id"],),
                        )
                    }
                radius = entry["radius_blocks"]
                if radius > 48:
                    expected, loaded = scan_wide_area(db, entry, (x, y, z), source, scanned, reuse_coverage, feedback)
                else:
                    expected, loaded, discovered, depth = scan_area((x, z), radius, scanned, dimension)
                    record_scan(db, entry, (x, y, z), source, depth, expected, loaded, discovered, reuse_coverage)
                    print(
                        f"  Found {len(discovered)} storage blocks in {len(loaded) - len(scanned)} new chunks",
                        flush=True,
                    )
                    read_inventories(db, entry, feedback, wp)
                finish_portal(db, entry, expected, loaded)
            except Exception as exc:
                print(f"  {name} needs follow-up: {exc}", flush=True)
                with db:
                    db.execute(
                        "UPDATE portals SET scan_status='partial',detail=? WHERE id=?",
                        (str(exc)[:800], entry["id"]),
                    )
        with db:
            db.execute(
                "INSERT OR REPLACE INTO metadata(key,value) VALUES('last_attempt_finished_at',?)",
                (stamp(),),
            )
    finally:
        feedback.close()
        returned = restore(initial)
        print(
            "Restored starting position",
            returned["dim"],
            returned["blockPos"],
            flush=True,
        )
        with db:
            db.execute(
                "INSERT OR REPLACE INTO metadata(key,value) VALUES('player_restored_at',?)",
                (stamp(),),
            )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bridge-config", type=Path, required=True)
    parser.add_argument(
        "--waypoints", type=Path, required=True, help="Markdown waypoint table"
    )
    parser.add_argument(
        "--database", type=Path, required=True, help="Output SQLite database"
    )
    parser.add_argument(
        "--radius",
        type=int,
        default=48,
        help="Horizontal scan radius in blocks (default 48)",
    )
    parser.add_argument(
        "--portal-radius", action="append", default=[], metavar="WAYPOINT=BLOCKS",
        help="Override the radius for one waypoint. May be repeated.",
    )
    parser.add_argument(
        "--resume",
        action="store_true",
        help="Resume pending coverage and reads in an existing database",
    )
    parser.add_argument(
        "--portal-ledger",
        type=Path,
        help="Optional JSONL of previously verified portal frames",
    )
    args = parser.parse_args()
    if args.radius < 1:
        parser.error("--radius must be positive")
    try:
        radius_overrides = {}
        for override in args.portal_radius:
            name, separator, value = override.rpartition("=")
            if not separator or not name or not value.isdecimal() or int(value) < 1:
                raise ValueError(f"Invalid --portal-radius {override!r}. Use WAYPOINT=BLOCKS with a positive radius.")
            if name in radius_overrides:
                raise ValueError(f"Duplicate radius override for {name}")
            radius_overrides[name] = int(value)
        ledger = portal_info_from_ledger(args.portal_ledger)
        configure(args.bridge_config)
        with closing(
            init_db(args.database, args.radius, args.resume, args.waypoints, radius_overrides)
        ) as db:
            try:
                portals = db.execute(
                    "SELECT * FROM portals WHERE scan_status<>'complete' ORDER BY id"
                ).fetchall()
                if portals:
                    run_scan(db, portals, ledger)
                remaining = db.execute(
                    "SELECT COUNT(*) FROM portals WHERE scan_status<>'complete'"
                ).fetchone()[0]
            finally:
                db.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        if remaining:
            parser.exit(
                1,
                f"{remaining} portals still need coverage or inventory reads. Continue with --resume.\n",
            )
    except (OSError, KeyError, RuntimeError, ValueError, sqlite3.Error) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
