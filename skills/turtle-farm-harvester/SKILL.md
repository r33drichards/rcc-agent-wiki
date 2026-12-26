---
name: turtle-farm-harvester
description: "Plan and simulate a finite CC:Tweaked mining-turtle sweep over a rectangular farm. Includes a melon-only example, dock checks, route fuel and safe failure cases."
---

# Farm harvester

Use a rectangle in the turtle's local frame. The reference module is for **melons only**. A podzol bed, mixed mangrove stand or bamboo room needs its own target rules and replenishment checks. Keep the actual Verona garden program, journals and service geometry intact.

## Define the fixture

Place an empty mining turtle above the northwest corner, facing south. X increases east, Z south. Place an ordinary output chest directly above the dock. Keep every movement cell clear and the entire path loaded. Verify the initial pose independently. GPS identifies position only if a working fix is available and does not supply heading. Use a measured heading or a journal that agrees with the physical device.

[harvester.lua](harvester.lua) returns a module. In the simulator, call `local harvested, moves = require("harvester").run(3, 4)`. This example visits 12 crop cells, uses 16 movements and returns to the initial corner facing south. The module starts no loop on load. The caller supplies a positive integer width and depth, up to 256 cells total.

## Verify the design

1. Move south in the first column, east one, north in the next. Continue alternating. Travel home along the cleared path. Total movements are `width × depth − 1 + width − 1` plus `depth − 1` when width is odd. The module requires eight extra fuel units. Account separately for recovery and resupply.
2. Inspect downward before digging. Keep stems, substrate, water, lanterns and all unrecognized blocks. Verify a successful cut. Never dig a travel obstruction.
3. Budget payload slots using worst plausible yield and stack limits. Use smaller beds when a pass cannot fit. A full turtle or output box stops the reference program. A returned harvest count counts cut blocks, which can differ from the number of drops.
4. Check harvested cells, protected neighbors, delivered totals, final XYZ, heading and remaining fuel. Run again on an unchanged empty bed and expect zero new harvests. Test both odd and even widths and a single-cell case.
5. Inject low fuel, a blocked travel cell and a full output. Assert a finite stop, with recoverable cargo. Repeat with `sim` hidden from the controller. Use only ordinary turtle APIs for the production path.

This example keeps pose in memory. On a stop or reboot, measure actual position, heading, inventory and remaining cells before moving. A deployed multiple-trip farm also needs a persistent phase journal. Keep the finite example separate from a running station.

## Offline fixture

Run `lua test_harvest.lua /path/to/sim/engine.lua` from this folder using desktop Lua 5.2 and the trusted CraftOS fake-world engine with `install(world)` and inventory support. The engine is an external prerequisite. The test refuses an existing turtle environment. It exercises the module inside the simulator without a game session.
