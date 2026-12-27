do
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
        for k=1,64 do
            local n=k/10
            GameAPI.add_local_timer(n,function()
                local pt=u:api_get_position()
                local x=GlobalAPI.get_fixed_coord_index(pt,0):float()/100
                local z=GlobalAPI.get_fixed_coord_index(pt,2):float()/100
                local h=GlobalAPI.get_fixed_coord_index(pt,1):float()/100
                GameAPI.print_to_dialog(3,string.format('[Profile] %.1f %.4f %.4f %.4f',n,x,z,h))
            end)
        end
        for i=1,12 do
            GameAPI.add_local_timer(i,function()
                check('step'..i,function() local pt=u:api_get_position();return fmt(pt)..','..tostring(GlobalAPI.get_fixed_coord_index(pt,1):float()) end)
                if i==10 then check('inside',function() return GameAPI.judge_point_in_area(u:api_get_position(),area) end) end
            end)
        end
    end
    check('probe',probe)
end

end
do
-- GateWalkLab/test only. Log samples in metres and test ground height independently.
local api=GameAPI
local function log(msg) api.print_to_dialog(3,'[Routes] '..tostring(msg)) end
local function attempt(f)
    local ok,v=pcall(f)
    if not ok then log('error '..tostring(v)) end
    if ok then return v end
end
local function at(x,z) return Fix32Vec3(x,0,z) end
local function coord(p,i) return GlobalAPI.get_fixed_coord_index(p,i):float()/100 end
local function height(p) return api.get_point_ground_height(p):float() end
local function sample(label,u,n)
    local p=u:api_get_position()
    log(string.format('%s %.2f %.4f %.4f %.4f %.4f',label,n,coord(p,0),coord(p,2),coord(p,1),height(p)))
end
local trigger=new_global_trigger(52332,'GateRoutes','ET_GAME_INIT',true)
local function test_routes()
    log('start')
    local role=api.get_role_by_role_id(1)
    local function route(label,p,q)
        local u=api.create_unit(134231603,p,Fix32(0),role)
        attempt(function() log(label..' length_m '..tostring(u:get_unit_path_length_between_points(p,q):float())) end)
        u:api_release_command(api.create_unit_command_move_to_pos(q))
        for k=1,36 do
            local n=k/4
            api.add_local_timer(n,function() attempt(function() sample(label,u,n) end) end)
        end
    end
    -- The direct line hits the western wall. A second walker tests the eastern slope.
    attempt(function() route('wall',at(98,-143.5),at(98,-151)) end)
    attempt(function() route('slope',at(112,-152),at(116,-152)) end)
    -- Same orders in both layouts. The tree on the east lane changes position.
    attempt(function() route('east',at(107,-134),at(117,-134)) end)
    attempt(function() route('south',at(96,-133),at(100,-133)) end)
    attempt(function() route('north',at(93,-154),at(99,-154)) end)

    for _,p in ipairs({{104,-133},{104,-139},{104,-147},{104,-153},{114,-152},{116,-152}}) do
        attempt(function() log(string.format('ground %d %d %.5f',p[1],p[2],height(at(p[1],p[2])))) end)
    end
    api.add_local_timer(10,function() log('finished') end)
end

function trigger.on_event()
    api.add_local_timer(13,test_routes)
end

end
