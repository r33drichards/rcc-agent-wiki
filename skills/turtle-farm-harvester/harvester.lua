-- One measured rectangle, starting above its northwest corner facing south.
-- The chest is one block above that corner. Loading this file performs no actions.
local function run(w,d)
  assert(type(w)=="number" and type(d)=="number" and w%1==0 and d%1==0 and
         w>=1 and d>=1 and w*d<=256,"Expected a bed of 1 to 256 cells")
  for i=1,16 do assert(turtle.getItemCount(i)==0,"Empty turtle required") end
  local function chest()
    local ok,b=turtle.inspectUp()
    assert(ok and b.name=="minecraft:chest","Expected output chest above dock")
  end
  chest()
  local moves=w*d-1+(w-1)+(w%2==1 and d-1 or 0)
  local fuel=turtle.getFuelLevel()
  assert(fuel=="unlimited" or fuel>=moves+8,"Insufficient trip reserve")
  local dir,count,x,z=0,0,0,0
  local function face(n)
    while dir~=n do
      assert(turtle.turnRight(),"Turn blocked")
      dir=(dir+1)%4
    end
  end
  local function step(n)
    face(n)
    assert(turtle.forward(),"Path blocked. Measure pose before recovery")
    if n==0 then z=z+1 elseif n==1 then x=x-1 elseif n==2 then z=z-1 else x=x+1 end
  end
  for col=1,w do
    if col>1 then step(3) end
    for row=1,d do
      if row>1 then step(col%2==1 and 0 or 2) end
      local ok,b=turtle.inspectDown()
      if ok and b.name=="minecraft:melon" then
        local free=false
        for i=1,16 do if turtle.getItemCount(i)==0 then free=true break end end
        assert(free,"No free cargo slot. Inspect before recovery")
        assert(turtle.digDown(),"Harvest refused")
        local still,after=turtle.inspectDown()
        assert(not still or after.name~="minecraft:melon","Unconfirmed cut")
        count=count+1
      end
    end
  end
  while z>0 do step(2) end
  while x>0 do step(1) end
  face(0)
  chest()
  for i=1,16 do
    if turtle.getItemCount(i)>0 then
      local name=turtle.getItemDetail(i).name
      assert(name=="minecraft:melon" or name=="minecraft:melon_slice","Unexpected cargo")
      assert(turtle.select(i))
      assert(turtle.dropUp() and turtle.getItemCount(i)==0,"Inspect full output")
    end
  end
  assert(turtle.select(1))
  return count,moves
end
return {run=run}
