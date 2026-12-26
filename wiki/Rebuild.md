# Reconstruct Verona from a blank working directory

[Home](../README.md) · [Status](Status.md) · [Build](Construction.md) · [Systems](Systems.md) · [Rebuild](Rebuild.md) · [Survey](Reconcile.md) · [Skills](Skills.md)

The public files reproduce the approved plan, the recorded progress and the next dispatch calculations without the original machine. They intentionally cannot authenticate to the world. The operator can obtain fresh private observations from the owner's devices if the owner later authorizes a return. Keep those observations out of public Git.

## Design source and interpretation

Use Palladio's [Book II, chapter III, Plate VII](https://www.c82.net/architecture/book2#Chapter%20III-7), [the plan and elevation](https://www.c82.net/images/architecture/plates/large/book2-plate7.jpg) and [Book I, chapter XXVIII](https://www.c82.net/architecture/book1#Chapter%20XXVIII) for the open stair. Select the Della Torre house in Verona. Plate 50 belongs to the separate Nether project.

The approved adaptation is 71 × 33 at the main walls. Keep two five-bay wings around a central pediment, projecting corners, a four-column hall, four recessed niches, raised side entries, open galleries, two flights around a central well and two smaller south stairs. Mud panels, pale End stone masonry, cobble, mangrove timber roofs and bamboo floors use the resources chosen by the owner. Leave the two 6 × 6 courts open to the sky. The current procedural model settles individual block decisions where a drawing permits alternatives.

### Coordinate frame

All triples use **X, Y, Z**. East is +X. Up is +Y. The main facade faces south (+Z). The private origin is the center survey marker. Lower floor blocks sit at −1, feet at 0. Upper floor blocks sit at +9, feet at +10. The working rectangle is X −37…37, Z −18…18. The equipment row at +18 is outside the schematic.

If the origin file is gone, use the owner's saved Verona landing only after return is authorized and all work is accounted for. The recorded exact landing was locally (−8.5, 0, −4.5). For that unchanged landing, the candidate origin is the componentwise floor of the measured world XYZ plus (9, 0, 5). Never infer it from a player who has walked away. Independently measure all three north-facing docks, the ladder column locations, levels and claim. Each known fixture must yield the same origin by subtracting its local triple from its world triple. Any disagreement invalidates the transform. Use `world = origin + local` and keep the origin private.

### Deterministic rebuild

1. In the [verona folder](../verona/), run `python3 -B rebuild.py`. Use a normal interpreter with no `-O`. The core uses the Python standard library. It reads sibling files and writes only to a new `out/` directory. Do not combine outputs from different revisions.
2. `villa.py` reconstructs foundations from 37 rows of relative depth samples, with 75 columns from west to east per row. It models floors, walls, stairs, openings, lamps and roofs. The tests check two court envelopes, lighting and walking access to 52 stops. The terrain data covers the building footprint only.
3. `routing.py` assigns targets to the three docks and makes round trips. `verify_routes.py` decodes every move and placement, checks the plan, return paths, pads and reserved workspaces. `millplan.py` expands actual per-ticket recipes. `loads.py` packs them in physical slot order. Rounding each recipe per ticket is essential.
4. `checkpoint.json` holds the dated count, latest fully checked tickets, dock fuel, sparse raw-chest observations, special floor cells, remaining slab approaches and reference digests. `rebuild.py` reconstructs matched indices from completed tickets, compares the resulting digest to the original survey, checks the ordered inputs and six route files byte-for-byte, and recalculates the gaps. It also tests the three next paths for overlap. A changed digest requires investigation before using any of the output.
5. `viewer.py` generates an interactive, self-contained local HTML plan. Historical marks stay separate from future surveys. `reconcile.py` reads new measurements only when invoked. Neither script changes the world.

### Output key

| Files in out/ | Meaning |
| --- | --- |
| `Verona.html`, `Layers.csv` | Visual explorer and full block table, including manual pads and native floor. “Ladder” marks a modeled pad that must be omitted. |
| `placement.json`, `verified-indices.json` | Routed rows as [x,y,z,block,required properties] and the sorted zero-based matched indices |
| `pads.json`, `keepers.json`, `survey.json`, `lighting.json` | Manual model positions, protected heights, route terrain and simulated building lighting |
| `routes/`, `mill/` | Per-lane **data** and machine-readable manifests. The six Lua data files require their matching on-device interpreters. Never execute them as installers. |
| `loads.json`, `Load order.csv` | Full raw feeds, per-ticket order and original command templates. Preserve the recorded order. |
| `remaining.json`, `To fill.csv`, `Movement.csv` | Historical gaps, exact missing slot increments and corrected movement projections |
| `west-preflight.csv`, `mid-preflight.csv`, `east-preflight.csv`, `Side clearance.csv` | Required observations for the next loads and the two access cells for each remaining side placement |
| Files beginning with `Nominal`, plus `Shift fuel.csv` | Original planning numbers before side placements and observed fuel. Use Movement.csv for operations. |

For an optional Java 1.21.1 Litematica overlay, enter the verona folder of a fresh checkout and use a virtual environment.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install nbtlib==2.0.4
.venv/bin/python -B rebuild.py --litematic
```

Place the **overlay** origin at local (−37,−5,−17), ending at (37,24,17). Size is 75 × 30 × 35, or 78,750 cells. The model contains 18,758 non-air blocks and 36 states including air. Machinery and the final service edits have their own instructions. Do not paste the entire model over the live base.

## Recover operating context privately

On the original machine, start at `~/outputs/RCC/End-Dirt/work/`. Read files first. Live helper imports and older scripts can have side effects. Work in a separate copy for analysis. If files are missing, use the public reproduction above and the owner's actual labelled computers and journals. Do not guess labels, copy pairing data into chat or treat this public page as proof of access.

| Owner-side source relative to work/ | Role |
| --- | --- |
| `../Verona.md`, `verona/README.md`, `verona/Verona.html`, `report/Verona-status.html` | Original field notes, drawing book and survey. Some notes predate West 6. Use timestamps. |
| `site.json`, `observed.json`, `loaded-{lane}-{load}.json`, `*.id`, `report/stations.json` | Private transform, actual device mappings, measured matches, issues and previous chest contents |
| `observation.py`, `checkpoint.py`, `report/service.py`, `report/README.md` | Measurement, ticket confirmation, service receipts and board input format. Back up evidence before any refresh. |
| `shift/README.md`, `shift/mill.lua`, `repairslab/mason.lua`, `repairslab/README.md` | Mill and patched builder with the original slab repair. Controller reference digests are in the public checkpoint. Do not downgrade to the early shift mason. |
| `freshcrew.py`, `dispatch2.py`, `cargo3.py`, `servicefield.py` | Review predispatch tests, checks, dock requirements and the mill-first sequence. Match all jobs to the installed aliases. |
| `supplyfour.py`, `stockroutes/`, `trip3.py` | Prepared supply ideas. The two-stop run was unverified, assumed daylight, a fixed start at the End depot, 21 empty slots, slot index 4 free and the pocket at index 13. Replan for actual boxes and retained slots. |
| `servicelift/`, `rigging/`, `quarry/`, `lava/`, `renewable/`, `gardenmove/`, `grow/`, `foundry/` | Device instructions, transfer checks, production and recovery procedures |
| `network/`, `buildnet/`, `crab/` | Private desk and phone configuration, job tables and five-member CrabCraft implementation |
| `farcheck/`, `rimmap/`, `rimtravel/`, `rimwalk/`, `rimlight/`, `ledges/`, `undercroft/`, `interiorlight/` | Island survey, lookout and dock checks, movement plans, caveats and lighting orders |

Use the existing ReconnectedCC Fabric 1.21.1 profile with the owner's local bridge only on a future authorized return. Read `~/mca-rcc-1.21.1/README.md` and the existing `minecraft-fabric-mod-bridge` and `minecraft-portal-inventory` skills first. Do not launch a second client or take over active manual control. The old watch temporarily disabled pause-on-focus-loss, and the restoration was unconfirmed after timeout. Check that guard before action. Stop for manual control or players within 32 blocks. Keep the spare water safe. The earlier hotbar slot index was 8. Use Jev flight with the chestplate only if necessary and authorized, with a measured landing and exit plan. Respect server rules.

The older inventory database under `~/rcc-inventory-superset/survey-runs/` can locate candidate supplies via `inventory_locations` and `containers`. Use read-only access. Recount onsite. Keep the older store, gift exchange, tree and mud harvesters, timer, flight courses and Nether villa separate. Do not repurpose their machines, gift boxes, customer data, budgets or pairing material.

### If only this repository is available

Rebuild the files and identify the owner's claimed site from its home and labeled stations. Recover device roles from each physical dock, display and local ID, comparing to the paired desk and pocket. Read existing status and journals without changing them. Survey all needed blocks in local coordinates and record inventories with explicit slot numbers. Reconcile as described in [Reconcile](Reconcile.md). If a controller or private configuration is missing, recover it from the owner's backup or a known-good matching device first. The public route files alone cannot replace the live controllers. Preserve a private, timestamped copy of every new observation and decision.

[Home](../README.md) · [Status](Status.md) · [Build](Construction.md) · [Systems](Systems.md) · [Rebuild](Rebuild.md) · [Survey](Reconcile.md) · [Skills](Skills.md)
