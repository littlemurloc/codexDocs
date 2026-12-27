from place import *
assert read(P/'verified.json')['animated']==8
verify(dest)
assert wind.read_bytes()==content
centers=[]
for r in form['rects']:
 x,y,z,w=r['bounds'];centers.append('{%s,%.5f,%.5f}'%(r['id'],(x+z)/2,(y+w)/2))
probe="""
do
 local api=GameAPI
 local trig=new_global_trigger(52780,'WindCheck','ET_GAME_INIT',true)
 local function log(s) api.print_to_dialog(3,'[Wind5] '..s) end
 function trig.on_event()
  local ok,why=pcall(function()
   local count=0
   for _,v in ipairs({@LIST@}) do
    local area=api.get_rec_area_by_res_id(v[1])
    if area and api.judge_point_in_area(Fix32Vec3(v[2],0,v[3]),area) then count=count+1 end
   end
   log('rectangles '..count)
   for _,sec in ipairs({2,9,17}) do
    local t=sec
    api.add_local_timer(t,function()
     local n=0
     if wind_ok then for i=1,6 do if wind_err[i] then n=n+1 end end end
     log('time '..t..' stored handles '..n)
     if t==2 then
      local role=api.get_role_by_role_id(1)
      api.camera_linear_move_duration(role,Fix32Vec3(0,0,-2),Fix32(.1),Fix32(0))
     end
    end)
   end
  end)
  if not ok then log('probe '..tostring(why)) end
 end
end
""".replace('@LIST@',','.join(centers))
test=new+probe.encode()
if sys.argv[1]=='start':
 assert main.read_bytes()==new
 sys.path.insert(0,str(P.parents[2]/'tmp/lua_runtime'))
 from lupa.lua54 import LuaRuntime
 lua=LuaRuntime();lua.compile(test);lua.compile(content)
 assert not (P/'client.log').exists()
 p.engine.commit(main,test)
 print(s.gmp.stem,root)
elif sys.argv[1]=='restore':
 assert main.read_bytes()==test
 p.engine.commit(main,new)
 print('Gameplay main restored',main.read_bytes()==new)
