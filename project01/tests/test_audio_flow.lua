-- Run this file under stock Lua 5.4 against the staged or installed scripts.
local folder = assert(arg[1])
package.path = folder .. '/?.lua;' .. package.path
local map = folder:match('stage/maps/(%w+)/script')
local original = 'D:/littl/testTempFile/ProjectMonster02/maps/' .. (map or '') .. '/script'
if map then
    package.path = package.path .. ';' .. original .. '/?.lua'
end
local ids, events, playing, counts, pending = {}, {}, {}, {}, {}
local player = {api_get_role_id=function() return 1 end}
local state, tick, clock, cancelled, active, camp, mirror = {},nil,0,false,false,nil,false
local warnings = {}
local real_print = print
local confirmed, voice_entry = {}, nil
print = function(s)
    local entry = s:match('^%[SanguoAudio%] VO ready: (%w+)$')
    if entry and not voice_entry then voice_entry=entry;return end
    local code = s:match('^%[SanguoAudio%] (%w+): handle OK, soundall=134301%d%d%d$')
    if arg[2]=='voices' or arg[2]=='fallback' then
        code = code or s:match('^%[SanguoAudio%] (VO:%d+): handle OK, soundall=134302%d%d%d$')
    end
    if code and not confirmed[code] then confirmed[code]=true; return end
    warnings[#warnings+1]=s
end
function new_global_trigger(id,name,event,enabled)
    assert(not ids[id] and enabled)
    ids[id]=name
    if id==50031 then return {} end -- existing ECA dodge bridge also listens to pre-damage
    local key = type(event)=='table' and event[2] or event
    assert(not events[key],key)
    events[key]={}
    return events[key]
end
local cfg = require 'sanguo_audio_ids'
local reverse={}
for name,id in pairs(cfg.ids) do
    assert(id >= 134301000 and id <= 134301145 and not reverse[id])
    reverse[id]=name
end
GameAPI = {
    get_client_role=function() return player end,
    get_cur_game_time=function() return {float=function() return clock end} end,
    add_local_timer=function(_,fn) table.insert(pending,fn) end,
    add_local_repeat_timer=function(_,fn) assert(not tick); tick=fn; return 901 end,
    cancel_local_timer=function(id) assert(id==901);cancelled=true end,
    get_trigger_variable_sound_entity=function() return camp end,
    get_trigger_variable_boolean=function(key)
        if key=='局内招募_正式关卡' then return active end
        if key=='镜像挑战模式' then return mirror end
        error(key)
    end,
    get_trigger_variable_integer=function(key) return assert(state[key],key) end,
    get_custom_param=function(dict,k) return dict[k] end,
    play_sound_for_player=function(role,id,loop,fi,fo,vol)
        local code=assert(reverse[id])
        assert(role==player and vol>0 and vol<=100 and fi>=0 and fo>=0)
        local h={code=code,vol=vol}
        counts[code]=(counts[code] or 0)+1
        if loop then assert(not playing[code]);playing[code]=h end
        return h
    end,
    set_sound_volume=function(role,h,v) assert(role==player);h.vol=v end,
    stop_sound=function(role,h) assert(role==player);playing[h.code]=nil end,
}
game_api=GameAPI
dofile((map and original or folder) .. '/main.lua')
local function emit(key,data) assert(events[key],key).on_event(nil,nil,nil,data or {}) end
local function step(stage,wave,paid,seconds,pause)
    state['当前游戏进程阶段'],state['当前进程所在波次编号']=stage,wave
    state['波次奖励_已结算波'],state['波次奖励_计时状态']=paid,pause and 2 or 1
    clock=clock+seconds
    tick()
end
local function flush()
    while #pending>0 do table.remove(pending,1)() end
end
local function finish(win) emit(1990730222,{__c_param_dict={['是否胜利']=win}}) end
emit('ET_GAME_INIT')
emit(1591552702)
assert(events['ET_UNIT_BE_HURT_COMPLETE'] and events['choosePartner'])
if arg[2]=='fallback' then
    assert(voice_entry==folder:match('maps/(%w+)/script'))
    active=true
    state['玩家挑战难度']=1
    local zf='VO:134270097'
    reverse[134302004]=zf
    local owner=1
    local unit={api_get_key=function() return 134270097 end,api_get_role_id=function() return owner end}
    globalapi={is_unit_alive=function(u) return u==unit end}
    GameAPI.get_unit_by_id=function(id) if id==38 then return unit end end
    local function cast()
        emit('ET_ABILITY_SP_END',{__ability={
            api_get_ability_id=function() return 134223225 end,
            api_get_owner=function() return unit end,
        }})
    end
    step(1,1,0,1)
    owner=31;emit('ET_UNIT_BORN',{__unit_id=38});step(1,1,0,1);assert(not counts[zf])
    owner=1;emit('ET_UNIT_BORN',{__unit_id=38});step(1,1,0,1);assert(counts[zf]==1)
    step(2,1,0,5);cast();assert(counts[zf]==1)
    emit(1646669129,{__c_param_dict={['阶段编号']=0}})
    step(2,1,0,1);owner=31;cast();assert(counts[zf]==1)
    owner=1;cast();step(2,1,0,5);cast();assert(counts[zf]==2)
elseif arg[2]=='voices' then
    assert(voice_entry==folder:match('maps/(%w+)/script'))
    local party, stopped = {}, 0
    local function add(slot, key, role, alive)
        party['主HUD_头像单位_'..slot] = {
            api_get_key=function() return key end,
            api_get_role_id=function() return role or 1 end,
            api_is_alive=function() return alive~=false end,
        }
    end
    local function click(i, who)
        emit('主HUD_'..i..'_选择',{__role_id=who or 1})
        emit('主HUD_'..i..'_头像点击',{__role_id=who or 1})
    end
    local stop = GameAPI.stop_sound
    GameAPI.stop_sound = function(role,h)
        if h.code:match('^VO:') then stopped=stopped+1 end
        stop(role,h)
    end
    GameAPI.get_kv_pair_value_unit_entity = function(_,k) return party[k] end
    local zf,gy,zy='VO:134270097','VO:134274301','VO:134229701'
    reverse[134302004],reverse[134302026],reverse[134302005]=zf,gy,zy
    add(1,134270097);add(2,134274301);add(3,134229701,31);add(4,134229701,1,false)
    state['玩家挑战难度']=1
    active,mirror=true,true
    step(1,1,0,1);click(1);assert(not counts[zf])
    mirror=false
    step(1,1,0,1);click(2);assert(counts[zf]==1 and not counts[gy])
    step(1,1,0,3);click(1);click(2,2);click(3);click(4)
    assert(counts[zf]==1 and not counts[gy] and not counts[zy])
    click(2);assert(counts[gy]==1)
    add(10,134229701)
    step(1,1,0,0.5);assert(not counts[zy])
    step(1,1,0,2);assert(counts[zy]==1)
    step(2,1,0,0.1);assert(stopped==0)
    step(1,2,1,6);assert(counts[zf]==1 and counts[gy]==1 and counts[zy]==1)
    step(2,2,1,1,true);click(10);assert(counts[zy]==1)
    step(2,2,1,1);click(10);assert(counts[zy]==2)
    finish(true);assert(stopped==1)
    step(3,2,1,6);click(1);assert(counts[zf]==1)
    emit(1646669129,{__c_param_dict={['阶段编号']=0}})
    step(1,1,0,1);assert(counts[zf]==2)
elseif arg[2]=='camp' or (folder:find('map3') and arg[2]~='battle') then
    camp={code='M01'}
    tick();tick()
    assert(not counts.M01 and camp.vol==43 and counts.S64==1 and counts.S65==1)
    emit(1634877827)
    tick()
    assert(not next(playing))
else
    active,mirror=true,true
    step(1,1,0,1)
    assert(not next(playing))
    mirror=false
    state['玩家挑战难度']=15
    step(1,1,0,1)
    assert(playing.M03)
    emit(1646669129,{__c_param_dict={['阶段编号']=2}})
    step(1,1,0,1)
    assert(not counts.M02)
    step(2,1,0,1)
    assert(playing.M02 and not playing.M03 and playing.S41 and counts.S21==1)
    step(2,1,0,1,true)
    assert(not playing.S41 and playing.M02.vol==14)
    step(2,1,0,1)
    assert(playing.M02.vol==43 and counts.M02==1 and counts.S21==1)
    step(1,2,1,2)
    assert(playing.M02.vol==21 and not playing.S41)
    step(1,2,1,2)
    flush()
    assert(not counts.S22 and counts.S23==1 and counts.S24==1)
    step(2,2,1,1)
    assert(counts.M02==1)
    step(1,2,1,1)
    assert(counts.S103==1 and not counts.S22)
    step(1,2,1,9)
    assert(playing.M03 and not playing.M02)
    step(1,3,2,1)
    assert(not counts.S79)
    step(2,11,10,2)
    assert(playing.M04 and not playing.M03)
    step(2,20,19,2)
    assert(playing.M05 and not playing.M04)
    finish(true);finish(true)
    step(3,21,20,1)
    flush()
    assert(counts.S25==1 and not counts.J01 and not counts.J02 and not next(playing))
    emit(1646669129,{__c_param_dict={['阶段编号']=0}})
    state['玩家挑战难度']=1
    step(2,3,2,2)
    assert(playing.M02)
    step(2,4,3,2)
    assert(playing.M05)
    finish(false);finish(false);tick()
    assert(counts.S25==2 and not counts.J02 and not counts.J01 and not next(playing))
end
emit('ET_GAME_END')
for code in pairs(counts) do assert(confirmed[code],code) end
assert(cancelled and #warnings==0,table.concat(warnings,';'))
real_print('Pass: '..folder)
