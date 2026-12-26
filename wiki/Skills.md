# Skill library

[Home](../README.md) · [Last verified state](Status.md) · [Construction](Construction.md) · [Systems](Systems.md) · [Rebuild](Rebuild.md) · [Survey checks](Reconcile.md)

Start with the project pages above. Use the two primary skills for bridge and inventory context. Pick additional guides only for the operation at hand. Each link below opens an independent `SKILL.md`. Keep its containing folder intact when copying it into a compatible skill library.

These are 20 portable editions assembled from the owner's Minecraft, ComputerCraft and local agent libraries. Some originally targeted other worlds, clients or simulators. The descriptions below distinguish those cases. Personal locations, remote job endpoints, pairing data, production settings and automatically running programs are excluded.

## Primary skills for Verona

| Skill | Use it for | Important boundary |
| --- | --- | --- |
| [minecraft-fabric-mod-bridge](../skills/minecraft-fabric-mod-bridge/SKILL.md) | Identify a Fabric profile, diagnose mappings, thread boundaries and local bridge replies | A runtime port belongs to one authorized session. A missing file during disconnection is expected. |
| [minecraft-portal-inventory](../skills/minecraft-portal-inventory/SKILL.md) | Review survey coverage, chest pairs, SQLite snapshots and dashboard handoff | The bundled administrator scanner assumes teleport and block-data commands. On RCC use the owner's permitted survey workflow. The template is for Datasette. The managed Superset service is separate. |

## ComputerCraft development and messages

| Skill | Use it for |
| --- | --- |
| [cc-tweaked](../skills/cc-tweaked/SKILL.md) | Lua API notes for turtles, peripherals, monitors, Rednet, inventory, event handling and storage |
| [craftos-sim](../skills/craftos-sim/SKILL.md) | Test fixtures for GPS hosts, simulated modems, turtle routes and state assertions |
| [bookrun](../skills/bookrun/SKILL.md) | Explain why ordinary book pages may be unavailable to Lua and choose an input channel and receipt protocol |
| [poll-ccraft-lua](../skills/poll-ccraft-lua/SKILL.md) | Compare staged Lua revisions, reject stale replies and preserve ongoing jobs. This edition never runs downloaded programs. |

## Turtle work and planning

| Skill | Use it for |
| --- | --- |
| [turtle-farm-harvester](../skills/turtle-farm-harvester/SKILL.md) | Simulate a bounded rectangular sweep over melons. Follow the [west court procedure](Systems.md) for the spruce and moss bed. |
| [turtle-crafter-compressor](../skills/turtle-crafter-compressor/SKILL.md) | Arrange a 3 × 3 recipe in 16 slots, reserve output, check leftovers and conserve inputs |
| [turtle-sorter](../skills/turtle-sorter/SKILL.md) | Plan sorting inside ordinary storage. Exclude ordered mill feeds, service and gift containers. |
| [chunkminer](../skills/chunkminer/SKILL.md) | Generate and validate a finite quarry target list. The public adapter contains no dig, travel or deploy routine. |
| [picat](../skills/picat/SKILL.md) | Run the constraint-packing example and understand the fixed-order quarry planner |

## Player and station procedures

The following guides adapt older client procedures. Verify installed capabilities, coordinates, allowed actions and the actual operator's preferences before applying them. Never treat their example numbers as field measurements.

| Skill | Use it for |
| --- | --- |
| [rpc-conventions](../skills/rpc-conventions/SKILL.md) | Check nested errors, generation ownership and delayed responses |
| [calibrated-walking](../skills/calibrated-walking/SKILL.md) | Plan a supported corridor approach and check stopping distance, drift and manual takeover |
| [chest-and-crafting](../skills/chest-and-crafting/SKILL.md) | Verify menu indices, exact deposits, hotbar swaps and crafting results |
| [pickaxe-lifecycle](../skills/pickaxe-lifecycle/SKILL.md) | Reserve tools, compare wear and budget crafting inputs |
| [lighting-gate](../skills/lighting-gate/SKILL.md) | Plan torch stock and check a three-dimensional lighting survey for gaps |
| [lava-and-water](../skills/lava-and-water/SKILL.md) | Verify floor support, fluid boundaries, service openings and return routes |
| [strip-mine-pattern](../skills/strip-mine-pattern/SKILL.md) | Plan a finite player branch mine with a return path and lighting budget |
| [eating-kelp](../skills/eating-kelp/SKILL.md) | Diagnose sustained use, client focus and food consumption |
| [building-command-highways](../skills/building-command-highways/SKILL.md) | Calculate an offline segment for a separate command-enabled world. The planner sends no commands. |

## How to use this library

An agent can read an individual folder directly. For installation, use a fresh destination so an older local skill, configuration or customized script is never silently replaced. A clone of this repository does not register skills, connect to a server or pair devices.

The [project systems guide](Systems.md) covers the existing five-node CrabCraft rack, desk and phone. The [rebuild guide](Rebuild.md) identifies private project paths for the controller programs and Jev movement context. Those are installation-specific resources. The [design references](Rebuild.md) point to the source plate and stair discussion used for this villa.

## Recheck locally

From the repository root, run `python3 -B check_wiki.py` with Python 3.11 or newer. It checks local links, skill names, file structure, the full offline Verona rebuild and bundled standard-library tests in temporary storage. It never talks to Minecraft.

| Additional check | Requirements and command |
| --- | --- |
| Inventory and dashboard fixtures | In `skills/minecraft-portal-inventory` install `scripts/requirements.txt` in a virtual environment. Run `python3 -B scripts/test_offline.py`. All locations are invented. |
| Lua staging | Run `lua test_stage.lua` in `skills/poll-ccraft-lua` using Lua 5.2+. |
| Farm and compressor | Use [test_harvest.lua](../skills/turtle-farm-harvester/test_harvest.lua) and [test_compressor.lua](../skills/turtle-crafter-compressor/test_compressor.lua) with a trusted local CraftOS fake-world engine. The engine is an external dependency. |
| Picat | Use Picat 3.9 to run `picat skills/chunkminer/quarry.pi` and `picat skills/picat/loads.pi`. Both have a finite demonstration and a final PASS message. Test the adapter with Lua 5.2 and [test_plan.lua](../skills/chunkminer/test_plan.lua). |

Passing fixtures demonstrate model behavior. A future operator still needs measured in-game postconditions.
