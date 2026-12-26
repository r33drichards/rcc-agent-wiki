# From the survey to the last roof tile

[Home](../README.md) · [Status](Status.md) · [Build](Construction.md) · [Systems](Systems.md) · [Rebuild](Rebuild.md) · [Survey](Reconcile.md) · [Skills](Skills.md)

These are instructions for an owner-authorized future session. For now, stay offline. A **lane** has one mill and one builder, called a mason. A **ticket** is one round trip with its own crafting recipe. A **load** supplies several consecutive tickets from a double chest. The plan has 29 tickets in nine loads.

## What was missing on December 24

| Lane and load | Tickets | Blocks | Mud | Mangrove logs | Bamboo | Movement fuel recorded aboard |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| West 3 | 7–10 | 2,345 | 611 | 294 | 0 | 142 energy + 42 charcoal |
| Mid 1 | 1–3 | 1,687 | 414 | 66 | 542 | 15 dried kelp blocks |
| East 1 | 1–3 | 2,138 | 26 | 36 | 131 | 15 dried kelp blocks |
| **Next wave** | | **6,170** | **1,051** | **396** | **673** | No further movement fuel projected for this wave |

West already had its 539 End stone and three recipe charcoal. Mid had 598 End stone, 317 cobble, 52 bamboo, 44 mud, 16 wheat, four recipe charcoal and three logs. East had 1,524 cobble, 344 End stone, 265 bamboo, 20 wheat, 17 mud, ten logs and five recipe charcoal. All counts are a snapshot of **chest shortages**, independent of material that may be in player inventory or a storage room. After those jobs the historical projection is 10,056 of 18,571 placements before opening the service bays.

Mid 2–3 and East 2–3 still need **2,280 End stone, 1,654 mud, 1,085 logs, 1,179 bamboo, 48 wheat and 11 recipe charcoal**. The earlier wheat collection covered 41 of 48. Find those first, then cover any remainder. Quarry records of different dates overlap. Count actual reserve stock once. No more cobblestone was missing from the scheduled mill loads. Utilities and farm supplies are separate.

### West 3 at the checkpoint

![Historical slot order for the West 3 raw chest across tickets 7 through 10](images/west-chest.png)

Green slots had their full input at the survey. Orange slots still needed materials. Slots 34–54 must remain empty. Each tile gives the physical slot, ticket and target count. [All recorded slot gaps](../verona/05-Fill.csv) · [Movement fuel](../verona/06-Movement.csv). Recount before filling.

## Get cargo without duplicating a purchase

1. With all moving workers accounted for, inspect the carried inventory, open deliveries, owned empty boxes, shells and receipts. The first candidate shell chest at Chiswick appeared empty. The second was never conclusively checked. A later login can change everything.
2. The original task had a **2 KRO total cap** for two ordinary empty, unlabelled, undyed `minecraft:shulker_box` items. The old listing was 1 KRO each. No payment or receipt was verified. This is historical context. Only proceed if the owner's new instructions authorize it. Revalidate stock, price, item metadata and remaining budget. Stop on an uncertain transaction. Match any confirmed debit with delivered items before considering another purchase. Reserve event boxes and filled containers for their owners.
3. Recount the owner's mud at Chiswick's yard, logs at Upper Cobble and the Chiswick terrace, bamboo at the home deck or orchard. An earlier outdoor haul caused damage before a full recovery. Prefer daylight and start at full health. Pause near other players, on hostile activity, damage, unexpected terrain or owner input. Verify healthy return, the retained water bucket and pocket computer, and the actual quantities at every handoff. Do not run old travel or checkout scripts unattended.
4. Two 27-slot boxes carry 54 stacks. Exact next demand fits **35 slots**. Box A can hold 16×64 + 27 mud and 6×64 + 12 logs. Box B can hold 10×64 + 33 bamboo. If hauling whole stacks, set aside the extra 37 mud, 52 logs and 31 bamboo. Avoid filling raw slots with spare items. Keep room to place, empty, break and recover the boxes.

### Optional wireless transport

Rednet coordinates devices. Item transport needs a separate mechanism. [SwitchCraft Ender Storage](https://docs.sc3.io/features/sc-goodies.html#ender-storage) was researched only. The recorded pack recipe for two endpoints totals eight blaze rods, four obsidian, two chests, two white wool and two pearls. Allow two diamonds to lock both endpoints to the same owner. Older stock showed just one rod. Inspect the current recipes and permissions. If separately requested, match a private frequency at both sites, secure access, leave remote retuning disabled and test one cheap item in both directions with both sites loaded. Do not expose private cargo on shared channels.

## Verify the three stations

Use local XYZ. All stations sit along Z +18. West covers X −37…−11, Mid −10…11, East 12…37. Their assigned totals are 6,231, 6,078 and 6,262 blocks. Dock X is −25, +6 and +25 respectively.

| Position at that X | Required observation |
| --- | --- |
| (X, 1, 18) | Assigned mason facing north. Only movement fuel aboard for a fresh load, normally in slot 16. |
| (X, 0, 18) | Empty output barrel before dispatch |
| (X, −1, 18) | Correct crafting mill facing west. No cargo for a fresh load. |
| (X−1, −1, 18) | Dedicated spare container, empty or matching the previous verified remainder |
| (X…X+1, −2, 18) | 54-slot raw input, with access above the east half |

Keep the three containers exclusive. An empty output barrel signals pickup. A hopper, another player, or a transfer during work can falsely acknowledge it. Verify virtual slot order against the physical double chest. Record every slot before and after filling. **Never sort, merge across ticket boundaries, or insert by totals.** The two CSV lists use one-based slots. The JSON checkpoint uses zero-based keys. Recipe charcoal goes in the raw chest. Movement fuel stays in the mason.

## Preflight and release

- A journal indicating interrupted work takes priority over this entire sequence. Compare the actual lane, pose, last ticket, route checksums, fuel, barrel, mill inventory, spares and raw chest with the new evidence. Confirm inputs with `out/Load order.csv`. The smaller `out/To fill.csv` is the old gap only.
- Inspect every move, placement and side approach in the new survey. Require explicit air, no people, entities or moving equipment in the path, room for an operator outside it and a way to keep the area loaded. An existing target can leave surplus in the mason. Review it even if it matches. The generated next-wave preflight lists are mutually disjoint in the model. This says nothing about temporary obstacles.
- Use **`out/Movement.csv`**. West 5 once placed a lower slab incorrectly onto a matching upper slab. It was repaired and all three builders received the side-placement controller. Four of 24 cases are behind us. For each of the remaining 20 the builder steps south, descends, faces north, places, checks the dry lower half, rises, goes north and restores its heading. Check the two extra cells in `Side clearance.csv`. Each costs four extra moves. The nominal routes and older shift sheets omit that extra fuel.
- Required movement units of one fuel type are `max(0, ceil((corrected_moves + 128 - actual_energy) / energy_per_item))`. Subtract verified usable units already aboard, never below zero. Charcoal gives 80 and a dried kelp block gives 200. West 3 needs 3,362 moves and projects 140 energy left. Recalculate after every actual return.
- On the already paired desk or pocket, verify `verona list`, `verona status mill-west` and `verona status west`, substituting mid/east where needed. Compare IDs and the registered job definitions on the owner's devices. An old alias or a stale “done” can refer to a different load. Keep the desk, pocket and local operator from issuing competing orders.

| Future load | Both preflights must pass before either run | Release mill first, confirm acceptance, then mason |
| --- | --- | --- |
| West 3 | `verona mill-west test3`, `verona west test3` | `verona mill-west run3`, `verona west run3` |
| Mid 1 | `verona mill-mid test1`, `verona mid test1` | `verona mill-mid run1`, `verona mid run1` |
| East 1 | `verona mill-east test1`, `verona east test1` | `verona mill-east run1`, `verona east run1` |

Only issue a row if it is still the next uninterrupted load. Stage everything before leaving the first dock. West first frees the garden. Start other pairs only if their own checks pass and all active routes can be supervised. Recheck each lane before loads 2 and 3. **Mill DONE can precede mason DOCKED.** Confirm physical return north, empty output and expected leftovers, then measure every ticket block and state. Save the evidence before restocking.

## If interrupted

Pause on an inconsistent pose, a blocked path or a timeout. The patched mason can retry temporary obstructions for up to 120 seconds. Wait clear of the route. Locally H holds, A continues and Q saves in place on the established mason. Verify the active program before using controls. Preserve both alternating journals, fuel and cargo. Observe the physical location and heading. Read local `mill status ID` and `mason status ID` for the respective devices. Never acknowledge a failed placement, erase a journal, reflash a moving turtle or replay an entire load to clear a warning. A matched recovery may use `mill resume ID` and `mason resume ID X Y Z F` only with verified journal candidates and measured coordinates. Resolve contradictory or unreadable records by inspection.

## Finish line

The architectural model has 18,758 blocks. It includes 176 retained native blocks, 11 proposed pads and 18,571 routed targets. Two pad positions must stay open for ladders. Two **different** routed floor covers must be removed after the builders pass. After physical receipts for both openings, the retained target is **18,569 routed blocks plus nine pads and 176 native blocks**. Preserve the original ticket indices. Inspect standing torches, support, slab halves, stair direction, log axes, dry states, doors and access paths. Verify both service shafts, both court clearances and the final lighting before declaring completion.

[Home](../README.md) · [Status](Status.md) · [Build](Construction.md) · [Systems](Systems.md) · [Rebuild](Rebuild.md) · [Survey](Reconcile.md) · [Skills](Skills.md)
