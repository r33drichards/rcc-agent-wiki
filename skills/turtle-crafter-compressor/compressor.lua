-- One finite input batch. Loading this file does not craft or move anything.
local slices, melon = "minecraft:melon_slice", "minecraft:melon"
local grid = {1,2,3,5,6,7,9,10,11}
local function chest(inspect)
  local ok, b = inspect()
  assert(ok and b.name == "minecraft:chest", "Expected an ordinary chest")
end
local function run(limit)
  assert(type(limit)=="number" and limit>=1 and limit<=64 and limit%1==0, "Expected 1..64 blocks")
  assert(type(turtle.craft)=="function","Crafting table upgrade required")
  for i=1,16 do assert(turtle.getItemCount(i)==0,"Empty the turtle first") end
  chest(turtle.inspectUp)
  chest(turtle.inspectDown)
  local total=0
  -- Only one complete 3x3 grid of slices is admitted. All other slots stay empty.
  for i=1,9 do
    local slot=grid[i]
    assert(turtle.select(slot))
    local before=turtle.getItemCount(slot)
    local ok=turtle.suckUp(limit)
    local n=turtle.getItemCount(slot)
    if not ok then
      assert(n==before,"Uncertain source transfer")
      break
    end
    local item=turtle.getItemDetail(slot)
    assert(item and item.name==slices and n>before and n<=limit,"Inspect unexpected input")
    total=total+n
  end
  local k=math.floor(total/9)
  -- Correct uneven stacks even when the source was split across many small slots.
  for _,dst in ipairs(grid) do
    local missing=k-turtle.getItemCount(dst)
    if missing>0 then
      for _,src in ipairs(grid) do
        local spare=turtle.getItemCount(src)-k
        if spare>0 and missing>0 then
          local n=math.min(spare,missing)
          assert(turtle.select(src))
          local before=turtle.getItemCount(dst)
          assert(turtle.transferTo(dst,n),"Grid transfer refused")
          assert(turtle.getItemCount(dst)==before+n,"Partial grid transfer")
          missing=missing-n
        end
      end
      assert(missing==0,"Incomplete grid")
    end
  end
  for _,slot in ipairs(grid) do
    local n=turtle.getItemCount(slot)
    if n>k then
      chest(turtle.inspectUp)
      assert(turtle.select(slot))
      assert(turtle.dropUp(n-k),"Cannot return remainder")
    end
    assert(turtle.getItemCount(slot)==k,"Unexpected grid count")
  end
  assert(turtle.select(1))
  if k==0 then return 0,total end
  assert(turtle.craft(0),"Recipe rejected")
  assert(turtle.craft(k),"Craft failed")
  local produced=0
  for i=1,16 do
    local item=turtle.getItemDetail(i)
    if item then
      assert(item.name==melon,"Unexpected crafting result")
      produced=produced+item.count
    end
  end
  assert(produced==k,"Unexpected yield")
  for i=1,16 do
    if turtle.getItemCount(i)>0 then
      chest(turtle.inspectDown)
      assert(turtle.select(i))
      assert(turtle.dropDown() and turtle.getItemCount(i)==0,"Inspect blocked output")
    end
  end
  assert(turtle.select(1))
  return produced,total-9*produced
end
return {run=run}
