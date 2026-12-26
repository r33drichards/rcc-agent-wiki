import itertools
import json
import math
from mc_bridge import OVERWORLD, PRE, arr, lua

CHESTS=PRE+'''assert(api:dim()==SCAN_DIMENSION,'unexpected dimension while scanning chests')
local S=L:loadClass('net.minecraft.world.level.chunk.status.ChunkStatus')
local K=L:loadClass('net.minecraft.world.level.block.Blocks')
local T=L:loadClass('net.minecraft.tags.BlockTags')
local function isStorage(s)
 return s:is(K.CHEST) or s:is(K.TRAPPED_CHEST) or s:is(T.SHULKER_BOXES)
end
local filter=luajava.createProxy('java.util.function.Predicate',{test=isStorage})
local out, loaded={},{}
local cache=world:getChunkSource()
local mx,mz,rad=table.unpack(SCAN_CIRCLE)
local minY,maxY=nil,nil
for _,p in ipairs(CHUNK_COORDS) do
 local cx,cz=table.unpack(p)
 local ch=cache:getChunk(cx,cz,S.FULL,false)
 if ch then
  loaded[#loaded+1]=p
  local secs=ch:getSections()
  minY=16*ch:getSectionYFromSectionIndex(0)
  maxY=minY+16*#secs-1
  for i=1,#secs do
   local sec=secs[i]
   if sec and not sec:hasOnlyAir() and sec:getStates():maybeHas(filter) then
    local by=16*ch:getSectionYFromSectionIndex(i-1)
    for x=0,15 do
     local bx=cx*16+x
     for z=0,15 do
      local bz=cz*16+z
      if (bx+.5-mx)^2+(bz+.5-mz)^2<=rad*rad then
       for y=0,15 do
        local s=sec:getBlockState(x,y,z)
        if isStorage(s) then
         local st=tostring(s)
         local kind=s:is(T.SHULKER_BOXES) and 'single' or (st:match('type=(%a+)') or 'unknown')
         out[#out+1]={bx,by+y,bz,tostring(Reg.BLOCK:getKey(s:getBlock())),
             kind,st:match('facing=(%a+)') or 'unknown'}
        end
       end
      end
     end
    end
   end
  end
 end
end
return {chests=out,loaded=loaded,minY=minY,maxY=maxY}
'''

def circle_chunks(x,z,r):
    def axis_distance(v,c):
        a=c*16+.5
        b=c*16+15.5
        return max(a-v,v-b,0)
    xrange=range(math.floor((x-r-.5)/16),math.floor((x+r-.5)/16)+1)
    zrange=range(math.floor((z-r-.5)/16),math.floor((z+r-.5)/16)+1)
    return {p for p in itertools.product(xrange,zrange)
            if axis_distance(x,p[0])**2+axis_distance(z,p[1])**2<=r*r}

def scan_loaded(x,z,r,chunks,dimension=OVERWORLD):
    rows=[]
    seen=set()
    limits=None
    work=sorted(chunks)
    for i in range(0,len(work),20):
        query=CHESTS.replace('SCAN_DIMENSION',json.dumps(dimension))
        query=query.replace('SCAN_CIRCLE',arr([(x,z,r)])[1:-1])
        query=query.replace('CHUNK_COORDS',arr(work[i:i+20]))
        result=lua(query,5000)
        rows.extend(tuple(c) for c in (result.get('chests') or []))
        seen.update(tuple(c) for c in (result.get('loaded') or []))
        if isinstance(result.get('minY'),int):
            limits=(result['minY'],result['maxY'])
    return rows,seen,limits
