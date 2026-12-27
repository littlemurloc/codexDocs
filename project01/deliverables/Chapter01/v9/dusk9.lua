-- EntryMap visual pass. Do not stop the day/night clock or modify fog of war.
local api = GameAPI
local function report(label, ok, msg)
    if not ok then print('[Dusk9] ' .. label .. ' ' .. tostring(msg)) end
end
local start = new_global_trigger(52789, 'ChapterDusk9', 'ET_GAME_INIT', true)
function start.on_event()
    report('time', pcall(function()
        api.set_day_and_night_time(Fix32(16.75))
    end))
    report('outline', pcall(function()
        local player = api.get_client_role()
        if player then
            api.set_post_effect(player, 0, 0, 0, 0, 0.0, 0.0)
        end
    end))
end
return start
