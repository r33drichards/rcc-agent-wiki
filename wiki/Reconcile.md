# Compare new evidence offline

[Home](../README.md) · [Status](Status.md) · [Build](Construction.md) · [Systems](Systems.md) · [Rebuild](Rebuild.md) · [Survey](Reconcile.md) · [Skills](Skills.md)

Run these tools from the [verona folder](../verona/) in a **private working copy** after a successful rebuild. Keep new samples and results outside the public repository. No game session is opened and no command is sent. This tool checks supplied files. It cannot observe people, dropped items, loaded chunks, claims, fuel, journal state or radio jobs.

## Test before relying on the inputs

```sh
python3 -B test_offline.py
python3 -B reconcile.py west --templates ../../west-check
```

The first command runs six offline tests. The second creates a new directory with blank templates for the West 3 checkpoint. Use `mid` or `east` instead for their first loads. For a later load, specify the number on **both** the template and comparison commands, for example `python3 -B reconcile.py mid --load 2 --templates ../../mid-second`. Use a new directory per timestamp, station and load. Earlier completed loads are excluded from dispatch checks.

- **chest.csv** has 54 one-based rows. Record `slot,item,count` for every slot in physical order. Use `empty,0` for an explicitly empty slot. Leave both fields blank if unseen. Names like `minecraft:mud` and `mud` are equivalent. Check metadata separately. The model assumes ordinary ingredients.
- **preflight.csv** lists every distinct move, target and side-access cell for that proposed load, excluding the dock itself. Record `x,y,z,block,states` in local coordinates. A blank block means unknown. Mark observed air as `air` or `cave_air`. This check flags matching prebuilt targets too, since they can change the builder's remaining cargo.
- **survey.csv** lists the whole routed design, nine permanent pads and the six cells of each service opening. Use this to check completed work. Process it separately from the preflight sheet. Overlapping coordinates cannot appear twice in one input.

Obtain observations from a fresh authorized inspection or export. Do not populate a template from the expected plan. Measure the actual ID, facing, tank, raw inventory and job journal of each machine separately. Record the UTC time, dimension, local reference checks, loaded coverage and observer in the owner's private notes.

### CSV format

These are format examples only. JSON inside a CSV field uses doubled quotes. The state field can be blank for a plain block. Record property values as strings. Include slab type, stair half and facing, log axis and the waterlogged flag for slabs, stairs and fences. The tool checks planned properties plus dryness. Audit neighbor-dependent details such as fence connections and stair shape separately.

```csv
x,y,z,block,states
0,0,0,air,
1,0,0,minecraft:mangrove_slab,"{""type"":""bottom"",""waterlogged"":""false""}"
2,0,0,mangrove_log,"{""axis"":""y""}"
3,0,0,,
```

```csv
slot,item,count
1,minecraft:end_stone,64
2,empty,0
3,,
```

### Compare the files

```sh
python3 -B reconcile.py west --chest ../../west-check/chest.csv --blocks ../../west-check/preflight.csv > ../../west-check/before.json
python3 -B reconcile.py west --blocks ../../west-check/survey.csv > ../../west-check/construction.json
```

A successful exit means the files were parsed. Inspect the JSON to determine whether anything matched.

| Field | How to interpret it |
| --- | --- |
| `feed.exact_54` | True only if every planned count and every unused slot matches. Require zero unknowns and zero conflicts before acting on gaps. |
| `feed.conflicts` | Rows [slot, actual item, actual count, expected item, expected count]. Wrong items, overfills and material in extra slots require review. |
| `feed.add_by_slot` | Rows [slot, item, already there, target, add]. `known_missing` is a partial total if anything is unknown or in conflict. |
| `preflight.all_explicit_air` | True only for an entirely sampled, empty path including side access. Never promote missing samples to air. Check clearance again before work. |
| `construction.counts`, `construction.indices` | Results for the supplied samples only. Indices refer to `out/placement.json`. Unknown, air, different, matched and removed-after-route are separate. |
| `construction.pad_counts`, `construction.openings` | Nine permanent supports and independent evidence for each of two openings |

After measured completion of the relevant tickets **and** deliberate removal of a cover, include `--opened kiln` or `--opened crops` on the **survey** command. Repeat the option for both. The CLI refuses an incomplete six-cell receipt. A naturally open column before construction is insufficient. A human must verify the installation and removal history. A last full survey with both receipts should show 18,569 matches, two intentional removals, nine matched permanent pads and no unresolved targets.

Keep the historical checkpoint immutable. Save each new survey, journal summary and receipt separately. If a previous job is incomplete, use its journal recovery workflow first. This checker models fresh full loads, so its feed comparison is unsuitable for a half-consumed chest.

[Home](../README.md) · [Status](Status.md) · [Build](Construction.md) · [Systems](Systems.md) · [Rebuild](Rebuild.md) · [Survey](Reconcile.md) · [Skills](Skills.md)
