-- Run with standard Lua from this directory. First argument is a trusted local fake-world engine.
assert(not turtle,"Run with an isolated desktop Lua interpreter")
local engine=dofile(assert(arg[1],"Supply the local simulation engine file"))
local runner=dofile("compressor.lua")
local function amount(chest,name)
  local n=0
  for _,it in pairs(chest) do assert(it.name==name) n=n+it.count end
  return n
end
local function setup(n,cap)
  local input={}
  while n>0 do
    input[#input+1]={name="minecraft:melon_slice",count=math.min(n,64)}
    n=n-math.min(n,64)
  end
  local _,state=engine.install({start={x=0,y=1,z=0,fuel=0,facing="south"},
    chests={["0,2,0"]=input,["0,0,0"]=cap or {}}})
  return state
end
for _,hide in ipairs({true,false}) do
  for _,n in ipairs({0,1,8,9,10,23,63,64,65,95,576,663}) do
    local state=setup(n)
    if hide then _G.sim=nil end
    local k=runner.run(64)
    assert(k==math.min(64,math.floor(n/9)),n)
    assert(amount(state.chest(0,2,0),"minecraft:melon_slice")==n-9*k)
    assert(amount(state.chest(0,0,0),"minecraft:melon")==k)
    for i=1,16 do assert(turtle.getItemCount(i)==0) end
    assert(state.pos().y==1 and state.facing()=="south" and turtle.getFuelLevel()==0)
  end
end
setup(23,{items={{name="minecraft:stone",count=64}},capacity=1})
local ok,e=pcall(runner.run,64)
assert(not ok and tostring(e):find("blocked output",1,true))
assert(turtle.getItemCount(1)==2)
engine.install({start={x=0,y=1,z=0},chests={["0,2,0"]={"minecraft:stone"},["0,0,0"]={}}})
assert(not pcall(runner.run,1))
engine.install({start={x=0,y=1,z=0}})
assert(not pcall(runner.run,1))
print("PASS compression, leftovers, no movement, wrong input, missing chest, blocked output")
