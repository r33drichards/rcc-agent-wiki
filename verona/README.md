# Verona build tools

[Wiki home](../README.md) · [Design and rebuild](../wiki/Rebuild.md) · [Measurements](../wiki/Reconcile.md)

These tools reproduce one dated construction survey. They have no live bridge or game connection. Run from this directory in a fresh checkout with Python 3.11 or newer.

```sh
python3 -B rebuild.py
python3 -B test_offline.py
```

The main output is `out/Verona.html`. The raw counts are in `out/remaining.json`. No dependencies are required for the default build. The optional `--litematic` mode needs nbtlib. The generator refuses an existing output directory to preserve prior results.

| Stage | Source |
| --- | --- |
| Model and lighting | [villa.py](villa.py) |
| Route compilation and checks | [routing.py](routing.py), [verify_routes.py](verify_routes.py) |
| Per-ticket recipes and chest order | [millplan.py](millplan.py), [loads.py](loads.py) |
| Historical evidence | [checkpoint.json](checkpoint.json), [slot gaps](05-Fill.csv), [movement fuel](06-Movement.csv) |
| Build and visual inspection | [rebuild.py](rebuild.py), [viewer.py](viewer.py), [litematic.py](litematic.py) |
| Compare new observations privately | [reconcile.py](reconcile.py) |
| Regressions | [test_offline.py](test_offline.py) |

Do not commit generated output or any owner observations. The generated Lua files hold data for existing controllers. They cannot install or restore a live fleet on their own.
