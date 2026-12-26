"""Della Torre in Verona, Book II, chapter III, plate VII.
Every coordinate is local to the building. There is no connection to Minecraft.
The compressed plinth depth rows run north to south, west to east within each row.
"""
from __future__ import annotations
from collections import Counter, defaultdict, deque
from dataclasses import dataclass
from itertools import product
from pathlib import Path
import csv
import json
import math

SIDES = (-1, 1)
DIRECTION = {"north": (0,-1), "east": (1,0), "south": (0,1), "west": (-1,0)}
COBBLE = "cobblestone"
COBBLE_STEP = "cobblestone_stairs"
CREAM = "end_stone"
BRICK = "end_stone_bricks"
STEP = "end_stone_brick_stairs"
SHELF = "end_stone_brick_slab"
BAMBOO = "bamboo_planks"
MUD = "mud"
FRESCO = "mud_bricks"
WOOD = "mangrove_planks"
LOG = "mangrove_log"
FENCE = "mangrove_fence"
ROOF = "mangrove_slab"
STAIR = "mangrove_stairs"
LIGHT = "torch"
AIR = "air"

# One landing behind the principal stair, and a return stair in each south bay.
# Each record is the lower threshold, the sign of the outbound flight, then
# the two parallel axes. Boundary walls are separate.
FLIGHTS = ((-3, 1, -13, -15), (-20, -1, 10, 12), (20, 1, 10, 12))
BEDS = ((-19,0,5), (10,0,5))
EQUIPMENT = (
    {(x,-6):3 for x in range(5,16)}
    | {(13,-3):3}
    | {(x,z):2 for x in range(-9,-4) for z in range(-6,-2)}
    | {(-4,-6):2}
)

def interval(a,b):
    return range(min(a,b),max(a,b)+1)

def rect(x1,x2,z1,z2):
    return product(interval(x1,x2),interval(z1,z2))

def in_claim(x,z):
    return abs(x)<=37 and abs(z)<=18

DEPTH_ROWS = (
    "666555555544444433333322222222222211222222222333334444444555555555555555666",
    "665555555444444333333222222111111111111222222233333444444455555555555555555",
    "665555555444444333332222221111111111111111222222333344444445555555555555555",
    "655555554444443333322222211111111111111111112222233334444444555555555555555",
    "555555554444443333222222111111111111111111111222223333344444445555555555555",
    "555555544444433332222221111111111111111111111122222333334444444455555555555",
    "555555544444433332222211111111111111111111111112222233333444444444555555555",
    "555555444444333322222111111111111111111111111112222233333344444444455555555",
    "555555444444333222221111111001111111111111111111222223333334444444444555555",
    "555554444444333222211111110000000000000000001111122222333333344444444445555",
    "555554444443332222111111100000000000000000001111112222233333334444444444555",
    "555544444433332222211111110000000000000000000111112222223333333444444444455",
    "555444444433332222211111110000000000000000000111111222222333333344444444445",
    "554444444333332222211111111000000000000000000111111222222333333334444444445",
    "544444443333332222221111111000000000000000000111111122222233333333444444444",
    "444444433333332222221111111000000000000000000111111122222223333333444444444",
    "444444333333332222222111111110000000000000000111111112222223333333344444444",
    "444444333333332222222111111111111000000000000111111112222222333333344444444",
    "444443333333332222222211111111111100000000000011111111222222233333334444444",
    "444443333333332222222211111111111111111000001111111112222222233333334444444",
    "444443333333322222222111111111111111111111111111111222222222233333334444444",
    "444443333333222222222111111111111111111111111111112222222222233333333444444",
    "444443333333222222222111111111111111111111111111122222222222333333333444444",
    "444443333332222222222111111111111111111111111111222222222222333333333444444",
    "444443333332222222222111111111111111111111111112222222222222333333333444444",
    "444443333322222222222111111111111111111111111122222333332222333333333444444",
    "444443333322222222222111111111111111111111111122223333333322333333333344444",
    "444444333332222222222111111111111111111111111122223333333332333333333444444",
    "544444433333322222222111111111111111111111111222233333333333333333333444444",
    "554444443333332222222111111111111111111111111222233333333333333333333444444",
    "555444444433333222222111111111111111111111111222233433333333333333334444444",
    "555554444444333322222211111111111111111111111222333443333333333333334444444",
    "555555544444433322222211111111111111111111111222333444333333333333344444444",
    "555555555544443332222211111111111111111111111222334444433333333333344444444",
    "655555555555443332222221111111111111111111112222334444433333333333444444444",
    "655555555555544333222222211111111111111111112222334444443333333344444444444",
    "665555555555544433322222221111111111111111112223334444444433344444444444445",
)
assert len(DEPTH_ROWS)==37 and all(len(r)==75 for r in DEPTH_ROWS)
GROUND = {(i-37,j-18):-int(d,16) for j,r in enumerate(DEPTH_ROWS) for i,d in enumerate(r)}
OLD_LIGHTS = set([(-36, -4, 0), (-36, -4, 9), (-33, -5, -18), (-30, -4, -9), (-30, -4, 12), (-18, -2, -12), (-18, -2, -3), (-18, -2, 3), (-18, -2, 15), (-9, -1, 3), (-3, -1, -15), (-3, -1, 12), (6, -1, -15), (12, -3, 18), (12, -1, 3), (15, -4, 18), (15, -3, -12), (18, -2, 0), (30, -5, -18), (30, -4, -9), (30, -3, 0), (30, -3, 12), (33, -4, 12)])

@dataclass(frozen=True)
class Part:
    name: str
    section: str
    props: tuple = ()

    def state(self):
        return dict(self.props)

class Building:
    def __init__(self):
        self.blocks = {}
        self.retained = set()
        self.by_hand = set()
        self.walks = []
        self.section = None

    def add(self,x,y,z,k, **props):
        p = (x,y,z)
        assert all(type(i)==int for i in p) and abs(x)<=37 and abs(z)<=17 and -16<=y<32,p
        assert self.section and k!=AIR
        if k.endswith("_stairs"):
            assert props.get("facing") in DIRECTION, (p,props)
            props.setdefault("half","bottom")
        if k.endswith("_slab"):
            assert props.get("type") in ("top","bottom"),(p,props)
        if k.endswith("_log"):
            props.setdefault("axis","y")
        part = Part(k,self.section,tuple(sorted(props.items())))
        if p in self.blocks:
            old = self.blocks[p]
            assert (old.name,old.props)==(part.name,part.props), (p,old,part)
            return
        assert y>=GROUND[x,z] or (y==-1 and k==CREAM), (p,k,GROUND[x,z])
        self.blocks[p]=part
        if y<GROUND[x,z]:
            self.retained.add(p)

    def exists(self,x,y,z):
        return (x,y,z) in self.blocks

    def get(self,x,y,z):
        if (x,y,z) in self.blocks:
            return self.blocks[x,y,z].name
        return CREAM if y<GROUND.get((x,z), -99) else AIR

    def replace(self,x,y,z,k,**props):
        assert (x,y,z) not in self.retained
        self.blocks.pop((x,y,z),None)
        self.add(x,y,z,k,**props)

    def slab(self,x,y,z,k=SHELF):
        half = "top" if self.get(x,y-1,z)==AIR else "bottom"
        self.add(x,y,z,k,type=half)

    def targets(self):
        return [(*p,q.name,q.state()) for p,q in sorted(self.blocks.items(),key=lambda item:(item[0][1],item[0][2],item[0][0]))
                if p not in self.retained and p not in self.by_hand]

    def floors(self):
        """A fully filled rock socle avoids dark, sealed pockets underneath."""
        self.section = "Plinth"
        for x,z in rect(-37,37,-16,17):
            a = abs(x)
            if not footprint(a,z):
                continue
            bottom = GROUND[x,z]
            flight = 5<=z<=7 and a>=34
            surface = 33-a if flight else -1
            assert surface>=bottom-1
            for y in range(bottom,surface):
                self.add(x,y,z,COBBLE)
            if flight:
                self.add(x,surface,z,COBBLE_STEP, facing="east" if x<0 else "west")
            elif z==17:
                self.add(x,-1,z,STEP,facing="north")
            else:
                self.section = "Pavement"
                self.add(x,-1,z,CREAM if bottom==0 else tile(a,z,-1))
                self.section = "Plinth"

        # Utility foundations are set by hand before equipment reaches the room.
        self.section="Service pads"
        for (x,z),height in EQUIPMENT.items():
            for y in range(GROUND[x,z],0):
                self.replace(x,y,z,COBBLE)
                self.by_hand.add((x,y,z))
        self.section = "Gallery deck"
        for x,z in rect(-35,35,-16,16):
            a = abs(x)
            if not footprint(a,z) or gallery_open(a,z) or void(x,z):
                continue
            if any(z in interval(f,t) and (x-base)*s in range(1,7) for base,s,f,t in FLIGHTS):
                continue
            self.add(x,9,z,tile(a,z,9))

    def rooms(self):
        # The rear row is a single enfilade punctuated by the central stair.
        self.section = "Rooms"
        for x,z in rect(-35,35,-16,16):
            a=abs(x)
            if not wall(a,z):
                continue
            for level in (0,10):
                for h in range(9):
                    y=level+h
                    p = aperture(a,z,h,level,x)
                    if p=="pass":
                        continue
                    if p=="lattice":
                        self.add(x,y,z,FENCE)
                        continue
                    self.add(x,y,z,wall_tile(a,z,h,p))
        # Project the sills over the south colonnade, with upper square lights.
        self.section="Window sills"
        for side in SIDES:
            for a in (9,13,21,25):
                for y in (0,10):
                    self.slab(a*side,y,14)
            for y in (0,10):
                for a in (15,19,23,25,31):
                    # External north wall, over the lower terrain.
                    self.slab(a*side,y,-9)
                for a in (8,):
                    self.slab(a*side,y,-17)
                for z in (-4,2,12):
                    self.slab(36*side,y,z)

    def peristyle(self):
        # Two orders face each court. The four inner supports carry the vault.
        self.section="Hall"
        for side in SIDES:
            for z in (3,10):
                for y in range(9):
                    self.add(side*4,y,z,BRICK if y in (0,7,8) else CREAM)
                for dx,dz in DIRECTION.values():
                    self.slab(side*4+dx,8,z+dz)
            for z in (3,5,8,10):
                for level in (0,10):
                    for h in range(9):
                        self.add(side*7,level+h,z,BRICK if h in (0,7,8) else CREAM)
                    for s in SIDES:
                        self.slab(side*7+s,level+8,z)
        # Stone ribs crossing the centre, timber coffers in the vault.
        self.section="Vault"
        for x,z in rect(-6,6,1,12):
            a=abs(x)
            ribs = z in (3,10) or a==4
            spring = (a in (0,1,2,3) and z in (1,12)) or (a==6 and 4<=z<=9)
            if self.exists(x,8,z):
                continue
            if ribs:
                self.add(x,8,z,BRICK)
            elif spring:
                self.slab(x,8,z)
            elif z in (4,9) and a<=3 or a==3 and 5<=z<=8:
                self.slab(x,8,z,ROOF)
        for x,z in rect(-3,3,4,9):
            if (abs(x),z) in [(2,5),(2,8)]:
                self.slab(x,8,z)

    def facade(self):
        self.section="Loggia"
        for side in SIDES:
            for level in (0,10):
                for a in (7,11,15,19,23):
                    for h in range(9):
                        self.add(side*a,level+h,15,BRICK if h in (0,7,8) else CREAM)
                    for dx in (-1,1):
                        self.slab(side*(a+dx),level+7,15)
                    self.slab(side*a,level+7,16)
                for a in range(7,27):
                    if not self.exists(side*a,level+8,15):
                        self.add(side*a,level+8,15,BRICK if a%4==1 else WOOD)
                    self.slab(side*a,level+8,16)
                # The paired corner supports continue through the south portico.
                for h in range(9):
                    self.add(side*4,level+h,15,BRICK if h in (0,7,8) else CREAM)
                for dx in (-1,1):
                    self.slab(side*(4+dx),level+7,15)
                self.slab(side*4,level+7,16)
                for a in (1,2,3,4,5,6):
                    if not self.exists(side*a,level+8,15):
                        self.add(side*a,level+8,15,BRICK)
                for a in range(1,7):
                    self.slab(side*a,level+8,16)
                # Rusticated jambs and the lintel framing the tall central gate.
                for h in range(6):
                    self.add(side*2,level+h,14,BRICK if h in (0,5) else WOOD)
                for a in range(1,4):
                    self.add(side*a,level+6,14,BRICK)
                    if a<3:
                        self.slab(side*a,level+7,14)
                if level==0:
                    # Each pair of recesses holds a small block sculpture.
                    for a in (3,5):
                        self.add(side*a,4,14,BRICK)
                        self.add(side*a,5,14,FENCE)
                        if a==5:
                            self.add(side*a,6,14,CREAM)
            for a in range(7,27):
                self.add(side*a,10,16,FENCE)
                if a>=10:
                    self.add(side*a,0,16,FENCE)
            for a in range(1,7):
                self.add(side*a,10,16,BRICK if a in (4,6) else FENCE)
        for y in (0,10):
            self.add(0,y+6,14,BRICK)
            self.slab(0,y+7,14)
            self.add(0,y+8,15,BRICK)
            self.slab(0,y+8,16)
        self.add(0,10,16,FENCE)

    def stairs(self):
        """A double ascent with the eye of the oval open to the ceiling."""
        self.section="Oval stair"
        for side in SIDES:
            outward = "west" if side<0 else "east"
            inward = "east" if side<0 else "west"
            steps = [(side,0,-1,outward),(2*side,1,-1,outward),(3*side,1,-1,None)]
            steps += [(3*side,n, -n,"north") for n in range(2,8)]
            steps += [(3*side,7,-8,None),(2*side,8,-8,inward),(side,9,-8,inward)]
            for x,y,z,facing in steps:
                if y:
                    for level in range(0 if y<=3 else y-1,y):
                        self.add(x,level,z,BRICK if y<=3 else WOOD)
                if facing:
                    self.add(x,y,z,STEP,facing=facing)
                else:
                    self.add(x,y,z,BRICK)
            for n in range(2,8):
                self.add(2*side,n-1,-n,WOOD)
                self.add(2*side,n,-n,FENCE)
            self.add(side,1,-2,FENCE)
            self.add(side,0,-2,BRICK)
            self.add(side,9,-7,BRICK)
            self.add(side,10,-7,FENCE)
        self.add(0,9,-7,BRICK)
        self.add(0,10,-7,FENCE)
        # Small dog-leg stairs have a full landing at the turn and no jumps.
        self.section="Return stairs"
        for base,s,z0,z1 in FLIGHTS:
            out = "east" if s==1 else "west"
            back = "west" if s==1 else "east"
            for i in range(1,6):
                for z,y,f in ((z0,i-1,out),(z1,10-i,back)):
                    x=base+s*i
                    if y:
                        for h in range(0 if y<4 else y-1,y):
                            self.add(x,h,z,WOOD)
                    self.add(x,y,z,STAIR,facing=f)
                # A solid dividing string topped by railings.
                x=base+s*i
                z=(z0+z1)//2
                for y in range(i-1,11-i):
                    self.add(x,y,z,LOG if i in (1,5) else WOOD)
                self.add(x,11-i,z,FENCE)
            for z in interval(z0,z1):
                self.add(base+s*6,4,z,WOOD)

    def rails(self):
        self.section="Balustrades"
        for side in SIDES:
            for a,z in rect(8,26,1,12):
                x=side*a
                if not self.exists(x,9,z):
                    continue
                edge=any(gallery_open(a+dx,z+dz) for dx,dz in DIRECTION.values())
                if edge:
                    self.add(x,10,z,FENCE)
            # A secure return along the open stairwell without blocking either landing.
            for a in range(21,27):
                self.add(side*a,10,9,FENCE)
                h=min(4,a-21)
                self.add(side*a,h,9,WOOD)
                self.add(side*a,h+1,9,FENCE)
            for z in range(5,8):
                self.add(side*35,10,z,FENCE)
                if z!=6:
                    self.add(side*27,10,z,FENCE)
            for a in range(28,35):
                if not self.exists(side*a,10,4) and a!=31:
                    self.add(side*a,10,4,FENCE)
        # The north raised service well has a return through the two back rooms.
        for x in range(-2,4):
            if not self.exists(x,10,-12):
                self.add(x,10,-12,FENCE)
        self.add(-3,10,-13,FENCE)
        self.add(-3,10,-14,FENCE)
        # The long front arcade stops at the two corner towers.
        for side in SIDES:
            for z in (10,11):
                self.add(side*20,10,z,FENCE)


    def roof(self):
        """Intersecting shallow hipped sheets and the pedimented central hall."""
        self.section="Eaves"
        heights={}
        def roofbox(w,e,n,s,gable=False):
            for x,z in rect(w,e,n,s):
                d=min(x-w,e-x) if gable else min(x-w,e-x,z-n,s-z)
                heights[x,z]=max(heights.get((x,z),0),d)
        roofbox(-36,36,-9,1)
        roofbox(-14,14,-17,-7)
        for side in SIDES:
            w,e=sorted((26*side,36*side))
            roofbox(w,e,-9,5)
            roofbox(w,e,7,17)
            w,e=sorted((6*side,28*side))
            roofbox(w,e,12,16)
        roofbox(-8,8,-2,16,True)
        for (x,z),d in heights.items():
            edge=any((x+dx,z+dz) not in heights for dx,dz in DIRECTION.values())
            if abs(x)>=27 and z==6:
                continue
            self.section="Eaves"
            # The roof edge projects over the entablature.
            self.add(x,19,z,BRICK if edge else WOOD)
            self.section="Roof"
            if d>0:
                for h in range(d//2):
                    if abs(x)<=7 and z in (15,16,-2):
                        k=CREAM if z==16 else BRICK
                    else:
                        k=WOOD
                    self.add(x,20+h,z,k)
                if d%2:
                    self.slab(x,20+d//2,z,ROOF)
        self.section="Pediment"
        for x in range(-7,8):
            a=abs(x)
            v=8-a
            top=19+v//2
            for y in range(20,top+1):
                if y==top:
                    k=BRICK
                elif a==0 and y==21:
                    k=BRICK
                else:
                    k=FRESCO if a<3 else CREAM
                self.replace(x,y,16,k)
            if v%2:
                self.replace(x,20+v//2,16,SHELF,type="bottom")
            self.slab(x,19,17)
        for side in SIDES:
            # Slim tower attic lights beneath the end hipped roof.
            self.replace(31*side,19,16,MUD)
            self.replace(31*side,19,17,BRICK)


def footprint(a,z):
    return (a<=13 and -16<=z<-8) or (a<=35 and -8<=z<=16) or (a<=7 and z==17) or (a<=37 and 5<=z<=7)

def gallery_open(a,z):
    if not 10<=a<=24:
        return False
    return 3<=z<=(6 if a>=20 else 9)

def void(x,z):
    a=abs(x)
    return (a<=3 and -7<=z<=-1) or (1<=a<=3 and z==-8)

def wall(a,z):
    if z==-16 and a<=13 or a in (4,13) and -16<=z<=-8 or z==-12 and a<=4:
        return True
    if z in (-8,0) and a<=35:
        return True
    if -8<z<0 and a in (4,16,22,27,35):
        return True
    if 0<z<=4 or 8<=z<=16:
        if a in (27,35):
            return True
        if z in (4,8,16) and 27<=a<=35:
            return True
    return z==13 and a<=27

def aperture(a,z,h,level,x):
    if z==-8 and a<=3:
        if not level and (a==0 and h<4 or a==3 and h>=6 or a==2 and h>=7 or a==1 and h>=8):
            return "pass"
        if level and a<=2 and h<5-a:
            return "pass"
    gates = (
        a==4 and z in (-10,) or
        x==-4 and ((not level and z==-13) or (level and z==-15)) or
        z==-8 and a==8 or
        -8<z<0 and a in (16,22,27) and z==-4 or
        z==-6 and a==4 and not level or
        z==0 and ((a<=1 and not level) or a in (5,31)) or
        z in (4,8) and a==31 or
        a==27 and (z==2 or z==10 and not level or z==14) or
        z==13 and a in (5,17)
    )
    if gates and h<4:
        return "pass"
    if z==13 and a<=1 and h<6:
        return "pass"
    tall=(
        z==-16 and a in (8,) or
        a==13 and z==-12 or
        z==-8 and a in (15,19,23,25,31) or
        a==35 and z in (-4,2,12) or
        z==0 and a in (0,10,14,19,25) or
        z==13 and a in (9,13,21,25) or
        z==16 and a==31
    )
    if tall and 1<=h<=3:
        return "lattice" if h==1 else "pass"
    if z==16 and a==31 and not level and h==0:
        return "lattice"
    if z==0 and a==0 and level and h==0:
        return "lattice"
    if (z==13 and a in (9,25) or z==-8 and a in (19,31) or z==0 and a in (14,25)) and h==6:
        return "pass"
    if z==16 and a==31 and h==7 and level:
        return "pass"
    if tall and h==0:
        return "sill"
    if z==13 and a in (3,5) and 4<=h<7 and not level:
        return "niche"
    if gates and h==4 or tall and h==4:
        return "lintel"
    return "plain"

def wall_tile(a,z,h,p):
    if a==27 and z==15:
        return BRICK if h in (0,7,8) else CREAM
    if p=="niche":
        return MUD
    if p=="sill":
        return FRESCO
    if p=="lintel":
        return BRICK
    if h in (0,8):
        return BRICK if z in (0,13,16) or a in (27,35) else WOOD
    if a==35 and z in (-8,4,8,16) or a==27 and z in (-8,4,8,16) or a==13 and z==-16:
        return BRICK
    if z==13 and a in (4,7) or z==0 and a==7:
        return BRICK if h==7 else CREAM
    if z==13 or z==16 or z==0 and a<27:
        return CREAM if a<=7 or a>=27 else MUD
    if a in (35,13) or z in (-8,-16) or a==27 and z>0 or z in (4,8):
        return CREAM if h in (1,7) else MUD
    if h in (1,7):
        return WOOD
    if a in (16,22,27) and z in (-5,-3):
        return LOG
    return MUD

def tile(a,z,y):
    if wall(a,z):
        return BRICK if a>=27 or z in (0,13) else COBBLE if y<0 else WOOD
    if z>=14 and a<27:
        return BRICK if z==16 or a in (4,7,11,15,19,23) else COBBLE if y<0 else WOOD
    if z>0 and a<=7:
        if a in (4,7) or z in (3,10):
            return BRICK
        if 4<=z<=9 and a<=3:
            return FRESCO if (a,z) in ((0,5),(0,8),(2,5),(2,8)) else BAMBOO
        return WOOD if y>0 else COBBLE
    if 7<a<27 and 1<=z<=12:
        if y>0:
            return BRICK if a in (9,25) or z in (2,10) else WOOD
        if a in (10,19,24) or z in (2,9) or z==6 and a>=19:
            return BRICK
        if 12<=a<=17 and 3<=z<=8:
            # Dark diagonal inlay spelling out the six-block cultivation plots.
            return WOOD if (a+z)%2 else COBBLE
        return COBBLE
    if 5<=z<=7 and a>=27:
        return COBBLE if y<0 else WOOD
    if a<=4 and -8<=z<=0:
        return BRICK
    if z==-15 or z in (-7,-1,1,3,9,15) or a in (3,5,12,15,17,21,23,26,28,34):
        return WOOD if y>0 else COBBLE
    return BAMBOO

def model():
    b=Building()
    for part in (b.floors,b.rooms,b.peristyle,b.facade,b.stairs,b.rails,b.roof):
        part()
    return b


# Conservative block-light model
def active(p):
    x,y,z=p
    if not -37<=x<=37 or not -17<=z<=17:
        return False
    if y<5 and ((x,z) in EQUIPMENT or abs(x)<=10 and -7<=z<=-3): # communications, quarry, incumbent equipment
        return False
    if y<4 and 3<=z<=8 and 10<=abs(x)<=19: # clear both growing beds + docks
        return False
    if y<5 and ((abs(x)>=33 and 5<=z<=7) or (abs(x)<=2 and z>=12)):
        return False
    return True

def fixture(b,x,y,z,k=BRICK):
    assert b.get(x,y,z)==AIR,(x,y,z)
    assert b.get(x,y+1,z)==AIR,(x,y+1,z)
    b.add(x,y,z,k)
    b.add(x,y+1,z,LIGHT)

def cadences(b):
    b.section="Garden lights"
    for side in SIDES:
        for x,z in ((11,2),(11,9),(18,2),(18,9),(25,2)):
            fixture(b,side*x,0,z,FRESCO)
        for x,z in ((6,16),(26,4),(26,8)):
            fixture(b,side*x,0,z)
        for x,z in ((10,2),(24,2),(10,10),(6,16),(24,7)):
            xx=x*side
            assert b.get(xx,10,z) in (FENCE,BRICK)
            b.replace(xx,10,z,BRICK)
            b.add(xx,11,z,LIGHT)
        # Warm points in the large rooms, at the stair and in the corner towers.
        b.section="Room lights"
        for y in (0,10):
            for x,z in ((34,-6),(34,2),(34,14),(15,-5),(12,-13),(18,-7),(26,-6),(3,3),(3,10)):
                if b.get(side*x,y,z)==AIR and b.get(side*x,y+1,z)==AIR:
                    b.add(side*x,y,z,LIGHT)
        b.section="Garden lights"

def atmosphere(b):
    opaque={p for p,q in b.blocks.items() if q.name!=LIGHT}
    cells=set()
    exposed=set()
    all_air=set()
    for x,z in rect(-37,37,-18,18):
        for y in range(GROUND[x,z],29):
            if (x,y,z) not in opaque:
                all_air.add((x,y,z))
    for x,y,z in all_air:
        if (x,y+1,z) not in all_air:continue
        if (x,y-1,z) in all_air:continue
        t=b.blocks.get((x,y-1,z))
        if t and (t.name==FENCE or t.name.endswith("_stairs") and t.state()["half"]=="bottom"
                  or t.name.endswith("_slab") and t.state()["type"]=="bottom"):
            continue
        p=(x,y,z)
        exposed.add(p)
        if (not t or t.name!=MUD) and active(p):
            cells.add(p)
    return all_air,exposed,cells

def flux(air,lamps,budget=14):
    field={p:budget for p in lamps}
    todo=deque(field)
    while todo:
        p=todo.popleft()
        value=field[p]-1
        if value<1:continue
        x,y,z=p
        for q in ((x-1,y,z),(x+1,y,z),(x,y-1,z),(x,y+1,z),(x,y,z-1),(x,y,z+1)):
            if q in air and q not in field:
                field[q]=value
                todo.append(q)
    return field

def prepare(b,threshold=1):
    cadences(b)
    air,exposed,cells = atmosphere(b)
    b.reused_lamps={p for p in OLD_LIGHTS if p in air}
    mains={p for p,q in b.blocks.items() if q.name==LIGHT} | b.reused_lamps
    budget=15-threshold
    lit=flux(air,mains,budget)
    dark=exposed-set(lit)
    b.section="Supplementary lights"
    extras=[]
    stranded=set()
    while dark-stranded:
        first=min(dark-stranded,key=lambda p:(p[1],p[2],p[0]))
        environment=flux(air,[first],budget)
        options=(cells&environment.keys())-mains
        if not options:
            stranded.add(first)
            continue
        # Prefer dense pockets and avoid the centre line of corridors.
        close={p for p in dark if sum(abs(u-v) for u,v in zip(first,p))<=22}
        def score(p):
            x,y,z=p
            inside=y in (0,10)
            soft=0
            if inside and (z in (-4,6,-10) or abs(x) in (0,5,17,31)):soft=-8
            if y>=19 and z>=14:soft-=9
            weight=sum(1 for u,v,w in close if abs(x-u)+abs(y-v)+abs(z-w)<budget)
            return (weight+soft,environment[p],-abs(x),z,x)
        candidates=sorted(options,key=score,reverse=True)
        # Sparse sample of best nearby alternatives, also the nearest one.
        near=max(candidates,key=environment.get)
        trial=list(dict.fromkeys([*candidates[:3],near]))
        _,p,reach=max((len(g&dark),p,g)for p in trial if (g:=set(flux(air,[p],budget))))
        x,y,z=p
        partner=(-x,y,z)
        for q in (p,partner):
            if q in mains or q not in cells:continue
            reach=flux(air,[q],budget)
            if not dark.intersection(reach):
                continue
            b.add(*q,LIGHT)
            mains.add(q)
            extras.append(q)
            dark-=set(reach)
    lit=flux(air,mains)
    b.light={
        "lamps":len(mains),"reused":sorted(b.reused_lamps),"supplementary":extras,
        "possible":len(exposed),"minimum":min(lit.get(p,0) for p in exposed),
        "dark":sorted(p for p in exposed if lit.get(p,0)<threshold),
        "histogram":dict(sorted(Counter(lit.get(p,0)for p in exposed).items())),
    }
    return b.light


# Walkability in half-block units
START = (-9,0,-5)

def supports(b,x,z):
    for y in range(-7,21):
        k=b.get(x,y,z)
        if k in (AIR,LIGHT,FENCE,MUD):
            continue
        if any(b.get(x,y+j,z) not in (AIR,LIGHT) for j in (1,2)):
            continue
        part=b.blocks.get((x,y,z))
        top=2*(y+1)
        if k.endswith("_slab") and part.state()["type"]=="bottom":
            top-=1
        yield x,top,z

def edge(b,p,dx,dz):
    x,h,z=p
    q=b.blocks.get((x,(h-1)//2,z))
    if q and q.name.endswith("_stairs"):
        fx,fz=DIRECTION[q.state()["facing"]]
        if (fx,fz)==(-dx,-dz):return h-1
    return h

def steps(b,p,bycell):
    x,h,z=p
    for dx,dz in DIRECTION.values():
        for q in bycell.get((x+dx,z+dz),()):
            if abs(h-q[1])>2:continue
            if abs(edge(b,p,dx,dz)-edge(b,q,-dx,-dz))>1:
                continue
            yield q

def flood(b,src=START,ban=None):
    if not hasattr(b,"walk_grid"):
        b.walk_grid={(x,z):list(supports(b,x,z)) for x,z in rect(-37,37,-18,18)}
    bycell=b.walk_grid
    assert src in bycell[src[0],src[2]],src
    parent={src:None}
    todo=deque([src])
    while todo:
        p=todo.popleft()
        for q in steps(b,p,bycell):
            if q not in parent and (not ban or not ban(q)):
                parent[q]=p
                todo.append(q)
    return parent

def goals():
    yield "Hall",(0,0,6)
    yield "Front threshold",(0,0,15)
    yield "South steps",(0,-2,18)
    yield "West court",(-16,0,5)
    yield "East court",(16,0,5)
    yield "Great stair",(0,20,-9)
    for side in SIDES:
        wing="West" if side<0 else "East"
        yield wing+" gate",(side*37,-6,6)
        for y in (0,20):
            prefix=wing+(" lower" if y==0 else " upper")
            for x,z,name in [(31,-4,"north tower"),(24,-4,"closet"),
                                 (19,-4,"study"),(10,-4,"salon"),(31,2,"lobby"),
                                 (31,12,"south tower"),(8,-12,"garden room"),
                                 (2,-10,"vestibule"),(5,6,"hall aisle"),
                                 (14,15,"loggia"),(23,6,"court gallery")]:
                if y==20 and x==23:
                    z=8
                yield prefix+" "+name, (x*side,y,z)

def route(par,p):
    assert p in par,p
    seq=[]
    while p is not None:
        seq.append(p)
        p=par[p]
    return seq[::-1]

def test(b,verbose=False):
    par=flood(b)
    missing=[(name,q) for name,q in goals() if q not in par]
    print(len(par),"walkable points,",len(list(goals()))-len(missing),"stops verified.",missing)
    if verbose:
        for h in (0,20):
            for z in range(-16,17):
                print('%3d'%z,''.join('.' if (x,h,z)in par else '#' if b.get(x,h//2,z) not in (AIR,LIGHT) else 'X' if (x,h,z) in list(supports(b,x,z)) else ' ' for x in range(-35,36)))
        print('route up',route(par,(0,20,-9))if (0,20,-9)in par else "missing")
    stairs=[(p,t)for p,t in b.blocks.items() if t.name.endswith("_stairs")]
    dead=[(x,y,z) for (x,y,z),t in stairs if (x,2*y+2,z)not in par]
    print("Unreachable treads",dead)
    # Prove each stair, excluding all other ways to reach the upper level.
    bad=[]
    for side in SIDES:
        path = flood(b, (0,0,1), lambda p: not(-8<=p[2]<=1 and 0<=p[0]*side<=3))
        if (0,20,-8) not in path:
            bad.append(("main",side))
    for x,s,z0,z1 in FLIGHTS:
        path=flood(b,(x,0,z0),lambda p:not(0<=(p[0]-x)*s<=6 and p[2] in interval(z0,z1)))
        if (x,20,z1)not in path:
            bad.append(("service",x,z0))
    print("Unlinked stairways",bad)
    assert not missing and not dead and not bad
    return par
