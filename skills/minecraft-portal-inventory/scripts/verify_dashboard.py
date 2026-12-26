#!/usr/bin/env python3
"""Verify a Datasette report against its SQLite snapshot using read-only requests."""

import argparse
from contextlib import closing
import csv
from html.parser import HTMLParser
import io
import json
from math import isclose
from pathlib import Path
import re
import sqlite3
from urllib.parse import parse_qs, urlencode, urlsplit
from urllib.request import urlopen


CHEST_VIEW = "/inventory/portal_full_chest_inventory"


class Links(HTMLParser):
    def __init__(self, page):
        super().__init__()
        self.anchors = []
        self.tiles = []
        self.current = None
        self.feed(page)

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if tag == "a" and attributes.get("href"):
            classes = attributes.get("class", "").split()
            self.current = (attributes["href"], classes, [])
            if "treemap-tile" in classes:
                self.tiles.append(attributes)

    def handle_data(self, text):
        if self.current:
            self.current[2].append(text)

    def handle_endtag(self, tag):
        if tag == "a" and self.current:
            href, classes, parts = self.current
            self.anchors.append((href, classes, " ".join("".join(parts).split())))
            self.current = None


def require(condition, message):
    if not condition:
        raise ValueError(message)


def fetch(base, route):
    with urlopen(base + route, timeout=25) as response:
        return response.read().decode("utf-8")


def query_matches(href, path, **params):
    parsed = urlsplit(href)
    return (
        not (parsed.scheme or parsed.netloc or parsed.fragment)
        and parsed.path == path
        and parse_qs(parsed.query, keep_blank_values=True) == {key: [value] for key, value in params.items()}
    )


def named_link(anchors, name):
    return next((href for href, _, label in anchors if label == name), "")


def check_treemap(base, href, filters, expected):
    require(query_matches(href, "/stock", view="treemap", **filters), "Treemap tab loses active filters")
    page = fetch(base, href)
    parsed = Links(page)
    positive = [row for row in expected if row[1] > 0]
    total = sum(row[1] for row in positive)
    require(len(parsed.tiles) == len(positive), "Treemap does not cover all matching stocked items")
    require(
        'aria-label="Item stock results"' not in page
        and not any("bar-row" in classes for _, classes, _ in parsed.anchors),
        "The Stock treemap tab should display the treemap by itself",
    )
    for tile, (item, units, _, _) in zip(parsed.tiles, positive):
        dimensions = re.search(r"--width: ([0-9.]+)%; --height: ([0-9.]+)%", tile.get("style", ""))
        require(dimensions, f"Missing tile dimensions for {item}")
        width, height = map(float, dimensions.groups())
        unit_name = "item" if units == 1 else "items"
        require(
            query_matches(tile["href"], "/locations", item=item, portal=filters["portal"])
            and f" · {units:,} {unit_name} · " in tile.get("aria-label", "")
            and isclose(width * height / 10_000, units / total, abs_tol=2e-8),
            f"Treemap tile has the wrong quantity, area, or location link for {item}",
        )
    require(
        query_matches(named_link(parsed.anchors, "Table"), "/stock", **filters)
        and query_matches(named_link(parsed.anchors, "Bar chart"), "/stock", view="chart", **filters)
        and query_matches(named_link(parsed.anchors, "Export CSV"), "/stock.csv", **filters),
        "Treemap links lose active filters",
    )
    return len(parsed.tiles)


def check_stock(base, portal, stock, term=""):
    filters = {"portal": portal}
    if term:
        filters["q"] = term
    expected = [row for row in stock if term in row[0]]
    table = fetch(base, "/stock?" + urlencode(filters))
    table_links = Links(table).anchors
    require(
        'aria-label="Item stock results"' in table
        and not any("bar-row" in classes for _, classes, _ in table_links),
        "The default Stock view should display the table",
    )
    chart_href = named_link(table_links, "Bar chart")
    require(query_matches(chart_href, "/stock", view="chart", **filters), "Bar chart tab loses active filters")
    chart = fetch(base, chart_href)
    require('aria-label="Item stock results"' not in chart, "The Stock chart tab should display the chart by itself")
    chart_links = Links(chart).anchors
    back_href = named_link(chart_links, "Table")
    require(
        query_matches(back_href, "/stock", **filters) or query_matches(back_href, "/stock", view="table", **filters),
        "Table tab loses active filters",
    )
    bars = [(href, label) for href, classes, label in chart_links if "bar-row" in classes]
    require(len(bars) == len(expected), "Stock chart does not cover all matching items")
    for (href, label), (item, units, _, _) in zip(bars, expected):
        require(
            query_matches(href, "/locations", item=item, portal=portal)
            and label.rsplit(" ", 1)[-1] == f"{units:,}",
            f"Stock bar has the wrong quantity or location link for {item}",
        )
    csv_href = named_link(table_links, "Export CSV")
    require(
        query_matches(csv_href, "/stock.csv", **filters)
        and query_matches(named_link(chart_links, "Export CSV"), "/stock.csv", **filters),
        "Stock CSV link loses active filters",
    )
    exported = list(csv.reader(io.StringIO(fetch(base, csv_href))))
    require(
        exported == [["item_id", "units", "stacks", "containers"]]
        + [[str(value) for value in row] for row in expected],
        "Stock CSV quantities or filters differ from SQLite",
    )
    treemap_href = named_link(table_links, "Treemap")
    require(named_link(chart_links, "Treemap") == treemap_href, "Treemap links disagree between Stock tabs")
    tiles = check_treemap(base, treemap_href, filters, expected)
    return table_links, len(bars), tiles


def check_chest(base, database, portal, anchors):
    href = named_link(anchors, "View chest")
    params = parse_qs(urlsplit(href).query)
    container = params.get("container_id__exact", [""])[0]
    require(
        container.isascii() and container.isdigit()
        and query_matches(href, CHEST_VIEW, container_id__exact=container, waypoint__exact=portal),
        "Missing View chest link with a numeric container ID and the selected portal",
    )
    count = database.execute(
        "SELECT COUNT(*) FROM portal_full_chest_inventory WHERE waypoint=? AND container_id=?",
        (portal, int(container)),
    ).fetchone()[0]
    require(count > 0, "The View chest link has no matching rows in SQLite")
    html = fetch(base, href)
    row_label = "row" if count == 1 else "rows"
    require(
        re.search(fr"\b{count:,} {row_label}\b", html),
        f"The View chest page did not report its expected row count ({count})",
    )
    result = json.loads(fetch(base, CHEST_VIEW + ".json?" + urlsplit(href).query + "&_shape=objects"))
    require(
        result.get("filtered_table_rows_count") == count and result.get("rows"),
        f"The View chest endpoint did not return its expected rows ({count})",
    )
    require(
        all(row["container_id"] == int(container) and row["waypoint"] == portal for row in result["rows"]),
        "The View chest endpoint returned rows outside the requested container and portal",
    )
    return count


def verify(base, database):
    require(fetch(base, "/healthz").strip() == "ok", "Unexpected health response")
    units, item_types, occupied = database.execute(
        "SELECT COALESCE(SUM(count),0), COUNT(DISTINCT item_id), COUNT(*) FROM chest_items"
    ).fetchone()
    chest_blocks, known_blocks = database.execute(
        "SELECT COUNT(*), COALESCE(SUM(inventory_status IN ('stocked','empty')),0) FROM chests"
    ).fetchone()
    portals, radius, max_radius = database.execute(
        "SELECT COUNT(*), MIN(radius_blocks), MAX(radius_blocks) FROM portals"
    ).fetchone()
    require(portals > 0, "The snapshot has no portals")
    overview = fetch(base, "/dashboard")
    for label, number in (
        ("Items counted", units), ("Item types", item_types), ("Chest blocks", chest_blocks),
        ("Known free slots", 27 * known_blocks - occupied),
    ):
        require(
            re.search(fr"<dt>{label}</dt><dd>(?:<a [^>]+>)?{number:,}(?:</a>)?</dd>", overview),
            f"The overview should display {number:,} for {label}",
        )
    coverage = f"{radius}-block scan radius" if radius == max_radius else f"{radius}–{max_radius}-block scan radii"
    require(
        f"{portals} surveyed waypoints · {coverage}" in overview
        and "Items by portal" in overview and (not item_types or "Most abundant items" in overview),
        "The overview is missing scan coverage or inventory charts",
    )
    portal = database.execute("""
        SELECT p.name
        FROM portals AS p LEFT JOIN portal_full_chest_inventory AS v ON v.waypoint = p.name
        GROUP BY p.id
        ORDER BY COUNT(DISTINCT v.item_id) DESC, COUNT(DISTINCT v.chest_block_id) DESC, p.id
        LIMIT 1
    """).fetchone()[0]
    stock = database.execute("""
        SELECT item_id, SUM(count), COUNT(slot), COUNT(DISTINCT container_id)
        FROM portal_full_chest_inventory
        WHERE waypoint = ? AND item_id IS NOT NULL
        GROUP BY item_id
        ORDER BY SUM(count) DESC, item_id
    """, (portal,)).fetchall()
    anchors, bars, tiles = check_stock(base, portal, stock)

    if stock:
        item = stock[0][0]
        check_stock(base, portal, stock, item[:80])
        locations = next(
            (href for href, classes, _ in anchors
             if "bar-row" not in classes and query_matches(href, "/locations", item=item, portal=portal)),
            "",
        )
        require(locations, "Stock results are missing the item location link for the selected portal")
        chest_rows = check_chest(base, database, portal, Links(fetch(base, locations)).anchors)
    elif chest_blocks:
        storage = fetch(base, "/storage?" + urlencode({"portal": portal, "status": "all"}))
        chest_rows = check_chest(base, database, portal, Links(storage).anchors)
    else:
        chest_rows = 0
    print(f"Verified {portals} portals, {chest_blocks} chest blocks, {units:,} items, {bars} stock bars, and {tiles} treemap tiles")
    print(f"View chest returned {chest_rows} rows" if chest_rows else "The snapshot has no chest links to check")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", required=True, help="Root dashboard URL, including http:// or https://")
    parser.add_argument("--database", required=True, type=Path, help="SQLite source or bundled snapshot")
    args = parser.parse_args()
    url = urlsplit(args.url)
    if url.scheme not in ("http", "https") or not url.netloc or url.path not in ("", "/") or url.query or url.fragment:
        parser.error("--url must be the dashboard origin, such as http://127.0.0.1:8001")
    try:
        database_uri = args.database.expanduser().resolve().as_uri() + "?mode=ro"
        with closing(sqlite3.connect(database_uri, uri=True)) as database:
            verify(args.url.rstrip("/"), database)
    except (OSError, ValueError, sqlite3.Error) as error:
        parser.exit(1, f"Verification failed: {error}\n")


if __name__ == "__main__":
    main()
