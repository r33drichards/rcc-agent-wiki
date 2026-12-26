# Private dashboard workflow

## Preserve the selected managed Superset project

The RCC setup that supplied this skill migrated to a managed release with a shared catalog and distinct surveys. Read the project's current managed deployment guide and compare the source survey, staging totals, destination and visibility. Preserve the running instance, database identity, users, permissions, filters and previous recoverable release. A Superset refresh uses that project's migration and verification tools. This skill supplies no Superset server, owner data or credentials.

The following workflow creates a separate Datasette project only when one is requested. Use an invented database for a demonstration. The SQLite file retains coordinates, raw NBT, custom names, item components and possibly server feedback. These may be visible through Datasette tables and exports even if database download is disabled. Use only fabricated data in a public demo. Keep real snapshots in the authorized environment. Inspect the manifests and require explicit approval for the selected publication target and data before running any deploy command.

## Create a Datasette project

From the repository root, set the path to a completed demonstration database, a new directory outside Git and the intended Wasmer owner and app name.

```sh
INVENTORY_SKILL="$PWD/skills/minecraft-portal-inventory"
INVENTORY_DB=/absolute/path/to/portal-inventory.sqlite
INVENTORY_PROJECT="$PWD/../portal-inventory-dashboard"
python3 "$INVENTORY_SKILL/scripts/init_dashboard.py" \
  --database "$INVENTORY_DB" --output "$INVENTORY_PROJECT" \
  --owner my-namespace --name portal-inventory
cd "$INVENTORY_PROJECT"
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python app.py
```

The initializer copies the scan into `data/inventory.db`, checks scan completion and SQLite integrity, and removes the directory from the source waypoint path in metadata. Datasette opens that snapshot in immutable mode. [Datasette immutable mode](https://docs.datasette.io/en/stable/performance.html#immutable-mode)

Use the same project and skill paths from a second shell to test the report.

```sh
python3 "$INVENTORY_SKILL/scripts/verify_dashboard.py" \
  --url http://127.0.0.1:8001 --database "$INVENTORY_PROJECT/data/inventory.db"
```

Stock opens in Table view. The Bar chart and Treemap tabs show matching inventory, and each treemap tile represents an item's share of the total quantity. The verifier checks that the tabs preserve filters and compares the charts, CSV, and overview totals with SQLite.

The verifier follows a View chest link rendered by the app and checks the numeric ID, portal, and row count in the Datasette response. The full chest view casts `container_id` to `INTEGER` so Datasette's text URL parameters match container IDs. The snapshot script applies this fix to older scans that used `COALESCE` without the cast.

## Test the Wasmer bundle

`wasmer.toml` pins the `python/python` package at `3.13.18`. The bundle carries the snapshot and Python dependencies with portable fallbacks for host-built extensions. Test proposed runtime or dependency upgrades with the same checks. [Wasmer package manifest](https://docs.wasmer.io/registry/manifest/)

Stop the native server before refreshing its snapshot. For a refresh in an existing project, run `python prepare_snapshot.py "$INVENTORY_DB"` with the updated source. Then build and serve the package in the local Wasmer runtime from the project directory.

```sh
python build_bundle.py
wasmer run --net --env HOST=127.0.0.1 --env PORT=8200 .
```

```sh
python3 "$INVENTORY_SKILL/scripts/verify_dashboard.py" \
  --url http://127.0.0.1:8200 --database "$INVENTORY_PROJECT/data/inventory.db"
```

## Publish

The template's Edge app serves a public read-only report with portal and chest coordinates, inventory contents, and CSV exports. The manifest's `private = true` setting applies to the registry package. Use the account and app authorized by the user and publish the selected snapshot when the user has authorized public access to it. [Wasmer package visibility](https://docs.wasmer.io/registry/manifest/#package)

Run `wasmer whoami` to check the signed-in account and review `app.yaml` and `wasmer.toml` to confirm the target. For an updated package, set `[package].version` in `wasmer.toml` to a new SemVer version before deploying. Deploy from the project directory. [Deploy on Wasmer Edge](https://docs.wasmer.io/edge/get-started/)

```sh
wasmer deploy --non-interactive --publish-package --color never
```

Set `INVENTORY_URL` to the URL printed by Wasmer. Verify the live report against the packaged snapshot.

```sh
python3 "$INVENTORY_SKILL/scripts/verify_dashboard.py" \
  --url "$INVENTORY_URL" --database "$INVENTORY_PROJECT/data/inventory.db"
```
