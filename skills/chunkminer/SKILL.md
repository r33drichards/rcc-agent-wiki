---
name: chunkminer
description: "Plan bounded quarry loads with Picat and validate their local target coordinates for a CC:Tweaked turtle. Diagnose stalled Picat queries and interrupted load cursors."
---

# Chunk quarry planning

The public edition contains the Picat planner and a validating Lua adapter. No site addresses, operational notification destinations, automatic mining or server settings are included. A target list still needs a separate, site-specific movement and protection plan. Never apply a mine-to-bedrock pattern to a void island or a built foundation.

## Define a safe prism

Measure the approved boundary, exclusion volumes, travel space, storage and return dock before planning. Fix the reference top for the **whole** job. Rediscovering it on a partially mined surface shifts every remaining target. Express the origin at minimum X, maximum Z. Each column runs toward −Z or +Z in turn, stepping toward +X as columns finish. The first target is one block below top, and the bottom layer is inclusive.

The adapter accepts `[x, top, z, width, depth, bottom, limit]`. Width and depth are each 1–16. The limit is a number of targets for one planning call, between 1 and 1,024. Derive a conservative limit from the actual inventory, number of distinct drops and storage space. Reserve supplies and return fuel separately. A raw slot count times 64 is only an upper bound.

## Reproduce the planner

Run `picat quarry.pi` locally. Its invented 2 × 3 × 2 fixture covers 12 targets in groups of five, five and two. A final cursor of 12 returns no work. The expected last line begins with PASS. This example uses no game.

[quarry.lua](quarry.lua) exports `plan(adapter, program, cfg, cursor)`. On a compatible, authorized Picat-CC runtime the adapter is the existing Picat API and program is the reviewed text of [quarry.pi](quarry.pi). The module validates shape, count, coordinate ordering, bounds and the final dump marker. It returns the plan and a proposed next cursor. The old controller used a different parameter schema. Use a separate test fixture before any migration.

Run `lua test_plan.lua` with Lua 5.2 or newer in this folder to exercise the adapter independently. Synthetic replies cover a partial last load, a completed cursor, a bad coordinate, an incorrect cursor, a missing deposit marker and a planner timeout.

## Keep queries and recovery bounded

The order is forced by arithmetic. Avoid a combinatorial search or writing a complete world-sized file. Plan a single load, then verify the result before doing anything else. On a busy, saturated, failed or timed-out query, preserve the cursor. Check for an outstanding job before retrying with a smaller limit. Never assume the planner exists on a different server.

Persist the immutable prism, configuration revision, confirmed cursor, measured pose, cargo and last action. Validate actual route cells and supports, exclude chests, utilities and other jobs, and stop for liquids or unknowns. Deposit to a verified container and compare inventory deltas **before** committing the next cursor. Interrupted jobs require reconciliation of partially completed targets, fuel and delivered cargo. Do not replay the whole load.
