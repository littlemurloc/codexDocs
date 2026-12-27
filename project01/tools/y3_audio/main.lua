-- Observer only: never advance the wave, grant rewards, or use synced RNG.
local cfg = require 'sanguo_audio_ids'
local api, A = GameAPI, {}
local loops, last, rotation, warnings = {}, {}, {}, {}
local phase, wave, paid, paused, finished = 'init', 0, 0, false, false
local timer, revision, prepareAt
local confirmed, failedAt = {}, {}
local closed = false

local function warn(key, message)
    if warnings[key] then return end
    warnings[key] = true
    print('[SanguoAudio] ' .. tostring(key) .. ': ' .. tostring(message))
end

local function checked(key, fn, ...)
    local ok, result = pcall(fn, ...)
    if ok then return result end
    warn(key, result)
end

function A.local_player()
    return api.get_client_role()
end

function A.now()
    local t = api.get_cur_game_time()
    if type(t) == 'number' then return t end
    return t:float()
end

function A.fighting()
    return phase == 'fight' and not paused and not closed
end

function A.listen(id, name, event, fn)
    local trg = checked(name, new_global_trigger, id, name, event, true)
    if trg then
        trg.on_event = function(_, _, _, data)
            if not closed then checked(name, fn, data) end
        end
    end
end

local function start(code, loop, volume, fade, sound_id)
    local player = A.local_player()
    local key = sound_id or cfg.ids[code]
    if not player or not key or closed then return end
    local t = A.now()
    if failedAt[code] and t >= failedAt[code] and t - failedAt[code] < 3 then return end
    local sound = checked(code, api.play_sound_for_player, player, key,
        loop, fade, fade, volume)
    if not sound or sound == 0 then
        failedAt[code] = t
        warn(code, 'no sound handle, soundall=' .. key)
        return
    end
    failedAt[code] = nil
    if not confirmed[code] then
        confirmed[code] = true
        print('[SanguoAudio] ' .. code .. ': handle OK, soundall=' .. key)
    end
    return sound
end

function A.play(code, group, cooldown, volume)
    local t = A.now()
    local prev = last[group]
    if prev and t >= prev and t - prev < cooldown then return false end
    last[group] = t
    return start(code, false, volume, 0) ~= nil
end

function A.pick(pool, group, cooldown, volume)
    local i = (rotation[pool] or 0) % #pool + 1
    if A.play(pool[i], group, cooldown, volume) then rotation[pool] = i end
end

local function stop(handle, immediate)
    if handle then checked('stop', api.stop_sound, A.local_player(), handle, immediate) end
end

local voices = checked('voices', function()
    return require('sanguo_audio_voices')(A, start, stop)
end)

if voices then
    print('[SanguoAudio] VO ready: @audio_map')
    A.listen(50147, '音频上阵', 'ET_UNIT_BORN', function(data)
        if phase == 'prepare' and data and data.__unit_id then
            voices.born(data.__unit_id)
        end
    end)
end

function A.first_hero_action(key)
    if voices and A.fighting() then checked('first action', voices.first_action, key) end
end

function A.hero_voice(role, slot)
    if voices and not paused and (phase == 'prepare' or phase == 'fight') then
        checked('portrait', voices.select, role, slot)
    end
end

local function volume(handle, level)
    if handle then checked('volume', api.set_sound_volume, A.local_player(), handle, level) end
end

local function channel(slot, code, level)
    local cur = loops[slot]
    if cur and cur.code == code then
        if cur.level ~= level then volume(cur.handle, level); cur.level = level end
        return
    end
    if cur then stop(cur.handle, false); loops[slot] = nil end
    if code then
        local handle = start(code, true, level, slot == 'music' and 0.65 or 0.23)
        if handle then loops[slot] = {handle=handle, code=code, level=level} end
    end
end

local function silence()
    if voices then voices.reset() end
    for _,slot in ipairs({'music','field','feet','wind','banner'}) do channel(slot) end
end

local function result(won)
    if finished or (won ~= true and won ~= false) then return end
    finished, phase, paused = true, 'report', false
    silence()
    -- Native settlement branches own J01/J02 and the wave opening cues.
    A.play('S25','report',0.7,42)
end

local function reward(n)
    if n <= paid or n <= 0 then return end
    paid = n
    local token = revision
    local function after(sec, code)
        api.add_local_timer(sec, function()
            if token == revision and n == paid and phase == 'prepare' and not closed then
                checked(code, A.play, code, code, 0.35, 42)
            end
        end)
    end
    after(0.24,'S23')
    after(0.68,'S24')
end

local function reset()
    silence()
    revision, prepareAt = {}, nil
    phase, wave, paid, paused, finished = 'init', 0, 0, false, false
    last = {}
end

local function battle(n, total, pause)
    local opening = phase ~= 'fight' or wave ~= n
    if voices and (opening or (pause and not paused)) then voices.stop(not pause) end
    local final = total and total == n
    local late = total and total >= 8 and n > total / 2
    phase, wave, paused = 'fight', n, pause
    channel('music', final and 'M05' or late and 'M04' or 'M02', pause and 14 or 43)
    channel('field', not pause and 'S41' or nil, 24)
    local feet = late and 'S90' or n % 2 == 0 and 'S36' or 'S42'
    channel('feet', not pause and feet or nil, 15)
    if opening and not pause then
        A.play(final and 'S105' or late and 'S104' or 'S21','charge',1.2,51)
    end
end

local function update()
    if closed then return end
    -- The camp ECA owns its existing sound handle, including the idle transition.
    if phase == 'camp' then return end
    if not api.get_trigger_variable_boolean('局内招募_正式关卡') then
        if phase ~= 'init' then return end
        local handle = api.get_trigger_variable_sound_entity('安全区背景音乐')
        if handle and handle ~= 0 then
            phase = 'camp'
            volume(handle, 43)
            channel('wind','S64',22)
            channel('banner','S65',12)
        end
        return
    end
    if api.get_trigger_variable_boolean('镜像挑战模式') then
        if phase ~= 'init' then reset() end
        return
    end
    local int = api.get_trigger_variable_integer
    local stage, n = int('当前游戏进程阶段'), int('当前进程所在波次编号')
    if stage == 3 then
        if not finished then result(true) end
        return
    end
    if finished or not n or n <= 0 then return end
    local settled = int('波次奖励_已结算波')
    if settled and settled > paid and settled < n then reward(settled) end
    if stage == 2 then
        battle(n, cfg.waves[int('玩家挑战难度')], int('波次奖励_计时状态') == 2)
    elseif stage == 1 or stage == 0 then
        if phase ~= 'prepare' then
            if phase == 'fight' and n == wave and settled ~= n then
                A.play('S103','rout',1.2,46)
            end
            phase, paused, prepareAt = 'prepare', false, A.now()
            channel('field')
            channel('feet')
            if loops.music then channel('music',loops.music.code,21) end
        end
        wave = n
        if not loops.music or A.now() - prepareAt >= 8 then channel('music','M03',37) end
        if voices then checked('roster', voices.prepare) end
    end
end

local function init()
    if timer then return end
    reset()
    -- Sample the *accepted* stage after ECA processing, not the start-button request.
    timer = api.add_local_repeat_timer(0.15, function() checked('phase', update) end)
end

A.listen(50140,'音频初始化','ET_GAME_INIT',init)
A.listen(50141,'音频读档就绪',{'ET_EVENT_CUSTOM',1591552702},init)
A.listen(50142,'音频战报',{'ET_EVENT_CUSTOM',1990730222},function(data)
    if not api.get_trigger_variable_boolean('局内招募_正式关卡')
        or api.get_trigger_variable_boolean('镜像挑战模式') then return end
    result(api.get_custom_param(data.__c_param_dict,'是否胜利'))
end)
A.listen(50143,'音频新局',{'ET_EVENT_CUSTOM',1646669129},function(data)
    if api.get_custom_param(data.__c_param_dict,'阶段编号') == 0 then reset() end
    -- Also pick up the first volley without waiting a full polling interval.
    api.add_local_timer(0.015, function() checked('phase', update) end)
end)
A.listen(50144,'音频挂机',{'ET_EVENT_CUSTOM',1634877827},function()
    if voices then voices.reset() end
    phase = 'camp'
    channel('wind')
    channel('banner')
end)

local currencies = {
    OGgJIytDEfC5bJeSrLCpxb = true, QhneWCtDEfCIrpeSrLCpxa = true,
    Qm2JsytDEfCke5eSrLCpxQ = true,
}
A.listen(50146,'音频备战交易','ET_ROLE_RESOURCE_CHANGED',function(data)
    if phase ~= 'prepare' or not currencies[data.__res_key] then return end
    if data.__role_id ~= A.local_player():api_get_role_id() then return end
    local delta = data.__res_value_delta
    if type(delta) ~= 'number' then delta = delta:float() end
    if delta < 0 then A.play('S75','payment',0.25,33) end
end)
A.listen(50145,'音频结束','ET_GAME_END',function()
    closed = true
    silence()
    if timer then api.cancel_local_timer(timer) end
end)

for _,module in ipairs({'sanguo_audio_battle','sanguo_audio_ui'}) do
    checked(module, function() require(module)(A) end)
end
