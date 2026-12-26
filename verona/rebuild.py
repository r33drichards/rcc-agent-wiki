"""Standalone offline rebuild for the Verona handoff. Requires Python 3.11+.
Run from verona/ in a clean checkout. No network, game or credentials.
Optional --litematic requires nbtlib. Never run Python in optimized mode here.
"""
import argparse
from collections import Counter
import csv
from hashlib import sha256
import json
from math import ceil
from pathlib import Path
import sys

if not __debug__:
    raise SystemExit("Re-run without -O or PYTHONOPTIMIZE. Checks are required.")
import villa
import routing
import millplan
import loads

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "out"
NAMES = ("west", "mid", "east")
DOCKS = ((-25,1,18), (6,1,18), (25,1,18))
CHECK = json.loads((ROOT/"checkpoint.json").read_text(encoding="utf-8"))

def write(name, value, compact=False):
    text = json.dumps(value, separators=(",",":")) if compact else json.dumps(value, indent=2)
    (OUT/name).write_bytes((text+"\n").encode("utf-8"))

def table(name, headers, rows):
    with (OUT/name).open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(headers)
        w.writerows(rows)

def shape():
    b = villa.model()
    villa.prepare(b, 2)
    assert not b.light["dark"] and b.light["minimum"] >= 2
    for x,y,z in villa.BEDS:
        for i in range(8):
            for j in range(-2,4):
                for h in range(35 if i>=2 else 3):
                    assert b.get(x+i,h,z+j)==villa.AIR, (x+i,h,z+j)
    villa.test(b)
    rows = b.targets()
    assert (len(rows),len(b.retained),len(b.by_hand),len(b.blocks)) == (18571,176,11,18758)
    terrain = dict(villa.GROUND)
    terrain.update(villa.EQUIPMENT)
    for x,y,z in b.reused_lamps:
        terrain[x,z] = max(terrain[x,z],y+1)
    for x,y,z in DOCKS:
        terrain[x,z] = y
        terrain[x+1,z] = max(y,terrain[x+1,z])
    lanes = routing.balance_lanes(rows, docks=DOCKS, names=NAMES)
    write("placement.json", rows, True)
    write("pads.json", [[*p,b.get(*p)] for p in sorted(b.by_hand)])
    write("keepers.json", [[x,z,h] for (x,z),h in sorted(villa.EQUIPMENT.items())])
    write("lighting.json", b.light)
    write("survey.json", [[x,z,h] for (x,z),h in sorted(terrain.items())], True)
    assert set(b.by_hand) == {tuple(p[:3]) for p in CHECK["verified_pads"]+CHECK["ladder_mouths"]}
    for x,y,z,k in CHECK["verified_pads"]:
        assert b.get(x,y,z)==k
    route = routing.compile_jobs(rows, lanes, OUT/"routes", terrain=terrain, strict=True)
    assert not route["omitted"]
    millplan.compile_mill(OUT/"routes/manifest.json", OUT/"mill")
    return b, rows

def gap(feed, observed):
    """Require the correct item in every observed slot. Sparse slots are zero based."""
    missing=Counter()
    steps=[]
    assert all(str(int(i))==i and 0<=int(i)<len(feed) for i in observed)
    for i,(name,want) in enumerate(feed):
        held,have=observed.get(str(i),[name,0])
        assert held==name and type(have)==int and 0<=have<=want<=64, (i,held,have,name,want)
        if want>have:
            missing[name]+=want-have
            steps.append((i+1,name,have,want,want-have))
    return missing,steps

def plan(v, building, rows, jobs):
    who={}
    ids={tuple(q[:3]):i for i,q in enumerate(rows)}
    matched=[]
    next_cells={}
    side=Counter()
    side_clear=[]
    orders=[]
    batches=[]
    gaps={}
    later=Counter()
    present=Counter()
    for lane in NAMES:
        completed=CHECK["verified_through_ticket"][lane]
        for t,p,k in v.steps(lane):
            if k=="move":continue
            assert p not in who
            who[p]=(lane,t)
            if t<=completed:matched.append(ids[p])
        if lane in CHECK["temporary_covers"]:
            x,y,z,k,t=CHECK["temporary_covers"][lane]
            assert who[x,y,z]==(lane,t) and building.get(x,y,z)==k
    for lane,t,i,x,y,z,direction in CHECK["pending_slab_approaches"]:
        assert who[x,y,z]==(lane,t) and rows[ids[x,y,z]][3].endswith("_slab")
        side[lane,t]+=4
        for h in (y,y+1):
            side_clear.append((lane,t,i,x,h,z+1,direction))
    assert len(side_clear)==40
    assert len(matched)==CHECK["matching_targets"]
    assert sha256(",".join(map(str,sorted(matched))).encode()).hexdigest()==CHECK["matched_indices_sha256"]
    write("verified-indices.json",sorted(matched),True)
    assert len(who)==len(rows)
    table("Layers.csv",("x","y","z","block","states","assignment","ticket","historical_check"),(
        (*p,part.name,json.dumps(part.state(),sort_keys=True),*who.get(p,("native" if p in building.retained else "pad","")),
         "matched" if ids.get(p) in seen else "pad confirmed" if p in pads else "ladder" if p in mouths else
         "retained" if p in building.retained else "unverified")
        for seen,pads,mouths in [(set(matched),{tuple(p[:3]) for p in CHECK["verified_pads"]},set(map(tuple,CHECK["ladder_mouths"])))]
        for p,part in sorted(building.blocks.items(),key=lambda pair:(pair[0][1],pair[0][2],pair[0][0]))))
    for lane in NAMES:
        n=CHECK["next_load"][lane]
        f=CHECK["fuel_at_dock"][lane]
        queued=jobs["lanes"][lane]["loads"][n-1:]
        assert queued[0]["first"]==CHECK["verified_through_ticket"][lane]+1
        current=f["starting"]
        for j,load in enumerate(queued):
            first,last=load["first"],load["last"]
            moves=load["moves"]+sum(side[lane,t] for t in range(first,last+1))
            kind=f["kind"] if j==0 else ("dried_kelp_block" if load["load"]==2 else "charcoal")
            rate={"dried_kelp_block":200,"charcoal":80}[kind]
            required=max(0,ceil((moves+128-current)/rate))
            placed=f["qty"] if j==0 else 0
            count=max(placed,required)
            end=current+count*rate-moves
            assert end>=128
            batches.append((lane,load["load"],first,last,load["blocks"],moves,current,kind,placed,count-placed,end))
            current=end
            if j:
                later.update(load["raw"])
                continue
            assert placed>=required
            obs=CHECK["staged_zero_based"][lane]
            missed,remaining=gap(load["feed"],obs)
            gaps[lane]=dict(missed)
            assert gaps[lane]==CHECK["verified_feed_gaps"][lane]
            present.update(missed)
            orders.extend((lane,n,*p) for p in remaining)
            cells=v.required(lane,first,load["count"])
            extra={(x,y,z) for a,t,_,x,y,z,_ in side_clear if a==lane and first<=t<=last}
            next_cells[lane]=set(cells)|extra
            table(lane+"-preflight.csv",("x","y","z","first_ticket","purpose"),(
                (*p,*cells.get(p,("","side access"))) for p in sorted(next_cells[lane])))
    for l in NAMES:
        for r in NAMES:
            if l<r:assert not (next_cells[l]&next_cells[r])
    assert present==Counter(mud=1051,mangrove_log=396,bamboo=673)
    assert later==Counter(end_stone=2280,mud=1654,mangrove_log=1085,bamboo=1179,wheat=48,charcoal=11)
    table("To fill.csv",("lane","load","slot_one_based","item","observed","target","add"),orders)
    table("Side clearance.csv",("lane","ticket","placement","x","y","z","restore_facing"),side_clear)
    table("Movement.csv",("lane","load","first","last","blocks","corrected_moves","start_energy","item","already_loaded","projected_add","end_energy"),batches)
    summary=dict(survey_utc=CHECK["survey_utc"],matched=len(matched),routed=len(rows),
        remaining=len(rows)-len(matched),next_blocks=sum(b[4] for b in batches if b[1]==CHECK["next_load"][b[0]]),
        next_missing=gaps,next_total=dict(present),later_raw=dict(later),all_missing_raw=dict(present+later))
    write("remaining.json",summary)
    print(json.dumps(summary,indent=2))
    for name,expected in CHECK["sha256"].items():
        actual=sha256((OUT/name).read_bytes()).hexdigest()
        if actual!=expected:raise ValueError("Reference mismatch for "+name)
    print("PASS | Matched historical survey indices, the ordered inputs and all six route files.")
    return summary

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--litematic",action="store_true",help="Also write an optional Litematica overlay")
    args=parser.parse_args()
    if OUT.exists():
        raise SystemExit("Use a new working directory or move the previous out directory aside first.")
    OUT.mkdir(mode=0o700)
    building,rows=shape()
    import verify_routes as verify
    verify.confirm()
    jobs=loads.write()
    summary=plan(verify,building,rows,jobs)
    from viewer import render
    render(OUT,summary,CHECK,jobs)
    if args.litematic:
        from litematic import export
        print(export(building))
    print("Generated offline files in",OUT)
if __name__=="__main__":
    main()
