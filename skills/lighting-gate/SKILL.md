---
name: lighting-gate
description: "Budget torches for Minecraft mining and assess measured spawn-proofing coverage on paths, roofs, ledges and End islands. Treat unobserved cells separately from measured light."
---

# Verify lighting before extending a route

Separate the supply decision for an excavation from the final area audit. A torch count measures inputs. Coverage requires readings at the spawnable surface and in the air above it.

## Excavation budget

For each independent corridor run of length L, start with `ceil(L / 6)` torches plus extras at junctions and a reserve for the return. This is an initial estimate for the six-column pattern. Actual corners, floor geometry and obstructions govern placement. Count usable light sources in hand before opening the next column. If the required stock is exhausted, stop excavation and return on the lit path.

Place each torch against a supported face behind the builder. Check the observed standing or wall torch, inventory delta and resulting light. A failed use may leave a dark spot and an unchanged count. Do not clear a lamp for new work until its replacement is ready.

For standard recipes, `ceil(missing / 4)` batches need that many sticks and coal or charcoal. Reserve separate stock for machine recipes and motion. If torches and tools share a last stack of sticks, secure the safe return first.

## Area audit

1. Record a timestamp and dimension. Work in a site-local grid. Start from a known connected surface, grow by four-neighbor adjacency and track all unread frontier columns.
2. Include every exposed floor with sufficient spawn clearance. Multiple surfaces can share X and Z. Inspect ledges, undersides, enclosed stairs, caves and roofs as separate heights. Distinguish blocked, unsuitable, lit, dark and **unknown**.
3. Use measured block light for the intended dimension and mob rules. For the Verona project the design target is at least two at checked walkable air cells. The threshold is project-specific. Keep skylight separate.
4. Choose reachable supported light positions. Check clearance and safe return fuel for a placing turtle. Re-read the intended cells after each bounded pass. Prevent an active builder and lighting turtle from sharing a route.
5. Recheck after roofs, walls and service covers change the geometry. Report eligible, measured, below-target and unknown cells, plus isolated areas excluded from this survey. Never claim whole-island coverage while the boundary or lower levels remain unobserved.
