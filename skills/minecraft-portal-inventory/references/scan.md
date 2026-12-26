# Administrator surveys on compatible Java worlds

The following examples are synthetic. Do not run movement or server commands while offline, or on an unapproved profile. Set all coordinates from your own authorized waypoint file.

## Start from verified waypoints

Use the Minecraft Java client already connected to the intended world and a local Fabric Lua bridge config from that profile. The bridge must expose `player.state`, `debug.eval`, `chat.recent`, and `/events`. The Lua scans use Minecraft's Mojang class names. The player needs server permission for `/tp` and `/data get block` and English command feedback. Stand on a safe block before starting and leave the client controls available for the scan.

Supply a Markdown table with unique names and integer coordinates in X, Y, Z order. Use a walkable Overworld arrival point beside each frame.

| Waypoint | Nether X, Y, Z | Overworld X, Y, Z |
| --- | --- | --- |
| `north-portal` | `12, 65, 8` | `96, 72, 67` |
| `orchard` | — | `167, 70, -20` |

A two-column table with `Waypoint` and `Overworld X, Y, Z` also works. Nether coordinates are optional metadata.

For an End base or another location centered on a base instead of a Nether portal, add a separate table with safe coordinates in that dimension. The scanner checks the dimension and position after every teleport.

| Waypoint | Dimension | Coordinates |
| --- | --- | --- |
| `stronghold-storage` | `minecraft:overworld` | `-47, 22, 67` |
| `end-storage` | `minecraft:the_end` | `94, 61, -10` |

Preserve each recorded radius. In the legacy database the overworld coordinate fields store the arrival in the row’s actual dimension. For base rows the center is the waypoint itself.

When a portal discovery pass wrote a JSONL ledger, pass it with `--portal-ledger`. Each relevant line records a known frame block and its corresponding Overworld entrance.

```json
{"tag":"overworld_waypoint","state":{"entrance":{"position":[96,72,67]},"actual_frame":[97,72,67]}}
```

## Capture and link

Use Python 3.10 or newer. Set `SKILL_DIR`, `BRIDGE_CONFIG`, `WAYPOINTS`, and `DATABASE` to the local paths. The bridge config contains the loopback port and optional token. Keep it with the Minecraft profile.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r "$SKILL_DIR/scripts/requirements.txt"
python "$SKILL_DIR/scripts/mc_bridge.py" --bridge-config "$BRIDGE_CONFIG"

python "$SKILL_DIR/scripts/scan_inventory.py" \
  --bridge-config "$BRIDGE_CONFIG" --waypoints "$WAYPOINTS" \
  --database "$DATABASE" --radius 48

python "$SKILL_DIR/scripts/complete_chest_pairs.py" \
  --bridge-config "$BRIDGE_CONFIG" --database "$DATABASE"
```

The scanner centers the horizontal circle on the observed Nether portal blocks. It records `center_source='waypoint'` for base rows or when no frame is visible near the arrival. It scans every loaded section through the full build height for regular chests, trapped chests, and placed shulker boxes of any color. Placed shulkers are single 27-slot containers. The SQLite tables retain their existing `chests` and `chest_items` names. Each required chunk gets an entry in `portal_scan_chunks`, with a timestamp when scanned. The scanner tries safe nearby stops for remaining chunks. Run one scan at a time on the client because visits and server feedback share the same player.

Pass `--portal-radius WAYPOINT=BLOCKS` to override the default radius for one waypoint. This option can be repeated. For larger areas the scanner follows safe stops and reads inventories while their chunks are loaded. It saves coverage and inventories after each stop.

If work is incomplete, the scanner preserves the SQLite database and exits with a failing status. Repeat the same command with `--resume`, keeping the world, waypoint names, dimensions, coordinates, and radii the same. Completed portals are skipped, and resume retains coverage from the same scan center. Use a fresh output path for a new inventory snapshot. The commands verify return to the original position after any visits.

Inventory snapshots retain server SNBT and status. `stocked` and `empty` come from server inventory data. `loot_pending` records an ungenerated loot table. `unreadable` keeps the error and any returned data for follow-up. The scan reads block data without opening loot chests.

The pairing command checks reciprocal orientation and stores each block's coordinates and slots. With its default scope, it verifies a double chest's companion even if the companion is just outside a portal's radius. It tries nearby safe stops when a companion's chunk is outside the portal's loaded area. A block with a verified absence of a reciprocal companion appears on its own. `portal_chests` holds in-radius blocks, and `portal_full_chest_inventory` exposes both halves with an explicit `within_radius` flag and integer `container_id`. Run with `--inside-only` on a scan database without saved outside companions to keep the exact radius in the report. Unresolved companions, such as an unloaded location or failed inventory read, cause the command to exit with a failing status. Repeat the same command to retry.

## Verify the snapshot

```sh
sqlite3 -readonly "$DATABASE" <<'SQL'
PRAGMA integrity_check;
PRAGMA foreign_key_check;
SELECT value FROM metadata WHERE key='chest_pair_check';
SELECT waypoint, scan_status, expected_chunks, scanned_chunks,
       chest_blocks, inventories_read, unopened_loot_chests, occupied_slots
FROM portal_summary
ORDER BY waypoint;
SELECT inventory_status, COUNT(*) FROM chests GROUP BY inventory_status;
SELECT COUNT(*) FROM portal_chests pc JOIN portals p ON p.id = pc.portal_id
WHERE pc.horizontal_distance_blocks > p.radius_blocks;
SELECT name, type FROM pragma_table_info('portal_full_chest_inventory')
WHERE name = 'container_id';
SQL
```

The public edition records the companion check as 'full' or 'inside_only' only on success. A previous view can still exist after a failed or interrupted pass. The snapshot builder rejects missing, pending or incomplete receipts, gaps in chunk coverage and unresolved inventory records. Report inside-only scope explicitly. An older database needs a new verified pairing pass before staging in this template. Do not manufacture a receipt. Keep historical snapshots read-only and perform any new survey on a copy.

For a full snapshot, expect `ok` from the integrity check, no foreign-key rows, all portals complete with matching chunk counts, zero out-of-radius portal links, and an integer `container_id` column. Review any waypoint-center fallbacks and unopened loot counts before reporting coverage. Report the number of portals, covered chunks, chest blocks, and captured inventory slots.
