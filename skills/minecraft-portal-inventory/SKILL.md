---
name: minecraft-portal-inventory
description: "Reconcile Minecraft inventory observations with SQLite and Superset. Includes a separate administrator-only Java portal scanner, chest-pair checks and a Datasette dashboard template for compatible worlds."
---

# Minecraft portal inventory

Choose the data source first. Inspect an existing database read-only when the request is about a previous survey. A session that must remain offline can still validate an export and compare stock.

## ReconnectedCC and Verona

The owner's managed Superset project separates the RCC survey, Highway survey and dashboard catalog. Follow the current project README and `managed/README.md` on the owner machine. The older standalone app and the historical snapshot notes can be stale. Read the existing schema before using any query. A historical receipt, personal gear and an item's current availability in a storage room are different observations.

The bundled scanner targets a different environment. It teleports the player and uses administrative block data. Skip those scripts on survival servers that do not grant these commands, or if the bridge uses incompatible names. Use owner-approved, in-range inventory reads instead. Keep the owner’s private auth, coordinates, raw item components, claim map and SQL exports off public services.

1. Enumerate the requested sites, dimensions, owner permissions and scope of carried gear. Track loaded and unobserved areas separately. Preserve unmatched sites.
2. Identify a physical block by world, dimension and integer XYZ. Link both halves of a double chest only after the facing, type and companion agree. Avoid counting the same storage twice when areas overlap.
3. Keep empty, unavailable, unopened loot and unreadable distinct. Nested containers need separate parent and child identities. Preserve the survey time and actual slot order.
4. Reconcile coverage, item totals, distinct physical containers, unobserved slots and outliers before refreshing a dashboard. Retain the last good snapshot. Stage a new version and verify the requested views before promotion.
5. Keep the scope of publication separate from the scan. An inventory template can be public while its contents remain private.

## Compatible administrator surveys

Read [the scan protocol](references/scan.md) before using `scripts/scan_inventory.py` or `scripts/complete_chest_pairs.py`. Require authorization for the selected world, movement, commands, full scan footprint and any outside companion access. Limit this workflow to compatible profiles with the required event and command capabilities. A failed or interrupted scan remains incomplete until all the checks pass.

For a targeted refresh, verify the dimension and center of each waypoint. Start a fresh database. Complete the pair checks, then merge into a copy of the shared snapshot and compare all unaffected sites. Keep original slot order within each half.

## Dashboard and tests

Read [the deployment guide](references/deploy.md) for the managed-project distinction, snapshot validation and the optional Datasette template. Test with a synthetic inventory before using any private database. The Wasmer registry package visibility and the running application's access controls are separate settings.

Run `python3 -B scripts/test_offline.py` in the restored folder with the packages in `scripts/requirements.txt` installed. These tests use a temporary database and invented locations. No Minecraft client or account is required.
