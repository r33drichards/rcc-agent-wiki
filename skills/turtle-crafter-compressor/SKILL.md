---
name: turtle-crafter-compressor
description: "Design and verify a stationary CC:Tweaked crafting turtle that compacts identical ingredients into blocks. Includes a bounded melon-slice recipe and inventory conservation checks."
---

# Stationary crafting turtle

The reference job uses an ordinary input chest above an empty turtle with a crafting upgrade, and an ordinary output chest below. Reserve both chests exclusively for this job. Require plain melon slices above and space for the expected blocks below. Do not mix with construction feeds, hoppers or other writers.

[compressor.lua](compressor.lua) exports one bounded `run(limit)`. Loading the module is inert. The limit is an integer from 1 to 64 finished blocks. The example reads at most nine source stacks or partial stacks, so an arbitrarily fragmented source can require another reviewed batch. It does not install startup jobs.

## Mechanics

- Use slots 1, 2, 3, 5, 6, 7, 9, 10 and 11 as the 3 × 3 recipe within a 4 × 4 turtle inventory. Keep all other slots empty for recipe validation.
- For N admitted slices, aim for `k = floor(N/9)` in every grid cell. Move only excess above k into deficient slots. Return remaining slices to the input. Inspect the actual slot deltas.
- `turtle.craft(0)` validates the recipe in the target runtime. Validate support in your simulator. Then craft the requested count once. Verify the output item and count before depositing.
- Recheck source, buffer and output. Every finished melon represents nine slices. For an input of 23 slices, with a large enough limit, expect two melon blocks, five slices returned and an empty turtle.

## Exercise

In a simulated station, load `local c = require("compressor")` and call `local produced, returned = c.run(16)`. Test zero, eight, nine, split stacks, 23 slices, a full grid, mixed items, a missing chest and a blocked output. Repeat with no simulator-only global visible to the controller.

A failure can leave ingredients or output in the turtle. Stop and reconcile all three inventories before restarting. The module relies on the physical station remaining stable and has no persistent recovery journal. A live deployment needs the operator's verified layout, a bounded job and a recovery plan.

## Offline fixture

Run `lua test_compressor.lua /path/to/sim/engine.lua` from this folder using desktop Lua 5.2 and the trusted CraftOS fake-world engine with `install(world)` and inventory support. The engine is an external prerequisite. The test refuses an existing turtle environment. It exercises the module inside the simulator without a game session.
