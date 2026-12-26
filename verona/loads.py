"""Derive ordered raw slots for the nine Verona shifts. No game or network I/O."""
from collections import Counter
import csv
import json
from pathlib import Path
import zlib

HERE = Path(__file__).resolve().parent / "out"
VERONA = HERE
MILL = HERE / "mill"

def counts(rows):
    total = Counter()
    for k, count in rows:
        assert 1 <= count <= 64
        total[k] += count
    return total


def compact(feed):
    """Only coalesce adjacent entries. A later group of the same item stays put."""
    out = []
    for k, count in feed:
        if out and out[-1][0] == k:
            used = min(64 - out[-1][1], count)
            out[-1][1] += used
            count -= used
        if count:
            out.append([k, count])
    return out


def checked(root, info):
    data = (root / info["file"]).read_bytes()
    assert zlib.adler32(data) == info["checksum"], info["file"]
    return data


def jobs():
    routes = json.loads((VERONA / "routes/manifest.json").read_text())["lanes"]
    mills = json.loads((MILL / "mill.json").read_text())["lanes"]
    with (VERONA / "Shift fuel.csv").open(newline="") as f:
        schedule = {(x["lane"], int(x["load"])): {k: int(n) for k, n in x.items()
                    if k != "lane"} for x in csv.DictReader(f)}
    assert len(schedule) == 9
    product = dict(lanes={}, raw=Counter(), movement_charcoal=0, blocks=0, moves=0, tickets=0)
    for lane, route in routes.items():
        mill = mills[lane]
        assert mill["mason_checksum"] == route["checksum"]
        checked(VERONA / "routes", route)
        checked(MILL, mill)
        assert len(route["batches"]) == len(mill["batches"])
        for b, r in zip(mill["batches"], route["batches"]):
            assert b["index"] == r["index"] and b["blocks"] == r["blocks"] == sum(b["items"].values())
            assert b["output"] == r["feed"] == sorted(r["feed"], key=lambda row: row[0])
            assert counts(b["output"]) == r["items"] == b["items"] and len(b["output"]) <= 15
            assert counts(b["feed"]) == b["raw"] and len(b["feed"]) == b["feed_slots"]
        x, y, z = route["dock"]
        assert y == 1 and z == 18 and route["facing"] == "N"
        plan = dict(mason_checksum=route["checksum"], mill_checksum=mill["checksum"],
                    mill_job=mill["job"], dock=route["dock"], raw=Counter(), spare=Counter(), loads=[])
        spent, fuel, finished = 0, 0, 0
        for i, sh in enumerate(route["double"], 1):
            row = schedule.pop((lane, i))
            first, last, count = row["first"], sh["last"], row["count"]
            assert first == sh["first"] == finished + 1 and last == first + count - 1
            assert count == sh["count"] and row["slots"] == sh["slots"]
            batches = mill["batches"][first-1:last]
            moves = sum(r["moves"] for r in route["batches"][first-1:last])
            assert row["blocks"] == sum(b["blocks"] for b in batches)
            assert moves == row["moves"] and fuel == row["starting_fuel"]
            assert (moves + 128 + 79 - fuel) // 80 == row["add_charcoal"]
            assert (moves + 128 + 79) // 80 == row["charcoal_from_empty"]
            fuel += 80 * row["add_charcoal"] - moves
            assert fuel == row["ending_fuel"] and fuel >= 128
            spent += row["add_charcoal"]
            feed = [v for b in batches for v in b["feed"]]
            packed = compact(feed)
            assert len(feed) <= 54 and counts(packed) == counts(feed)
            spare = sum((Counter(b["spare"]) for b in batches), Counter())
            plan["spare"].update(spare)
            plan["raw"].update(counts(feed))
            assert sum((v+63)//64 for v in plan["spare"].values()) <= 27
            mill_args = f'MILLID {mill["job"]} {first} {mill["checksum"]} {count}'
            mason_args = f'MASONID {lane} N {route["checksum"]} {count} {first}'
            item = dict(lane=lane, load=i, first=first, count=count, last=last,
                        blocks=row["blocks"], moves=moves, raw_slots=len(feed),
                        compact_slots=len(packed), starting_fuel=row["starting_fuel"],
                        add_charcoal=row["add_charcoal"], ending_fuel=fuel,
                        charcoal_from_empty=row["charcoal_from_empty"],
                        mill_check="mill check "+mill_args, mill_run="mill run "+mill_args,
                        mason_check="mason check "+mason_args, mason_go="mason go "+mason_args,
                        raw=counts(feed), feed=feed, compact=packed, spare=spare,
                        ticket_by_slot=[b["index"] for b in batches for _ in b["feed"]])
            plan["loads"].append(item)
            finished = last
        assert finished == len(mill["batches"])
        plan["movement_charcoal"] = spent
        product["lanes"][lane] = plan
        product["blocks"] += route["blocks"]
        product["moves"] += route["moves"]
        product["tickets"] += finished
        product["movement_charcoal"] += spent
        product["raw"].update(plan["raw"])
    assert not schedule and product["tickets"] == 29 and product["blocks"] == 18571
    return product


def csvrows(name, rows):
    with (HERE / name).open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def write():
    data = jobs()
    (HERE / "loads.json").write_text(json.dumps(data, indent=2)+"\n")
    order, tasks, raw = [], [], []
    for lane, plan in data["lanes"].items():
        for row in plan["loads"]:

            tasks.append({k: v for k, v in row.items() if isinstance(v, (int, str))})
            for i, (name, n) in enumerate(row["feed"]):
                order.append(dict(lane=lane, load=row["load"], slot=i+1, ticket=row["ticket_by_slot"][i],
                                  material=name, count=n))
            raw.append(dict(lane=lane, load=row["load"], **{k: row["raw"].get(k, 0)
                            for k in sorted(data["raw"])}, movement_charcoal=row["add_charcoal"]))
    csvrows("Load order.csv", order)
    csvrows("Nominal jobs.csv", tasks)
    csvrows("Nominal amounts.csv", raw)
    return data
