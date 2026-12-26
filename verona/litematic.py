"""Lossless Java 1.21.1 Litematica export. No inventories or transient entities."""
from villa import *
BASE=Path(__file__).resolve().parent/"out"
import time

def state(b,p,q):
    x,y,z=p
    props=q.state()
    if q.name.endswith(("_stairs","_slab","_fence")):
        props["waterlogged"]="false"
    if q.name.endswith("_stairs"):
        # Flights change direction at full-block landings.
        for dx,dz in DIRECTION.values():
            adj=b.blocks.get((x+dx,y,z+dz))
            if adj and adj.name.endswith("_stairs"):
                p1,p2=props["facing"],adj.state()["facing"]
                assert (p1 in ("north","south"))==(p2 in ("north","south"))
        props["shape"]="straight"
    if q.name==FENCE:
        for d,(dx,dz) in DIRECTION.items():
            other=b.get(x+dx,y,z+dz)
            solid=other not in (AIR,LIGHT,MUD) and not other.endswith(("_stairs","_slab"))
            props[d]=str(solid).lower()
    return q.name,tuple(sorted(props.items()))

def export(b):
    import nbtlib as tag
    from itertools import chain
    points=b.blocks
    low=tuple(map(min,zip(*points)))
    high=tuple(map(max,zip(*points)))
    w,h,d=size=tuple(hi-lo+1 for hi,lo in zip(high,low))
    volume=w*h*d
    palette={(AIR,()):0}
    indices=[0]*volume
    for p,q in sorted(points.items()):
        x,y,z=(v-o for v,o in zip(p,low))
        index=(y*d+z)*w+x
        assert indices[index]==0
        indices[index]=palette.setdefault(state(b,p,q),len(palette))
    bits=max(2,(len(palette)-1).bit_length())
    mask=(1<<64)-1
    words=[0]*math.ceil(volume*bits/64)
    for i,value in enumerate(indices):
        j,k=divmod(i*bits,64)
        words[j]|=(value<<k)&mask
        if k+bits>64:
            words[j+1]|=value>>(64-k)
    words=[w if w<1<<63 else w-(1<<64) for w in words]
    def xyz(p):
        return tag.Compound({k:tag.Int(v) for k,v in zip("xyz",p)})
    def block(v):
        item,props=v
        entry=tag.Compound({"Name":tag.String("minecraft:"+item)})
        if props:
            entry["Properties"]=tag.Compound({k:tag.String(a) for k,a in props})
        return entry
    region=tag.Compound({
        "Position":xyz((0,0,0)),
        "Size":xyz(size),
        "BlockStatePalette":tag.List[tag.Compound]([block(a)for a in palette]),
        "BlockStates":tag.LongArray(words),
        **{k:tag.List[tag.Compound]() for k in ("Entities","TileEntities","PendingBlockTicks","PendingFluidTicks")},
    })
    now=tag.Long(int(time.time()*1000))
    meta=tag.Compound({
        "Name":tag.String("Verona · Della Torre"),
        "Author":tag.String("Verona plan"),
        "Description":tag.String("Palladio II.III, plate VII. Front faces south. Local minimum "+str(low)+". Utility machinery excluded."),
        "EnclosingSize":xyz(size),"RegionCount":tag.Int(1),
        "TimeCreated":now,"TimeModified":now,"TotalBlocks":tag.Int(len(points)),
        "TotalVolume":tag.Int(volume),"PreviewImageData":tag.IntArray([]),
    })
    data=tag.File({"Version":tag.Int(6),"SubVersion":tag.Int(1),"MinecraftDataVersion":tag.Int(3955),
                   "Metadata":meta,"Regions":tag.Compound({"Verona":region})},gzipped=True)
    path=BASE/"Verona.litematic"
    data.save(path)
    # Independent decode and compare every cell, including air and word boundaries.
    read=tag.load(path)
    r=read["Regions"]["Verona"]
    decoded=[int(q)&mask for q in r["BlockStates"]]+[0]
    states=[(str(e["Name"])[10:],tuple(sorted((k,str(v))for k,v in e.get("Properties",{}).items()))) for e in r["BlockStatePalette"]]
    assert states==list(palette)
    count=0
    for i in range(volume):
        k,r=divmod(i*bits,64)
        value=((decoded[k]|decoded[k+1]<<64)>>r)&((1<<bits)-1)
        assert value==indices[i]
        count+=bool(value)
    assert count==int(read["Metadata"]["TotalBlocks"])==len(points)
    return {"bounds":[low,high],"size":size,"states":len(states),"volume":volume,"blocks":count}
