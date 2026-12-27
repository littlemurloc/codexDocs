-- OutpostLab demo. All positions below are world metres.
do
    local api=GameAPI
    local function log(s) api.print_to_dialog(3,'[GatePanel] '..s) end
    local enemies={10047,10048,10049}
    local function at(x,z) return Fix32Vec3(x,0,z) end
    local function coords(p)
        return GlobalAPI.get_fixed_coord_index(p,0):float()/100,GlobalAPI.get_fixed_coord_index(p,2):float()/100
    end
    local function begin()
        local role=api.get_role_by_role_id(1)
        local start=api.get_point_by_res_id(10045)
        local target=at(65.5,-152.5)
        local area=assert(api.get_rec_area_by_res_id(10046))
        local x0,z0,x1,z1=62.5,-154.5,68.5,-150.5
        local function inside(p)
            if area then return api.judge_point_in_area(p,area) end
            local x,z=coords(p)
            return x>=x0 and x<=x1 and z>=z0 and z<=z1
        end
        local unit=api.create_unit(134231603,start,Fix32(0),role)
        api.camera_linear_move_duration(role,at(64,-144),Fix32(0.1),Fix32(0))
        log(string.format('spawn %.2f %.2f',coords(unit:api_get_position())))
        local fired=false
        local function tick()
            if fired then return end
            local pos=unit:api_get_position()
            local x,z=coords(pos)
            if z < -140 and z > -149 then log(string.format('walk %.2f %.2f',x,z)) end
            if not inside(pos) then return end
            fired=true
            log(string.format('entered %.2f %.2f',coords(pos)))
            local owner=api.get_role_by_role_id(31)
            for i,xy in ipairs(enemies) do
                local mob=api.create_unit(134231603,api.get_point_by_res_id(xy),Fix32(180),owner)
                log(string.format('enemy %d %.2f %.2f',i,coords(mob:api_get_position())))
            end
            log('finished '..tostring(#enemies))
        end
        unit:api_release_command(api.create_unit_command_move_to_pos(target))
        for i=1,160 do
            api.add_local_timer(i/8,function()
                local ok,err=pcall(tick)
                if not ok then fired=true log('error '..tostring(err)) end
                if i==160 and not fired then log('timeout') end
            end)
        end
    end
    local trigger=new_global_trigger(52333,'GatePanel','ET_GAME_INIT',true)
    function trigger.on_event()
        local ok,err=pcall(begin)
        if not ok then log('error '..tostring(err)) end
    end
end
