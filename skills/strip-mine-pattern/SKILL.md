---
name: strip-mine-pattern
description: "Design a bounded, lit, two-block-high branch mine for a Minecraft player with explicit return, durability and storage checks. Use for authorized subsurface excavation in a surveyed area."
---

# Branch mine layout

Use a finite approved footprint and fixed Y in a surveyed area. The pattern is for a player mining a corridor. An End-island structural quarry needs its own clearance and support study. Keep out of foundations, service shafts, claims belonging to others and any area with unknown lower support.

## Plan in local coordinates

Choose a safe station as the origin. Let the main corridor run along +Z. An example has branch junctions at `Z = 3k` for positive integers k. Odd k goes east, even k west. Limit each branch to the shorter of 14 columns and the approved distance to its boundary. Record waypoints and a clear route back to the last safe junction.

With a 12-column main run and four complete 14-column branches, the maximum is `12 + 4 × 14 = 68` new walking columns, or 136 corridor blocks before ore, holes or preexisting air. Budget torches separately along each run, including junctions, and leave free slots and tool reserve for a return.

## One column at a time

1. Require a usable held pick, light reserve, food, health, room for drops and permission for this column. Check feet, head, ceiling and the supporting block below the next step. Stop for fluids, gravity blocks, open void or unavailable observations.
2. At a safe stance clear the permitted lower obstruction and then the upper one. Verify each change and recheck the floor. Keep the supporting block under the player intact.
3. Confirm both cells are passable before entering. Record the new pose and return waypoint. Inspect only material exposed by the excavation. Constrain side trips to reachable drops and the permitted footprint. Preserve the return floor.
4. Add verified lighting at the planned spacing, then measure shadows and corners. Collect reachable drops. Log any left behind.
5. Return to the junction after each branch. Stop early on reduced health, low tool or light reserve, hostile activity, an occupied tunnel, a changed floor or a nearly full inventory. The older 32-used-slot threshold was a planning example.

At the station compare the branch journal with surveyed openings and inventory deltas. A safe finish has a walkable return corridor, lit junctions, no fluid leaks and a known next uncut column.
