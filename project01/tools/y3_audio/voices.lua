-- The release tool fills this table from the live roster and the reviewed Y3 clips.
local clips = {
    -- @roster
}

return function(A, start, stop)
    local V = {}
    local seen, last = {}, {}
    local nextCheck, freeAt = 0, 0
    local handle, pending, arrival, voiced

    local function owned(role, unit)
        if not unit or not role or unit:api_get_role_id() ~= role:api_get_role_id() then return end
        local key = unit:api_get_key()
        if not clips[key] then return end
        if globalapi and globalapi.is_unit_alive then
            if not globalapi.is_unit_alive(unit) then return end
        elseif not unit:api_is_alive() then return end
        return key
    end

    local function hero(role, slot)
        local get = GameAPI.get_kv_pair_value_unit_entity
        if get then return owned(role, get(role, '主HUD_头像单位_' .. slot)) end
    end

    function V.born(id)
        local key = owned(A.local_player(), GameAPI.get_unit_by_id(id))
        if key and not seen[key] and not arrival then arrival = id end
    end

    local function speak(key, now)
        if now < freeAt or (last[key] and now - last[key] < 4) then return end
        local clip = clips[key]
        handle = start('VO:' .. key, false, 76, 0, clip[1])
        if handle then
            seen[key], voiced = true, true
            last[key], freeAt = now, now + clip[2] + 0.25
        else
            seen[key] = nil
        end
    end

    -- A confirmed local action is a last resort when neither HUD nor birth was visible.
    function V.first_action(key)
        if not voiced and clips[key] then speak(key, A.now()) end
    end

    function V.select(role, slot)
        local key = hero(role, slot)
        if key then
            if pending == key then pending = nil end
            speak(key, A.now())
        end
    end

    function V.prepare()
        local now = A.now()
        if now < nextCheck then return end
        nextCheck = now + 0.45
        local role = A.local_player()
        if not role then return end
        -- Keep only one new arrival, even when a saved lineup is restored all at once.
        local first, present
        if arrival then
            local key = owned(role, GameAPI.get_unit_by_id(arrival))
            if key and not seen[key] then
                first, seen[key] = key, true
            end
            present = key and key == pending
            if not key or now >= freeAt then arrival = nil end
        end
        for i = 1, 10 do
            local key = hero(role, i)
            if key then
                if key == pending then present = true end
                if not seen[key] then
                    first, seen[key] = first or key, true
                end
            end
        end
        pending = first or (present and pending or nil)
        if pending and now >= freeAt then
            speak(pending, now)
            pending = nil
        end
    end

    function V.stop(keep_playing)
        pending, arrival = nil, nil
        if keep_playing then return end
        if handle and A.now() < freeAt then stop(handle, true) end
        handle, freeAt = nil, 0
    end

    function V.reset()
        V.stop()
        seen, last, nextCheck, voiced = {}, {}, 0, false
    end

    return V
end
