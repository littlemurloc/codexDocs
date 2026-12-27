-- Run from the workspace root with Lua 5.4.
local handlers, ids, timers, sounds = {}, {}, {}, {}
local values, panels, saves, party = {}, {}, {}, {}
local role = { api_get_role_id = function() return 1 end }
function role:get_save_table_key_value(slot, row, key)
    return saves[slot][row][key]
end
function role:get_save_data_table_value(slot) return saves[slot] end

local now = 0
GameAPI = {
    get_kv_pair_value_integer = function(_, key) return values[key] or 0 end,
    get_kv_pair_value_unit_entity = function(_, key) return party[key] end,
    get_ui_comp_visible = function(_, key) return panels[key] == true end,
    add_local_timer = function(delay, fn)
        timers[#timers + 1] = function() now = now + delay; fn() end
    end,
}
local A = {
    listen = function(id, name, event, callback)
        assert(id >= 50170 and id <= 50599 and not ids[id], name)
        ids[id] = true
        local key = event
        if type(event) == 'table' then
            assert(event[1] == 'ET_TRIGGER_COMPONENT_EVENT')
            key = event[2]
        else
            assert(event == 'ET_UI_PREFAB_CREATE_EVENT')
        end
        assert(not handlers[key], name)
        handlers[key] = callback
    end,
    now = function() return now end,
    local_player = function() return role end,
    play = function(sound, group, cd, volume)
        assert(group and cd > 0 and volume > 0 and volume <= 100)
        sounds[#sounds + 1] = sound
    end,
}
dofile('tools/y3_audio/ui.lua')(A)

local count = 0
for name in pairs(handlers) do
    count = count + 1
    for _, term in ipairs({'技能', '特殊能力', '悬停', '移入', '离开', '结算', '阶段确认', '自动施法', '波次'}) do
        assert(not name:find(term, 1, true), name)
    end
    if name ~= 'ET_UI_PREFAB_CREATE_EVENT' then
        handlers[name]({__role_id = 2, __ui_event_name = name})
        handlers[name]({__ui_event_name = name})
    end
end
assert(count > 300 and #sounds == 0 and #timers == 0)
local function emit(name, arg)
    assert(handlers[name], name)({__role_id = 1, __ui_event_name = name, __str1 = arg})
end
local function prefab(uid, id)
    handlers.ET_UI_PREFAB_CREATE_EVENT({__role_id = id or 1, __ui_prefab = uid, __ui_prefab_ins = {}})
end
local function check(expected)
    while #timers > 0 do table.remove(timers, 1)() end
    local got = table.concat(sounds, ' ')
    assert(got == expected, 'expected [' .. expected .. '], got [' .. got .. ']')
    sounds = {}
end

emit('安全区新外层_阵容__c7131d81')
emit('安全区选关_返回营地')
emit('主HUD_10_头像点击')
check('S04 S03 S63')

-- No unconfirmed success cues even with a pre-existing popup or selection.
saves[16] = {[1] = {['当前升星进度'] = 2}}
saves[17] = {[2] = {['星级状态'] = 1}}
saves[20] = {{['携带'] = 0}, {['携带'] = 0}, {['携带'] = 0}}
for _, name in ipairs({
    'upgradePartner', '安全区内页_升星', '伙伴单抽bt_0', '军藏_十连__a1a6ee95',
    '军藏_寻访__c46a6a7a', '军藏_确定__cb8a7aae', 'confirmPartner',
    'equipmentTransferConfirm_0', 'equipmentTransferUnequip_0', 'equipmentReroll_0',
}) do
    emit(name, '1')
    check('S01')
end
emit('upgradePartner', '1')
saves[16][1]['当前升星进度'] = 3
check('S01 S06')
emit('upgradeTroopSubStar', '2')
saves[17][2]['星级状态'] = 2
check('S01 S07')
saves[14] = {[3] = {['成就达成状态'] = 1}}
emit('claimAcheivementRewards', '伙伴切页-3')
saves[14][3]['成就达成状态'] = 2
check('S01 S08')
emit('claimAcheivementRewards', '伙伴切页-3')
check('S01')
emit('joinBattle')
saves[16][1]['是否上阵'], saves[16][1]['上阵9宫格'] = true, 2
check('S01 S18')
emit('9宫格Hero放置')
saves[16][1]['上阵9宫格'] = 3
check('S01 S19')
emit('confirmPartner')
party['主HUD_头像单位_1'] = {}
check('S01 S18')
emit('伙伴单抽bt_0')
values['安全区抽取演出_序号'], values['安全区抽取演出_待收尾'] = 1, 1
check('S01 S12')

emit('军藏_十连__a1a6ee95')
values['军藏_弹窗'], values['军藏_最高档'] = 4, 5
table.remove(timers, 1)()
values['军藏_弹窗'] = 2
check('S01 S70 S71')
values['军藏_弹窗'] = 0
emit('军藏_寻访__c46a6a7a')
values['军藏_弹窗'] = 5
check('S01 S72')
emit('军藏_确定__cb8a7aae')
saves[20][2]['携带'] = 11
check('S01 S73')

local bag, offers = 'dd26276c-44ef-52c7-91e5-a217b48f59ed', '75335536-3ea6-5ebf-a8f5-fa118cabc825'
panels[offers] = true
values['装备报价ID_2'] = 8
emit('equipmentOffer2_0')
panels[offers], panels[bag], values['装备已选物品'] = false, true, 8
check('S01 S08')
values['装备目标英雄序号'], values['装备目标格'] = 1, 2
emit('equipmentTransferConfirm_0')
check('S01')
emit('equipmentTransferConfirm_0')
values['装备目标英雄序号'], values['装备目标格'], values['装备已选物品'] = 0, 0, 0
check('S01 S20')
values['装备目标英雄序号'], values['装备目标格'] = 1, 2
emit('equipmentTransferUnequip_0')
values['装备目标英雄序号'], values['装备目标格'] = 0, 0
check('S01 S78')
values['装备目标英雄序号'], values['装备目标格'], values['装备已选物品'] = 1, 2, 8
emit('equipmentTransferConfirm_0')
emit('equipmentTransferUnequip_0')
values['装备目标英雄序号'], values['装备目标格'], values['装备已选物品'] = 0, 0, 0
check('S01 S01 S78')

local cards = '11292123-d45f-4210-b70e-1f65aebbb8c9'
emit('refreshBT_0')
prefab(cards, 2)
now = now + 1
prefab(cards)
check('S01')
emit('refreshBT_0')
prefab(cards)
prefab(cards)
check('S01 S74')
emit('choose军略牌')
values['军略日志_流水序号'] = 1
check('S16')
emit('choose军略牌')
panels['35b3354c-83e1-5689-8748-70d998994ed8'] = true
check('S16 S17')
emit('确定替换军略卡牌')
panels['7939a92a-5632-4363-b836-a4204e7805fd'] = true
check('S01 S77')
prefab('6ba78ff3-b1dc-5fa5-a49a-319498d0bd21')
check('')
prefab('6ba78ff3-b1dc-5fa5-a49a-319498d0bd21')
values['挂机界面_奖励弹框序号'] = 1
panels['703f6684-fa00-56fc-b683-8585b6f038bf'] = true
check('S69')
print('UI audio replay OK: ' .. count .. ' unique listeners (' .. 50170 .. '..' .. (50169 + count) .. ')')
