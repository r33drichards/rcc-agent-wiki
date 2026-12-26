-- Pure comparison of owner-reviewed text and a candidate. No I/O.
local function valid(r)
  return type(r)=="table" and type(r.revision)=="string" and #r.revision>0 and
         #r.revision<=128 and type(r.body)=="string" and #r.body>0 and #r.body<=65536
end
return function(expected,installed,candidate,idle)
  if idle~=true then return "hold" end
  if not valid(expected) or not valid(candidate) then return "invalid" end
  if installed~=nil and not valid(installed) then return "inspect" end
  if candidate.revision~=expected.revision then return "stale" end
  if candidate.body~=expected.body then return "mismatch" end
  if installed and installed.revision==expected.revision then
    if installed.body~=expected.body then return "conflict" end
    return "unchanged"
  end
  return "stage",expected.body
end
