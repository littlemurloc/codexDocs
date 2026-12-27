-- EmbersLab only. Temporary verification script.
do
 local api = GameAPI
 local function log(s) api.print_to_dialog(3,'[Embers] '..s) end
 local function at(x,z) return Fix32Vec3(x,0,z) end
 local function coords(u)
   local p=u:api_get_position()
   return GlobalAPI.get_fixed_coord_index(p,0):float()/100,GlobalAPI.get_fixed_coord_index(p,2):float()/100
 end
 local rects={@AREAS@}
 local function begin()
   local roles=api.get_role_by_role_id(1)
   local areas={}
   local count=0
   for _,a in ipairs(rects) do
     local ar=api.get_rec_area_by_res_id(a[1])
     if ar and api.judge_point_in_area(at(a[2],a[3]),ar) then
       areas[a[1]]=ar
       count=count+1
     else log('unresolved '..a[1]) end
   end
   log('valid centers '..count)
   api.camera_linear_move_duration(roles,at(0,0),Fix32(0.1),Fix32(0))
   local units={}
   for j=1,3 do
     local l=rects[j]
     local r=rects[j+9]
     local u=api.create_unit(134230970,at(l[2],l[3]),Fix32(0),roles)
     local x,z=coords(u)
     log(string.format('start %d %.2f %.2f',j,x,z))
     units[j]=u
     u:api_release_command(api.create_unit_command_move_to_pos(at(r[2],r[3])))
   end
   local finished=false
   for i=1,48 do
     local tick=i
     api.add_local_timer(i/2,function()
       if finished then return end
       local ok,err=pcall(function()
         local hits=0
         for j,u in ipairs(units) do
           local x,z=coords(u)
           local ar=areas[rects[j+9][1]]
           if ar and api.judge_point_in_area(u:api_get_position(),ar) then hits=hits+1 end
           if tick%4==0 then log(string.format('sample %d %d %.2f %.2f',tick,j,x,z)) end
         end
         if hits==3 or tick==48 then
           for j,u in ipairs(units) do log(string.format('end %d %.2f %.2f',j,coords(u))) end
           log('finished '..hits)
           finished=true
         end
       end)
       if not ok then finished=true log('error '..tostring(err)) end
     end)
   end
 end
 local trigger=new_global_trigger(52773,'EmbersTest','ET_GAME_INIT',true)
 function trigger.on_event()
   local ok,err=pcall(begin)
   if not ok then log('error '..tostring(err)) end
 end
end
