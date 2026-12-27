-- Local test only. One walker, one move order and a bounded trace.
local function log(s)
    local line='[GateWalk] '..tostring(s)
    print(line)
    pcall(function() GameAPI.print_to_dialog(3,line) end)
end
local function check(key, f)
    local ok,res=pcall(f)
    log(key..' '..tostring(ok)..' '..tostring(res))
    if ok then return res end
end
log('loaded')
local t=new_global_trigger(52331,'GateWalk','ET_GAME_INIT',true)
function t.on_event()
    log('init')
    local function probe()
        local p=GameAPI.get_point_by_res_id(10041)
        local function fmt(point)
            return tostring(GlobalAPI.get_fixed_coord_index(point,0):float())..','..tostring(GlobalAPI.get_fixed_coord_index(point,2):float())
        end
        check('origin',function() return fmt(p) end)
        local goal=Fix32Vec3(104,0,-153)
        local area=check('area',function() return GameAPI.get_rec_area_by_res_id(10042) end)
        local role=check('role',function() return GameAPI.get_role_by_role_id(1) end)
        if not role then role=GameAPI.get_role_by_int(1) end
        check('camera',function() GameAPI.camera_linear_move_duration(role,Fix32Vec3(104,0,-144),Fix32(0.1),Fix32(0)) end)
        local u=check('walker',function() return GameAPI.create_unit(134231603,p,Fix32(0),role) end)
        if not u then return end
        check('reachable',function() return GameAPI.can_point_reach_point(u,p,goal) end)
        check('distance',function() return u:get_unit_path_length_between_points(p,goal):float() end)
        check('move',function() return u:api_release_command(GameAPI.create_unit_command_move_to_pos(goal)) end)
        for i=1,12 do
            GameAPI.add_local_timer(i,function()
                check('step'..i,function() return fmt(u:api_get_position()) end)
                if i==10 then check('inside',function() return GameAPI.judge_point_in_area(u:api_get_position(),area) end) end
            end)
        end
    end
    check('probe',probe)
end
