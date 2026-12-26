---
name: pickaxe-lifecycle
description: "Estimate the mining tool reserve, rotate worn player pickaxes, and verify resupply before a Minecraft mining trip. Use for player inventory tools, separate from ComputerCraft turtle upgrades."
---

# Pickaxe lifecycle

A player pickaxe has wear. A turtle upgrade has different rules. Read the actual player tool, remaining uses, maximum wear, components and hotbar selection before each mining action and after a failed break. Some exports store damage taken. Convert it to remaining durability only when the field definition is known.

## Decide whether to continue

- Filter for eligible tools that can harvest the intended material and drop the desired item. For dirt from podzol, preserve the non-Silk-Touch harvesting requirement. Exclude reserved and unsuitable enchanted tools.
- Choose a margin that covers the route back. The legacy tunnel used three uses as a hard rotation floor and roughly ten as the final-pick turnaround. Raise the reserve if return requires more breaking. Ignore every tool below the margin when counting usable spares.
- If the held pick is low, choose the **most durable eligible spare**. Swap using the current menu map, select the slot and re-read the item before mining. A worn tool remains in the bag and can cause a two-tool swap loop.
- If the held slot becomes empty, the replacement is wrong, or no spare is viable, stop breaking blocks. Follow the verified return path while the safety and lighting reserves still hold. Do not discard a worn pick without permission.

## Budget at the station

Reserve sticks for both mining and lighting. For a standard iron recipe, P picks and batches for T missing torches cost `3P` ingots, `2P + ceil(T/4)` sticks and `ceil(T/4)` coal or charcoal. Two planks yield four sticks. Count already owned usable tools and compatible fuel first. Preserve movement and recipe fuel reserved for other work.

For example, two picks and 20 torches require six iron, nine sticks and five fuel items. Make room for outputs, verify the table screen, craft one batch and verify both input and output counts. An old client sometimes returned a zero craft count despite changed inventory.

Log the remaining uses, viable spare count and reason for any return. End the task cleanly if the required inputs are exhausted. Reinspect the mine entrance before another trip.
