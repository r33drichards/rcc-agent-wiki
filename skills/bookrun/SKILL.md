---
name: bookrun
description: "Choose a supported way to pass text or a reviewed job to an owned CC:Tweaked device. Diagnose missing book pages, design Rednet worker receipts and avoid duplicate actions."
---

# Book input and turtle dispatch

For a ComputerCraft station, distinguish the text visible to a Minecraft player from the item fields actually exposed by the peripheral. Identify the device and inventory the owner permits you to use. During an offline handoff, inspect saved item details and test the message format with fixtures.

## Select a channel

| Need | Practical choice | Limits |
| --- | --- | --- |
| Human instructions | Written book or monitor | Ordinary item details on the original CC setup omitted page text. |
| Short selector | A renamed item exposed as `displayName` | Names are user-controlled and can be duplicated. |
| Multiple lines | Item lore when the target version actually exposes `lore` | Check the returned type and line lengths before designing around it. |
| Reviewed program | Owner-approved file import or an immutable revision in permitted storage | Stage and review source separately from dispatch. |
| Small jobs and replies | Paired controller and worker using fixed operations | Exclude credentials from payloads and keep job state on the receiving device. |

Start with an already supplied snapshot or a read-only `getItemDetail(slot)` on an authorized peripheral. Inspect the available field names. A missing `pages` field cannot be recovered by guessing nested keys. Command computers or special peripherals can have a different contract. Do not assume administrator access.

## Bootstrap an owned station

A blank machine needs an initial trusted local action such as entering the small receiver, using the game's permitted file-transfer mechanism or inserting a prepared disk. Preserve its label, existing startup, pairing and jobs. Confirm storage space and the intended program revision. Test with a display-only job first. A public paste, book title or Rednet protocol label cannot prove who issued an order.

## Coordinate more than one turtle

1. Persist a desired action with a unique ID, destination role, operation name, bounded arguments, expected starting pose and revision. Keep the observed receipt separate. Have one writer per device.
2. Check the paired sender, allowed job, generation, physical pose, fuel and inventory before accepting work. Store intent before the first action. Avoid evaluating arbitrary strings from the network.
3. Persist the result of each confirmed action and send a receipt containing job ID, step number, status and measured outcome. If the same request arrives again, return the committed receipt. An unresolved step needs inspection before a retry.
4. Keep an independent local stop control. On a deadline, disconnect or restart, show the last committed step and any pending action. A timeout while waiting for a reply does not establish that the worker failed.
5. Use a monitor or bounded local log for progress. A printer consumes paper and ink. Limit exported diagnostics to the information authorized for that destination.

Test a duplicate request, a final receipt lost after a successful action, two workers reporting at once and a reboot with one pending move. Require exactly one physical effect per committed step and no movement on an unresolved recovery.
