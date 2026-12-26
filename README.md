# ReconnectedCC agent wiki

[Last verified state](wiki/Status.md) · [Construction](wiki/Construction.md) · [Base systems](wiki/Systems.md) · [Skill library](wiki/Skills.md) · [Rebuild](wiki/Rebuild.md) · [Survey checks](wiki/Reconcile.md)

This is the field guide for **Verona**, a Della Torre villa on an outer End island. It includes the approved building model, a checkpoint for three turtle crews, and 20 reusable Minecraft and ComputerCraft skills. A fresh checkout can reproduce the plan without Minecraft, the original computer or the prior chat.

> **Offline handoff.** The owner asked to remain disconnected. The last construction survey was **24 December 2026 at 04:43:49 UTC**. Nothing here reports a live player position or grants permission to join a server, issue jobs or spend currency.

## Where the build stood

| Confirmed | Still open |
| --- | --- |
| **3,886 of 18,571** routed placements matched. West tickets 1–6 were complete. | 14,685 scheduled placements remained before the two service openings. |
| Three builders and three mills were paired and last seen docked. | West 3, Mid 1 and East 1 need a fresh survey. Together they cover **6,170 blocks**. |
| Some input slots and all three movement fuel loads were recorded. | The last shortfall was **1,051 mud, 396 mangrove logs and 673 bamboo**. Reconcile delivery and receipts before any purchase. |
| Five CrabCraft nodes passed their checks. Three dirt trials yielded 69 dirt. | Restore the two service bays, move the west garden, prove repeat production and finish the island lighting survey. |

[![Plan of the lower floor of the Verona villa with its two open courtyards and separate ladder openings](wiki/images/verona-plan.png)](wiki/Rebuild.md)

*Lower floor, local Y −1. North is up. The crosses mark ladder mouths. The outlined squares mark two temporary floor covers. This is the approved design. The [survey](wiki/Status.md) records actual progress.*

## Start here

| I need to… | Read or open |
| --- | --- |
| Pick up the project without previous context | [Status and open tasks](wiki/Status.md) and [agent instructions](AGENTS.md) |
| Verify cargo, counts, fuel or a stalled crew | [Construction guide](wiki/Construction.md), [slot gaps](verona/05-Fill.csv) and [corrected fuel](verona/06-Movement.csv) |
| Restore the farms, workshop, lighting, desk or five-node network | [Base systems](wiki/Systems.md) |
| Recover the architectural decisions or regenerate the full plan | [Sources, geometry and file map](wiki/Rebuild.md) |
| Check a new private observation | [Survey and chest comparison](wiki/Reconcile.md) and [field record template](wiki/Field-record.md) |
| Find instructions for the bridge, inventory, Lua or turtles | [Index of all 20 skills](wiki/Skills.md) |

## Rebuild the interactive field book

Use Python 3.11 or later. The normal build needs only the standard library.

```sh
git clone https://github.com/r33drichards/rcc-agent-wiki.git
cd rcc-agent-wiki/verona
python3 -B rebuild.py
python3 -B test_offline.py
```

Open `verona/out/Verona.html` in a browser. The field book works offline and lets you inspect 30 levels, filter by crew or ticket, and look up any of nine double-chest loads. The build checks its output against the saved route and survey digests. Move a previous `out/` directory aside before rebuilding. [Optional Litematica overlay and output guide](wiki/Rebuild.md).

## What stays private

Keep absolute locations, live device identifiers, account details, keys, real survey exports, customer records and logs outside this repository. All building coordinates use the villa's local frame. The diagrams and tests use project-relative or invented data. The [original handoff Gist](https://gist.github.com/r33drichards/8d156258455afc2a8bf74db01c942ca5) is a historical snapshot. Maintain the wiki and the matching code here.
