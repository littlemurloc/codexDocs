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
function trigger.on_event()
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
    for _,p in ipairs({{104,-133},{104,-139},{104,-147},{104,-153},{114,-152},{116,-152}}) do
        attempt(function() log(string.format('ground %d %d %.5f',p[1],p[2],height(at(p[1],p[2])))) end)
    end
    api.add_local_timer(10,function() log('finished') end)
end
