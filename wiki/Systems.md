# Restore the rest of the base

[Home](../README.md) · [Status](Status.md) · [Build](Construction.md) · [Systems](Systems.md) · [Rebuild](Rebuild.md) · [Survey](Reconcile.md) · [Skills](Skills.md)

Use this as a dependency list for a future session. Record the actual device ID privately wherever a command shows ID. Keep startup, pairing, labels, inventories, fuel and journals intact. Inspect before moving anything.

## Utilities under the east floor

Six completed quarry cuts delivered 4,788 End stone to the upper storage pair. The lower pair holds general supplies. Keep the miner's return gap between them clear. Two furnaces, a cobble generator and a dripstone lava supply were established. Four fresh buckets were drawn during the work. Six were reported in reserve. Recount before use. The underground crop room had ten kelp roots and ten bamboo plants. Two passes returned 20 bamboo and the dryer produced fuel. Keep starter fuel and the second water source. Recheck flow, source blocks, collection, output space and a full harvest → dry → refuel cycle before relying on repeat production.

**Both rigs were raised for construction.** The kiln was at (10,0,−6) north, its chest at (12,0,−6). The crop rig was temporarily parked at (13,0,−3) west. It occupies the space over its open ladder. Never dig out or replace either computer. Wait until Mid ticket 3 and East ticket 3 have both been verified and the area is clear of all traffic. If needed, wait until after the roof.

| Bay | Ladder mouth omitted from the pads | Temporary routed cover to lift | Cover installed by |
| --- | --- | --- | --- |
| Kiln | (11,−1,−6) | (11,−1,−7) cobblestone | Mid ticket 1 |
| Crops | (13,−1,−3) | (13,−1,−2) bamboo planks | East ticket 2 |

1. Confirm the exact materials, safe standing surfaces and intact supports. Remove only the kiln cover. Leave End stone below.
2. Confirm cobble at (12,−1,−3), bamboo at (14,−1,−3) and clearance above both. Return the **single** crop chest to (12,0,−3). Check it is dry and has free space.
3. With the crop turtle at the measured west-facing hold, ladder intact, air below and destination free, the existing local job is `sidestep home ID 13 0 -3 W`. Require HOME and the physical turtle at (14,0,−3) facing south.
4. Remove only the crop cover. For each bay record all six cells, bottom to top at Y −2, −1, 0. The mouth must read ladder, air, air. The other column must read End stone, air, air. Deduct a routed cover only for a fully verified opening after the route finished.
5. Read `rig status ID crops` or `rig status ID kiln`. Require parked, height 1 and built 1, with at least 120 movement energy or fuel to reach it. For each rig separately, use `rig check ID crops audit` then `rig audit ID crops`, substituting kiln for its turn. Confirm DONE, actual return, orientation and inventories before proceeding. Restart small harvests only after both audits pass.

## Move the dirt pilot into the west court

The pilot turned ordinary stone into moss with bone meal, grew a 2×2 spruce to turn surrounding moss into podzol, and mined the podzol without Silk Touch to yield dirt. The three old conversions yielded 69 dirt in total. The new buffered court operation has only been tested offline.

- Wait until **West ticket 10** and **at least Mid ticket 1** are complete and no remaining work crosses the aisle, roof or foliage envelope. Check the entire route against the live assignments. Keep garden radio orders idle. Review `groveb where ID` at the old location and resolve any pending cycle there.
- The old dock was (−3,0,−5) east. The new one is (−19,0,5) east, on End stone bricks. The north ingredients chest at (−19,0,4) faces south and the south harvest chest at (−19,0,6) faces north. Both were verified single, 27 slots.
- Reconstruct the 34 moves on Y 0 as east 3, south 6, west 20, south 4, east 1. Check the 35 occupied or open cells **and** 35 supports. Keep entities, operators and reservations out of them. Verify the measured starting heading, sufficient fuel, owner-side `gardenmove` program and journal. Run its check before go, supplying ID, X, Y, Z and facing. Verify the final dock in person. On a stop, measure the actual candidate pose and fuel before any resume. Avoid refueling a pending move.
- The tray occupies X −17…−12 and Z 3…8 at **Y 0**. Preserve the 18 cobble and 18 mangrove plank tiles below at Y −1. Check sky through +34, the approach and four mud brick posts at the corners of the border with torches above. The tray stays clear of access stairs.
- After a program backup, verify the buffered `grow/groveb.lua` version, empty the turtle and harvest chest and load plain items in the north chest. Confirm `groveb crates ID 0` returns to the correct heading. Start with `groveb cycle ID 0 12 1`. Inspect dirt, saplings, logs, missed drops, remaining stone, lamp posts, floor and return. Only then try 2 and 3 as the final argument.

| Complete cycles | Ordinary stone | Moss blocks | Bone meal | Spruce saplings | Charcoal from empty |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 | 34 | 5 | 13 | 4 | 15 |
| 2 | 68 | 10 | 26 | 8 | 29 |
| 3 | 102 | 15 | 39 | 12 | 42 |

Each cycle needs four saplings at planting and targets 1,200 movement energy before leaving. Growth and drop recovery vary. Count net dirt, stone, bone meal and saplings per cycle. Reserve enough stock for another measured run. Do not assume unlimited production.

## Desk, pocket computer and workshop

The Ender-modem desk and pocket computer were paired with the fleet. The desk and pocket are **clients**, outside the five CrabCraft nodes. The gateway routes requests, one SQLite WASM worker owns its database, and west, mid and east are arithmetic workers. Keep the five labelled computers powered and loaded together. A missing response from a distant base may mean the rack is unloaded. Preserve the current disk, listeners and private pairing. No reinstall is planned.

At the loaded site, these read-only diagnostic commands on each client previously verified the installation.

```text
vcrb ls
vcrb check
vcrb sql SELECT 42 AS answer
vcrb sql SELECT DISTINCT lane FROM verona_bill
vcrb bill west
```

Look for `PASS 5/5  SQLite + 3`, 42 and the three lane names. The bill table holds plan requirements. It does not observe inventory. If boot is slow, check disk space, power, loaded range, the five labels and the actual program statuses before touching configuration.

The foundry already produced the builders and mills. Verify repeatability with one needed unit before a batch of up to eight. A basic unit costs seven **ordinary stone**, one redstone dust, one clear glass pane, seven iron ingots and one chest. A crafting table adds four planks. A mining pick adds three diamonds and two sticks. A prior count left one pane. Six glass can make 16 more. Check first.

Use the correct workshop turtle with the crafting upgrade. Empty its front scratch container and check output space above. Supply only the selected recipe in the turtle. Use `foundry check ID basic 1` before a separately authorized `foundry run ID basic 1`. Verify output, spares, parent, fuel and journal. Label new devices, establish their roles and verify communications before assigning work.

## Finish island lighting

The site survey measured **54,832 connected columns**. Earlier lighting passes recorded 316 torches in all. The north check verified 100/100 lamps over 12,096 sampled surface positions, including 11,908 air cells with minimum measured light 2 and no recorded dark cells. Later walls and overhangs can invalidate this result.

1. Rebuild the four-neighbor connected surface from fresh measurements at loaded lookouts. Mark unread columns unknown. Expand the far north frontier until every reachable boundary is measured. Include lower exposed ledges, shadows, roofs, corridors and stairs.
2. Existing estimates are 59 + 64 torches for the rim and 35 + 34 + 13 for the ledges. One shared round trip with two 216-move ferries totals **205 torches and 10,056 moves**. From zero, 126 charcoal barely covers it. Budget recovery fuel beyond that. Recheck each route and observer position, especially any void crossing. The ledge and undercroft plans describe the same work.
3. Confirm the lighting turtle's dock, heading, loaded range, fuel and stop behavior. Run one finite order at a time. Keep the operator on a checked stance, away from the route, wearing the carved pumpkin. Recount torches and verify the actual dock after each return.
4. Resurvey every spawnable floor and ledge after construction. Report dark and unmeasured cells separately, repair them and repeat. Keep the current target of at least two block light on checked walkable air. Torch counts alone cannot prove coverage.

[Home](../README.md) · [Status](Status.md) · [Build](Construction.md) · [Systems](Systems.md) · [Rebuild](Rebuild.md) · [Survey](Reconcile.md) · [Skills](Skills.md)
