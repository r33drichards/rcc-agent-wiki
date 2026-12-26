---
name: craftos-sim
description: "Create reproducible CraftOS and CC:Tweaked simulation fixtures for GPS, multiple computers, Rednet messaging, turtle routes and world postconditions without joining Minecraft."
---

# CraftOS simulation

Use an isolated simulator with synthetic coordinates and fake inventories. Avoid loading a real player's startup directory or credentials. This package includes a small simulation specification. The simulator itself is an external prerequisite.

## Select the available runner

Earlier environments exposed either a `run_simulation` connector or an embedded `craftos(spec)` JavaScript helper. Discover which is present and read its schema. The helper may exist only after the local runtime's trusted bootstrap has been loaded in the same JS invocation. Capture and return the result object explicitly. A plain Lua interpreter needs mock peripherals and a mock turtle. It cannot supply a CraftOS world by itself.

In either compatible adapter, pass the object from [smoke.json](smoke.json) to run a single forward step in an empty world. The expected final pose is (0,1,1) facing south with fuel 15. Check the returned node's output for the assertions and a passing summary. If the installed runner lacks `world_lua` or automatic tests, move the assertions into the local harness and return an explicit success value. Report which checks actually ran.

## Fixture language

- Bound the whole case with `timeout_ms` and give each node a unique label and Lua `program`. A node with `collect: true` must finish or use the runner's completion signal. A timed-out or missing node is incomplete.
- Use `world` for JSON data such as `start`, named blocks keyed by X,Y,Z, chest contents, unbreakable blocks and fuel. Use `world_lua` for trusted local generators and postconditions. It takes precedence over `world` on the original runner. Avoid sending untrusted programs to an evaluator.
- A modem's simulated position and the turtle's world pose can be independent. Configure a wireless modem in each node with the runner's isolated network ID. On the original host this was `periphemu.create("top","modem",NET,true)`. Keep these simulator helpers outside the production controller.
- For GPS use four noncoplanar hosts, for example (0,0,0), (20,0,0), (0,20,0) and (0,0,20). Wait until hosts are ready. Move the modem position if required by the adapter and compare the fix with the known position. A missing fix must stop any absolute movement.
- `emit` collects results, `done` signals completion and `sim` exposes the simulated state in supported runners. A world-level `test(sim)` can inspect postconditions even if the controller never emits output.

## Tests that catch field failures

Run the same controller in both a simulated world and a test environment where the controller cannot see `sim`. Supply measured facing and GPS through the ordinary API for that second case. Assert final location, orientation, movement charge, source inventory, destination inventory, unmodified neighboring cells and a finite exit.

| Fixture | Expected result |
| --- | --- |
| Empty path and exact reserve | Full round trip with expected remaining fuel |
| Occupied next cell or empty tank | Stop with unchanged committed pose |
| Full output halfway through a transfer | Preserve untransferred items and record the measured remainder |
| Dropped or duplicated response | No second consumption of a completed order |
| Restart before and after an action | Journal matches an observed candidate or requests inspection |
| GPS hosts coplanar or missing | No movement requiring a position fix |

Compare runner behavior with the actual mod before claiming compatibility. In particular, inspect how the engine handles crafting recipes, item metadata, block placement, yields and chunk loading.
