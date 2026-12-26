"""Offline checks against route files, local block observations and the desk layout.

The caller supplies observations. This module has no bridge or game connection.
"""
from __future__ import annotations
from pathlib import Path
from collections import defaultdict
from math import ceil
import csv
import re
import json
import zlib
HERE=Path(__file__).resolve().parent/"out"
ROUTE=HERE/"routes"
KEYS="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_+"
MOVE={"u":(0,1,0),"d":(0,-1,0),"n":(0,0,-1),"s":(0,0,1),"e":(1,0,0),"w":(-1,0,0)}
PLAN=json.loads((ROUTE/"manifest.json").read_text())["lanes"]
SEATS=[['H', 6, -6], ['1', 8, -6], ['2', 9, -6], ['3', 5, -3], ['4', 6, -3], ['5', 7, -3]]

def steps(lane,first=1,count=None):
    """Yield each planned move and placement in execution order, from the dock."""
    info=PLAN[lane]
    raw=(ROUTE/info["file"]).read_bytes()
    assert zlib.adler32(raw)==info["checksum"]
    header,*lines=raw.decode("ascii").splitlines()
    kind,name,lo,hi,x,y,z,reserve,n,*palette=header.split()
    assert kind=="--V1" and name==lane and int(n)==len(lines)
    dock=tuple(map(int,(x,y,z)))
    assert dock==tuple(info["dock"])
    if count is None:count=len(lines)-first+1
    if not 1<=first<=first+count-1<=len(lines):
        raise ValueError("Choose whole batches from 1 through "+str(len(lines)))
    for batch in range(first,first+count):
        i,m,p,code=lines[batch-1].split()
        assert int(i[2:])==batch
        at=dock
        moves=places=0
        for material,move,number in re.findall(r"p([a-zA-Z0-9_+])|([udnsew])(\d*)",code):
            if material:
                key=palette[KEYS.index(material)]
                places+=1
                yield batch,(at[0],at[1]-1,at[2]),key
            else:
                for _ in range(int(number or 1)):
                    at=tuple(a+b for a,b in zip(at,MOVE[move]))
                    moves+=1
                    if at!=dock:
                        yield batch,at,"move"
        assert at==dock and moves==int(m) and places==int(p)

def required(lane,first=1,count=None):
    """Local (x,y,z) cells and the earliest reason they are needed, excluding the dock."""
    needed={}
    planned=set()
    for batch,at,key in steps(lane,first,count):
        if at in planned:raise ValueError(("route meets earlier target",batch,at))
        needed.setdefault(at,(batch,key))
        if key!="move":planned.add(at)
    return needed

def issues(lane,observed,first=1,count=None):
    """Return every missing or obstructed cell. Use local triples as dict keys.

    Values are block names. Include explicit 'air' samples. Matching pre-built
    targets are reported too, since they can leave surplus material in a turtle.
    """
    alert=[]
    for pos,(batch,reason)in required(lane,first,count).items():
        current=observed.get(pos)
        if current is not None:
            current=str(current).removeprefix("minecraft:")
        if current not in ("air","cave_air"):
            alert.append((batch,pos,reason,current))
    return alert

def loads(lane):
    """Exact double-chest order and charcoal costs with and without carried fuel."""
    info=PLAN[lane]
    fuel=0
    for n,entry in enumerate(info["double"],1):
        batch=info["batches"][entry["first"]-1:entry["last"]]
        assert [p for b in batch for p in b["feed"]]==entry["feed"]
        moves=sum(t["moves"] for t in batch)
        charcoal=max(0,ceil((moves+128-fuel)/80))
        start=fuel
        fuel+=charcoal*80-moves
        assert 128<=fuel<=207
        yield dict(lane=lane,load=n,first=entry["first"],count=entry["count"],
                   slots=entry["slots"],blocks=entry["blocks"],moves=moves,
                   starting_fuel=start,add_charcoal=charcoal,ending_fuel=fuel,
                   charcoal_from_empty=entry["coal"])

def confirm():
    slots={(x,y,z) for label,x,z in SEATS for y in (0,1)}
    assert len(slots)==12
    assert len({label for label,x,z in SEATS})==6
    heights={(x,z):h for x,z,h in json.loads((HERE/"keepers.json").read_text())}
    protected=slots | {(x,y,z)for (x,z),h in heights.items()for y in range(h)}
    hands={tuple(p[:3]) for p in json.loads((HERE/"pads.json").read_text())}
    stock=[]
    expected={(x,y,z):block for x,y,z,block,_ in json.loads((HERE/"placement.json").read_text())}
    for lane in PLAN:
        cells=required(lane)
        assert not (set(cells)&(protected|hands))
        for _,p,kind in steps(lane):
            if kind!="move":
                assert expected.pop(p)==kind.split(":",1)[0]
        print(lane,len(cells),"unique cells,",len(list(loads(lane))),"loads")
        assert not issues(lane,{p:"air" for p in cells})
        stock.extend(loads(lane))
    assert not expected
    with (HERE/"Shift fuel.csv").open("w",newline="")as out:
        writer=csv.DictWriter(out,fieldnames=list(stock[0]))
        writer.writeheader()
        writer.writerows(stock)
    print("All six computer positions and their upper modems are clear.")
