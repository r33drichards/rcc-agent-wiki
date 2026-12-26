from bisect import bisect_left
from datetime import datetime
from itertools import accumulate
from statistics import median
from urllib.parse import urlencode
import csv
import io

from datasette import Response, hookimpl


PAGE_SIZE = 30

PORTAL_TOTALS = """
SELECT p.name, COALESCE(SUM(v.count), 0) AS units
FROM portals AS p
LEFT JOIN portal_full_chest_inventory AS v ON v.waypoint = p.name
GROUP BY p.id
ORDER BY units DESC, p.name
"""

STOCK = """
WITH scope AS (
  SELECT DISTINCT chest_block_id, container_id, waypoint
  FROM portal_full_chest_inventory
  WHERE :portal = '' OR waypoint = :portal
), blocks AS (
  SELECT DISTINCT chest_block_id, container_id FROM scope
), items AS (
  SELECT i.item_id, SUM(i.count) AS units, COUNT(*) AS stacks,
         COUNT(DISTINCT b.container_id) AS containers
  FROM chest_items AS i JOIN blocks AS b ON i.chest_id = b.chest_block_id
  WHERE :q = '' OR instr(i.item_id, :q) > 0
  GROUP BY i.item_id
)
SELECT * FROM items
ORDER BY units DESC, item_id
"""

LOCATIONS = """
SELECT waypoint, dimension, container_id, chest_block_id, x, y, z, chest_type,
       within_radius, SUM(count) AS units, COUNT(*) AS stacks
FROM portal_full_chest_inventory
WHERE item_id = :item AND (:portal = '' OR waypoint = :portal)
GROUP BY waypoint, dimension, chest_block_id
ORDER BY units DESC, waypoint, x, y, z
"""

STORAGE = """
WITH block_usage AS (
  SELECT waypoint, dimension, container_id, chest_block_id, x, y, z, inventory_status,
         COUNT(slot) AS used
  FROM portal_full_chest_inventory
  WHERE :portal = '' OR waypoint = :portal
  GROUP BY waypoint, dimension, chest_block_id
), grouped AS (
  SELECT waypoint, dimension, container_id, COUNT(*) AS blocks,
         group_concat(printf('%d, %d, %d', x, y, z), ' / ') AS coordinates,
         SUM(used) AS used_slots,
         SUM(CASE WHEN inventory_status IN ('stocked', 'empty') THEN 27 - used ELSE 0 END) AS free_slots,
         SUM(inventory_status = 'loot_pending') AS loot_blocks
  FROM (SELECT * FROM block_usage ORDER BY x, y, z)
  GROUP BY waypoint, dimension, container_id
)
SELECT * FROM grouped
WHERE :status = 'all'
   OR (:status = 'space' AND free_slots > 0)
   OR (:status = 'empty' AND free_slots = 27 * blocks)
   OR (:status = 'loot' AND loot_blocks > 0)
ORDER BY free_slots DESC, waypoint, container_id
"""


def portal_label(value):
    return value.removeprefix("highway-").removesuffix("-portal").replace("-", " ").title()


def item_label(value):
    return value.removeprefix("minecraft:").replace("_", " ").capitalize()


def number(value):
    return f"{value:,}"


def link(path, **params):
    kept = {key: value for key, value in params.items() if value not in ("", None)}
    return f"{path}?{urlencode(kept)}" if kept else path


async def query(datasette, sql, params=None):
    result = await datasette.get_database("inventory").execute(sql, params)
    return [dict(row) for row in result.rows]


async def page(datasette, request, template, active, **context):
    shared = {
        "active": active,
        "portal_label": portal_label,
        "item_label": item_label,
        "number": number,
        "link": link,
    }
    return Response.html(await datasette.render_template(template, {**shared, **context}, request))


async def portal_filter(datasette, request):
    radii = {
        row["name"]: row["radius_blocks"]
        for row in await query(datasette, "SELECT name, radius_blocks FROM portals ORDER BY id")
    }
    selected = request.args.get("portal", "")
    return radii, selected if selected in radii else ""


def chart(rows, title, href, label):
    maximum = max((row["units"] for row in rows), default=1) or 1
    midpoint = round(median(row["units"] for row in rows)) if rows else 0
    return {
        "title": title,
        "median": midpoint,
        "median_percent": f"{100 * midpoint / maximum:.2f}",
        "bars": [
            {
                "label": label(row),
                "href": href(row),
                "units": row["units"],
                "percent": f"{100 * row['units'] / maximum:.2f}",
            }
            for row in rows
        ],
    }


def treemap(rows):
    rows = [row for row in rows if row["units"] > 0]
    cumulative = list(accumulate((row["units"] for row in rows), initial=0))
    total = cumulative[-1]
    tiles = []
    aspect = 1.5

    # Split each rectangle along its longer edge, as close to half the stock as possible.
    def partition(start, end, x, y, width, height):
        if end - start == 1:
            row = rows[start]
            units = row["units"]
            unit_name = "item" if units == 1 else "items"
            label = item_label(row["item_id"])
            share = units / total
            percentage = f"{share:.2%}" if share >= 0.0001 else "<0.01%"
            tiles.append({
                "item_id": row["item_id"],
                "label": label,
                "units": units,
                "detail": f"{label} · {number(units)} {unit_name} · {percentage}",
                "left": f"{100 * x / aspect:.6f}%",
                "top": f"{100 * y:.6f}%",
                "width": f"{100 * width / aspect:.6f}%",
                "height": f"{100 * height:.6f}%",
            })
            return

        midpoint = (cumulative[start] + cumulative[end]) / 2
        split = min(end - 1, bisect_left(cumulative, midpoint, start + 1, end))
        if split > start + 1 and midpoint - cumulative[split - 1] < cumulative[split] - midpoint:
            split -= 1
        fraction = (cumulative[split] - cumulative[start]) / (cumulative[end] - cumulative[start])
        if width >= height:
            first_width = width * fraction
            partition(start, split, x, y, first_width, height)
            partition(split, end, x + first_width, y, width - first_width, height)
        else:
            first_height = height * fraction
            partition(start, split, x, y, width, first_height)
            partition(split, end, x, y + first_height, width, height - first_height)

    if rows:
        partition(0, len(rows), 0, 0, aspect, 1)
    item_types = "item type" if len(tiles) == 1 else "item types"
    return {"title": f"{number(len(tiles))} matching {item_types}", "total": total, "tiles": tiles}


async def dashboard(datasette, request):
    totals = (await query(datasette, """
      SELECT (SELECT COALESCE(SUM(count), 0) FROM chest_items) AS units,
             (SELECT COUNT(DISTINCT item_id) FROM chest_items) AS item_types,
             (SELECT COUNT(*) FROM chests) AS chest_blocks,
             (SELECT 27 * COUNT(*) FROM chests WHERE inventory_status IN ('stocked', 'empty'))
                - (SELECT COUNT(*) FROM chest_items) AS free_slots,
             (SELECT COUNT(*) FROM chests WHERE inventory_status = 'loot_pending') AS loot_blocks,
             (SELECT MAX(scanned_at) FROM portals) AS scanned_at,
             (SELECT MIN(radius_blocks) FROM portals) AS radius,
             (SELECT MAX(radius_blocks) FROM portals) AS max_radius
    """))[0]
    portal_rows = await query(datasette, PORTAL_TOTALS)
    item_rows = await query(datasette, STOCK + " LIMIT 9", {"portal": "", "q": ""})
    top_portal = portal_rows[0] if portal_rows else None
    scan_date = datetime.fromisoformat(totals["scanned_at"]).strftime("%b %d, %Y, %H:%M UTC")
    return await page(
        datasette, request, "highway_dashboard.html", "overview",
        totals=totals,
        scan_date=scan_date,
        portal_count=len(portal_rows),
        portal_share=round(100 * top_portal["units"] / totals["units"]) if top_portal and totals["units"] else 0,
        portal_chart=chart(
            portal_rows, "Items by portal",
            lambda r: link("/stock", portal=r["name"]), lambda r: portal_label(r["name"]),
        ),
        item_chart=chart(
            item_rows, "Most abundant items",
            lambda r: link("/locations", item=r["item_id"]), lambda r: item_label(r["item_id"]),
        ),
    )


def pagination(request, path, filters):
    try:
        current = min(1000, max(1, int(request.args.get("page", "1"))))
    except ValueError:
        current = 1
    return {"limit": PAGE_SIZE + 1, "offset": PAGE_SIZE * (current - 1)}, {
        "current": current,
        "prev": link(path, page=current - 1, **filters) if current > 1 else None,
        "next": link(path, page=current + 1, **filters),
    }


def export_csv(rows, columns, name):
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(columns)
    writer.writerows([row[key] for key in columns] for row in rows)
    return Response(
        out.getvalue(),
        content_type="text/csv; charset=utf-8",
        headers={"content-disposition": f'attachment; filename="{name}.csv"'},
    )


async def stock(datasette, request):
    portals, portal = await portal_filter(datasette, request)
    term = request.args.get("q", "").strip()[:80]
    params = {"portal": portal, "q": term.lower().replace(" ", "_")}
    if request.path.endswith(".csv"):
        return export_csv(await query(datasette, STOCK, params), ["item_id", "units", "stacks", "containers"], "stock")
    filters = {"portal": portal, "q": term}
    view = request.args.get("view")
    if view not in ("chart", "treemap"):
        view = "table"
    context = {
        **filters,
        "portals": portals,
        "csv_url": link("/stock.csv", **filters),
        "view": view,
    }
    if view == "table":
        bounds, paging = pagination(request, "/stock", filters)
        rows = await query(datasette, STOCK + " LIMIT :limit OFFSET :offset", {**params, **bounds})
        paging["next"] = paging["next"] if len(rows) > PAGE_SIZE else None
        context.update(rows=rows[:PAGE_SIZE], paging=paging)
    else:
        matches = await query(datasette, STOCK, params)
        if view == "chart":
            item_types = "item type" if len(matches) == 1 else "item types"
            context["stock_chart"] = chart(
                matches,
                f"{number(len(matches))} matching {item_types}",
                lambda row: link("/locations", item=row["item_id"], portal=portal),
                lambda row: item_label(row["item_id"]),
            )
        else:
            context["stock_treemap"] = treemap(matches)
    return await page(
        datasette, request, "highway_stock.html", "stock", **context,
    )


async def locations(datasette, request):
    _, portal = await portal_filter(datasette, request)
    item = request.args.get("item", "").strip()[:120]
    if not item:
        return Response.redirect(link("/stock", portal=portal))
    rows = await query(datasette, LOCATIONS, {"item": item, "portal": portal})
    if request.path.endswith(".csv"):
        return export_csv(rows, ["waypoint", "dimension", "x", "y", "z", "chest_type", "units", "stacks"], "chest-locations")
    seen = {}
    for row in rows:
        seen[row["chest_block_id"]] = row["units"]
    return await page(
        datasette, request, "highway_locations.html", "stock",
        item=item, portal=portal, rows=rows, units=sum(seen.values()),
        csv_url=link("/locations.csv", item=item, portal=portal),
    )


async def storage(datasette, request):
    portals, portal = await portal_filter(datasette, request)
    status = request.args.get("status", "space")
    if status not in ("all", "space", "empty", "loot"):
        status = "space"
    params = {"portal": portal, "status": status}
    if request.path.endswith(".csv"):
        return export_csv(await query(datasette, STORAGE, params),
                          ["waypoint", "dimension", "coordinates", "blocks", "used_slots", "free_slots", "loot_blocks"], "storage")
    bounds, paging = pagination(request, "/storage", params)
    rows = await query(datasette, STORAGE + " LIMIT :limit OFFSET :offset", {**params, **bounds})
    paging["next"] = paging["next"] if len(rows) > PAGE_SIZE else None
    return await page(
        datasette, request, "highway_storage.html", "storage", rows=rows[:PAGE_SIZE],
        portal=portal, portals=portals, scan_radius=portals.get(portal), status=status,
        paging=paging, csv_url=link("/storage.csv", **params),
    )


@hookimpl
def register_routes():
    return [
        (r"^/dashboard$", dashboard),
        (r"^/stock(?:\.csv)?$", stock),
        (r"^/locations(?:\.csv)?$", locations),
        (r"^/storage(?:\.csv)?$", storage),
    ]
