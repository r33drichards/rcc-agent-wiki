-- Validate an adapter with synthetic Picat replies. No turtle or network.
local plan=dofile("quarry.lua").plan
local cfg={0,2,0,2,3,0,5}
local points={{0,1,0},{0,1,-1},{0,1,-2},{1,1,-2},{1,1,-1},{1,1,0},
              {0,0,0},{0,0,-1},{0,0,-2},{1,0,-2},{1,0,-1},{1,0,0}}
local function adapter(mode)
  return {query=function(_,_,_,opts)
    local at=opts.bind.Cursor
    local after=math.min(at+cfg[7],#points)
    local p={}
    for i=at+1,after do p[#p+1]={f="mine",args={points[i]}} end
    p[#p+1]="dump"
    if mode=="timeout" then return false,{} end
    if mode=="wrong_point" then p[1].args[1]={0,0,8} end
    if mode=="no_dump" then p[#p]="noop" end
    if mode=="cursor" then after=after+1 end
    return true,{{Plan=p,Next=after}}
  end}
end
local cursor=0
for _,next_cursor in ipairs({5,10,12}) do
  local p,n=plan(adapter(),"fixture",cfg,cursor)
  assert(n==next_cursor and #p==n-cursor+1)
  cursor=n
end
local p,n=plan(adapter("timeout"),"fixture",cfg,cursor)
assert(#p==0 and n==cursor)
for _,mode in ipairs({"timeout","wrong_point","no_dump","cursor"}) do
  assert(not pcall(plan,adapter(mode),"fixture",cfg,0))
end
print("PASS three loads, finished cursor, timeout and invalid planner responses")
