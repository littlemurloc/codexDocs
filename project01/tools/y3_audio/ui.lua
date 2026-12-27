-- map3: native new_global_trigger data, not the converted y3.game:event fields.
return function(A)
    local api = GameAPI
    local next_id = 50170

    local function local_role(data)
        if not data or not data.__role_id then return end
        local role = A.local_player()
        if role and role:api_get_role_id() == data.__role_id then return role end
    end

    local function result(sound)
        A.play(sound, 'ui.result', 0.12, 78)
    end

    -- Only local, read-only checks. A missing API or an already completed ECA
    -- leaves the neutral tap intact; elapsed time alone never proves success.
    local function later(role, delay, check)
        local id = role:api_get_role_id()
        api.add_local_timer(delay, function()
            local current = A.local_player()
            if current and current:api_get_role_id() == id then
                pcall(check, current)
            end
        end)
    end

    local function kv(role, key)
        return api.get_kv_pair_value_integer(role, key)
    end

    local function visible(role, uid)
        return api.get_ui_comp_visible(role, uid)
    end

    local function saved(role, slot, row, field)
        return role:get_save_table_key_value(slot, row, field, '', nil, '')
    end

    local probes = {}
    local function increase(slot, field, sound)
        return function(role, data)
            local row = tonumber(data.__str1)
            if not row then return end
            local before = saved(role, slot, row, field)
            later(role, 0.06, function(player)
                local after = saved(player, slot, row, field)
                if type(before) == 'number' and after == before + 1 then result(sound) end
            end)
        end
    end
    probes.upgradePartner = increase(16, '当前升星进度', 'S06')
    probes.upgradeTroopMainStar = increase(17, '星级状态', 'S07')
    probes.upgradeTroopSubStar = probes.upgradeTroopMainStar
    probes.claimAcheivementRewards = function(role, data)
        local row = tonumber(data.__str1:match('%-(%d+)$'))
        if not row or saved(role, 14, row, '成就达成状态') ~= 1 then return end
        later(role, 0.06, function(player)
            if saved(player, 14, row, '成就达成状态') == 2 then result('S08') end
        end)
    end

    local function formation(role)
        local slots = {}
        for index, row in pairs(role:get_save_data_table_value(16)) do
            if type(row) == 'table' and row['是否上阵'] == true then
                slots[index] = row['上阵9宫格']
            end
        end
        return slots
    end

    local function camp_team(role)
        local before = formation(role)
        later(role, 0.06, function(player)
            for index, pos in pairs(formation(player)) do
                if pos > 0 and pos ~= before[index] then
                    result(before[index] and 'S19' or 'S18')
                    return
                end
            end
        end)
    end
    probes.joinBattle = camp_team
    probes['安全区内页_上下阵'] = camp_team
    probes['9宫格Hero放置'] = camp_team

    -- universe04 refreshes these HUD slots after creating the recruited unit.
    local function team_size(role)
        local count = 0
        for i = 1, 10 do
            if api.get_kv_pair_value_unit_entity(role, '主HUD_头像单位_' .. i) then
                count = count + 1
            end
        end
        return count
    end
    probes.confirmPartner = function(role)
        local before = team_size(role)
        later(role, 0.08, function(player)
            if team_size(player) > before then result('S18') end
        end)
    end

    local inventory = 'dd26276c-44ef-52c7-91e5-a217b48f59ed'
    local offers = '75335536-3ea6-5ebf-a8f5-fa118cabc825'
    for i = 1, 3 do
        probes['equipmentOffer' .. i .. '_0'] = function(role)
            local offer = kv(role, '装备报价ID_' .. i)
            if offer <= 0 or not visible(role, offers) then return end
            later(role, 0.06, function(player)
                if visible(player, offers) == false and visible(player, inventory)
                    and kv(player, '装备已选物品') == offer then result('S08') end
            end)
        end
    end

    -- A subsequent inventory action may clear the same fields. Never attribute
    -- that reset to an earlier, rejected transfer.
    local inventory_revision = 0
    local function transfer(role, _, name)
        local revision = inventory_revision
        if kv(role, '装备目标英雄序号') <= 0 or kv(role, '装备目标格') <= 0 then return end
        local equip = name == 'equipmentTransferConfirm_0'
        if equip and kv(role, '装备已选物品') <= 0 then return end
        later(role, 0.06, function(player)
            if revision == inventory_revision and visible(player, inventory)
                and kv(player, '装备目标英雄序号') == 0 and kv(player, '装备目标格') == 0
                and kv(player, '装备已选物品') == 0 then
                result(equip and 'S20' or 'S78')
            end
        end)
    end
    probes.equipmentTransferConfirm_0 = transfer
    probes.equipmentTransferUnequip_0 = transfer
    probes.equipmentReroll_0 = function(role)
        local before = {}
        for i = 1, 3 do before[i] = kv(role, '装备报价ID_' .. i) end
        later(role, 0.06, function(player)
            for i = 1, 3 do
                local after = kv(player, '装备报价ID_' .. i)
                if before[i] and after > 0 and before[i] ~= after then
                    result('S74')
                    return
                end
            end
        end)
    end

    local function card(role)
        -- The log serial also advances for invalid instances. Use the actual
        -- reveal and synthesis panels, not that serial or a refresh request.
        local merge = '7939a92a-5632-4363-b836-a4204e7805fd'
        local fly = '35b3354c-83e1-5689-8748-70d998994ed8'
        local merged, shown = visible(role, merge), visible(role, fly)
        later(role, 0.08, function(player)
            if merged == false and visible(player, merge) then
                result('S77')
            elseif shown == false and visible(player, fly) then
                result('S17')
            end
        end)
    end
    probes['choose军略牌'] = card
    probes['确定替换军略卡牌'] = card

    local function draw(role, _, name)
        local key = '安全区抽取演出_序号'
        local before = kv(role, key) or 0
        local mode = name:find('伙伴', 1, true) and 1 or 2
        later(role, 0.06, function(player)
            local serial = kv(player, key)
            if not serial or serial <= before or kv(player, '安全区抽取演出_待收尾') ~= mode then return end
            -- The draw ECA plays the opening cue at the accepted count branch.
            later(player, 1.25, function(current)
                if kv(current, key) ~= serial or kv(current, '安全区抽取演出_待收尾') ~= mode then return end
                local gold = mode == 1 and 'd10c7486-4f5f-5f64-ac32-17845465dba2'
                    or '0c840130-55a4-5c9a-9dcc-9f8d67a8d2de'
                result(visible(current, gold) and 'S71' or 'S12')
            end)
        end)
    end
    probes['伙伴单抽bt_0'] = draw
    probes['伙伴十抽bt_0'] = draw
    probes['兵种养成单抽bt_0'] = draw
    probes['兵种养成十抽bt_0'] = draw

    -- 军藏_展示结果: 4 = opening, 2 = results. Only 寻访英魂 opens
    -- panel 5 on the search path. Skip/close cannot manufacture a reveal.
    local chest
    local function treasure(role, _, name)
        local panel = '军藏_弹窗'
        if kv(role, panel) ~= 0 then return end
        later(role, 0.06, function(player)
            local state = kv(player, panel)
            if name == '军藏_寻访' then
                if state == 5 then result('S72') end
            elseif state == 4 then
                local tier = kv(player, '军藏_最高档')
                local token = {}
                chest = token
                result(name == '军藏_十连' and 'S70' or 'S11')
                later(player, 2.08, function(current)
                    if chest ~= token or kv(current, panel) ~= 2 then return end
                    if visible(current, 'b7ad1724-0ca3-5da2-8cea-a2f5d71c2e26') then
                        result('S67')
                    elseif tier == 5 then result('S71')
                    elseif tier == 4 then result('S13')
                    else result('S14') end
                end)
            end
        end)
    end
    probes['军藏_单抽'] = treasure
    probes['军藏_十连'] = treasure
    probes['军藏_寻访'] = treasure

    local function relic(role)
        local before = {}
        for i = 1, 3 do before[i] = saved(role, 20, i, '携带') end
        later(role, 0.06, function(player)
            for i = 1, 3 do
                local after = saved(player, 20, i, '携带')
                if type(after) == 'number' and after > 0 and after ~= before[i] then
                    result('S73')
                    return
                end
            end
        end)
    end
    probes['军藏_携带'] = relic
    probes['军藏_确定'] = relic
    probes['军藏_遗获携带'] = relic

    -- Prefabs can also be built by initialization. Only correlate new
    -- instances with the matching, recent local UI request.
    local waiting = {}
    local function expect(uid, sound)
        return function()
            waiting[uid] = { at = A.now(), sound = sound }
        end
    end
    local recruit = '52e812b1-2cfd-4fd3-9d6d-dc63b0f7aaa2'
    local strategy = '11292123-d45f-4210-b70e-1f65aebbb8c9'
    local reward = '072e09aa-b459-4e5a-b366-0e8d88d5de66'
    probes['战斗HUD_招募武将_0'] = expect(recruit, 'S15')
    probes.refreshPartnerSummon = expect(recruit, 'S74')
    probes['战斗HUD_军略_0'] = expect(strategy, 'S15')
    probes.refreshBT_0 = expect(strategy, 'S74')
    probes['装备单抽bt_0'] = expect(reward, 'S14')
    probes['装备十抽bt_0'] = probes['装备单抽bt_0']
    probes['领取月卡奖励'] = expect(reward, 'S14')

    -- 营地奖励条目 is reused for previews; require the actual award popup.
    local function camp_reward(role)
        local key = '挂机界面_奖励弹框序号'
        local before = kv(role, key) or 0
        later(role, 0.06, function(player)
            if kv(player, key) > before and visible(player, '703f6684-fa00-56fc-b683-8585b6f038bf') then
                result('S69')
            end
        end)
    end

    A.listen(next_id, 'UI:prefab', 'ET_UI_PREFAB_CREATE_EVENT', function(data)
        local role = local_role(data)
        if not role or not data.__ui_prefab_ins then return end
        local uid = data.__ui_prefab
        if uid == '6ba78ff3-b1dc-5fa5-a49a-319498d0bd21' then
            pcall(camp_reward, role)
            return
        end
        local request = waiting[uid]
        if not request then return end
        waiting[uid] = nil
        local elapsed = A.now() - request.at
        if elapsed >= 0 and elapsed <= 0.35 then result(request.sound) end
    end)

    -- eventconfig.lua: 界面-消息 takes the exact editor event name.
    -- Only the action lookup drops the template suffix, never registration.
    local function bind(sound, events)
        for name in events:gmatch('%S+') do
            local action = name:gsub('__%x%x%x%x%x%x%x%x$', '')
            local probe = probes[action]
            next_id = next_id + 1
            A.listen(next_id, 'UI:' .. name, {'ET_TRIGGER_COMPONENT_EVENT', name}, function(data)
                local role = local_role(data)
                if not role or (data.__ui_event_name and data.__ui_event_name ~= name) then return end
                if name:find('equipment', 1, true) == 1 or name == '装备目标选择'
                    or name == '装备库存选择' or name == '战斗HUD_装备补给_0' then
                    inventory_revision = inventory_revision + 1
                end
                A.play(sound, 'ui.input', 0.075, sound == 'S01' and 46 or 62)
                if probe then pcall(probe, role, data, action) end
            end)
        end
    end

    bind('S01', [[
        伙伴单抽bt_0 伙伴十抽bt_0 兵种养成单抽bt_0 兵种养成十抽bt_0 装备单抽bt_0 装备十抽bt_0
        安全区内页_升星 安全区内页_上下阵 安全区抽取演出_跳过 安全区详情_补充
        upgradePartner upgradeTroopMainStar upgradeTroopSubStar joinBattle 9宫格Hero放置
        buyMainChar confirmMainChar 购买激活月卡 领取月卡奖励 claimAcheivementRewards
        执行装备bt_0 执行分解bt_0 一键放入bt_0 guajiConfirm 挂机确定按钮
        confirmChallengeIndex confirmPartner refreshPartnerSummon refreshBT_0
        战斗HUD_招募武将_0 战斗HUD_军略_0 战斗HUD_装备补给_0
        备战区布阵放置 确定替换军略卡牌 equipmentReroll_0
        equipmentOffer1_0 equipmentOffer2_0 equipmentOffer3_0
        equipmentTransferConfirm_0 equipmentTransferUnequip_0
    ]])
    bind('S02', '挂机奖励结果_确认')
    bind('S03', '安全区选关_返回营地 exitChallengePick 镜像选关_cancel equipmentInventoryBack_0')
    bind('S04', [[
        切页1按钮_0 切页2按钮_0 切页3按钮_0 切页主角按钮_0 切页月卡按钮_0
        副切页1按钮_0 副切页天赋按钮 副切页装备按钮 副切页兵种养成按钮
        成就副切页1按钮_0 成就副切页2按钮_0 成就副切页3按钮_0 成就副切页4按钮_0
        装备小切页bt_0 分解小切页bt_0 战斗HUD_已获军略切页_0 主动池切页bt_0 被动池切页bt_0
    ]])
    bind('S14', 'equipmentInventoryOpen_0 卡牌卡池按钮_0')
    bind('S16', 'choosePartner pickPartnerIndex choose军略牌 背包满选中要替换的军略卡牌')
    bind('S61', '暂停_0 挂机模式按钮_0 总属性详情bt showEquiptInfo attr_list_0 bag')
    bind('S62', [[
        恢复_0 安全区详情_关闭背景 安全区详情_关闭按钮 关闭bt_0 deleteBoard
        choosePartnerAbort equipmentClose_0 equipmentInventoryClose_0
    ]])
    bind('S63', [[
        镜像选关_pve map_choose chooseMainChar 主角preSelectShow pickAPartner
        9宫格Hero选择 选中兵种 筛选装备 备战区布阵选择 装备库存选择 装备目标选择
    ]])
    bind('S66', 'challengeIndex')
    for i = 1, 5 do
        bind('S63', '安全区内页_选择兵种_' .. i .. ' 安全区详情_兵种_' .. (i - 1))
    end
    for i = 1, 7 do bind('S63', '安全区英雄全览_' .. i) end
    for i = 1, 10 do
        local prefix = '主HUD_' .. i .. '_'
        local function selected(role)
            if A.hero_voice then A.hero_voice(role, i) end
        end
        probes[prefix .. '选择'] = selected
        probes[prefix .. '头像点击'] = selected
        bind('S63', prefix .. '选择 ' .. prefix .. '头像点击')
    end

    -- Exact enabled event_list names from map3/ui/安全区主界面.json.
    bind('S01', [[
        安全区新外层_挑战__2ab4e9c4 安全区新外层_退出__4fa6592d 安全区新外层_挑战__22f35efd
        安全区新外层_退出__a69a4474 安全区新外层_挑战__028621ad 安全区新外层_退出__9a26594f
        安全区新外层_挑战__642626a1 安全区新外层_退出__06c332d7 安全区新外层_挑战__06eecd92
        安全区新外层_退出__6e659e16 安全区新外层_挑战__1ce71393 安全区新外层_退出__2dbc9d5a
        安全区新外层_挑战__1a40fe57 安全区新外层_退出__74a8bd07 安全区新外层_挑战__096ffa6c
        安全区新外层_退出__0493945c 军藏_单抽__f6a590a9 军藏_十连__a1a6ee95
        军藏_兑换__f7a155ad 军藏_寻访__c46a6a7a 军藏_携带__0ad4ce52
        军藏_确定__cb8a7aae 军藏_查看关卡__a20a3558 军藏_跳过__393d60fa
        军藏_遗获携带__8e4464ac
    ]])
    bind('S02', [[
        安全区风格_确认__a968c4ff 军藏_知道__2ea4b713
    ]])
    bind('S03', [[
        安全区新外层_返回__730132d0 安全区新外层_返回__9b8e7d05 安全区新外层_返回__90af9388
        安全区新外层_返回__9a535263 安全区新外层_返回__a02001d1 安全区新外层_返回__cb22f8dc
        安全区新外层_返回__5e726567 安全区新外层_返回__3316e77e 军藏_返回__577366fd
        军藏_遗获返回__f06a5728
    ]])
    bind('S04', [[
        安全区新外层_阵容__c7131d81 安全区新外层_补给__de23f643 安全区新外层_兵种__937b92a3
        安全区新外层_兵种__54c71b1d 安全区新外层_阵容__715d2cc5 安全区新外层_补给__3e0b69ea
        安全区新外层_兵种__ff7f0243 安全区新外层_兵种__263b7b79 安全区新外层_阵容__93dfb1fc
        安全区新外层_补给__3cb4c1b5 安全区新外层_兵种__8662b490 安全区新外层_兵种__37e35987
        安全区新外层_阵容__dd5632e4 安全区新外层_补给__a9203b5e 安全区新外层_兵种__31acfbc1
        安全区新外层_兵种__82205b73 安全区新外层_阵容__a6ca588d 安全区新外层_补给__044c83ed
        安全区新外层_兵种__b6a1224c 安全区新外层_兵种__0b6a45ad 安全区新外层_阵容__69893bcf
        安全区新外层_补给__909429d3 安全区新外层_兵种__e3fb12b8 安全区新外层_兵种__e5f49e0a
        安全区新外层_阵容__b4917b9f 安全区新外层_补给__f29b54bc 安全区新外层_兵种__f7c1be3f
        安全区新外层_兵种__ab9e3fb7 安全区新外层_阵容__3b50df98 安全区新外层_补给__27847667
        安全区新外层_兵种__13cb30f0 安全区新外层_兵种__8b6def27 军藏_切页1__6b0ba392
        军藏_切页2__138f6d57 军藏_切页3__9971a9b2 军藏_前往图鉴__16067a8b
        军藏_上页__39efae03 军藏_下页__5547f740
    ]])
    bind('S14', [[
        军藏_记录__4a400736 军藏_遗记录__07ccf47b
    ]])
    bind('S61', [[
        安全区风格_展开__d7097b46 安全区新外层_设置__616535a8 军藏_军藏入口1__4e43cb53
        安全区风格_展开__722db6da 安全区新外层_设置__02a4de59 军藏_军藏入口2__8225632c
        安全区风格_展开__ac0b1741 安全区新外层_设置__fc117774 军藏_军藏入口3__1bb5e775
        安全区风格_展开__ed65c0b2 安全区新外层_设置__380a6c58 军藏_军藏入口4__f84395bd
        安全区风格_展开__211c71b4 安全区新外层_设置__7ac9d2cf 军藏_军藏入口5__d1cc7e9c
        安全区风格_展开__09775f9c 安全区新外层_设置__f2a0de06 军藏_军藏入口6__41c611e1
        安全区风格_展开__924d0948 安全区新外层_设置__6c6bb7bc 军藏_军藏入口7__6e6ec888
        安全区风格_展开__d580e9f5 安全区新外层_设置__5b6ac8f2 军藏_军藏入口8__49c493c2
        军藏_获取途径__3c630f6f 军藏_节点__6c880678 军藏_概率__84eab366
        军藏_加成__5e9d0e44 军藏_遗概率__d3c797e1 军藏_遗物赏鉴__ca8c0851
    ]])
    bind('S62', [[
        安全区风格_取消__722639f0 安全区风格_取消__2d63c24f 安全区风格_取消__aafce385
        军藏_关闭__a2048254 军藏_取消__0e43354d
    ]])
    bind('S63', [[
        安全区风格_选择__580448e1 安全区风格_选择__db04c2c8 安全区风格_选择__80efc91f
        安全区风格_选择__0ec0d524 安全区风格_选择__cf425b49 安全区风格_选择__f09f0bc5
        安全区风格_选择__1f356d94 安全区风格_选择__0a423eb1 军藏_选池1__422829a6
        军藏_选池2__cfb8d54a 军藏_选池3__2a21e52f 军藏_格1__6af78d34
        军藏_格2__efd72240 军藏_格3__d0bb2e83 军藏_格4__72e5a0df
        军藏_格5__76269912 军藏_格6__d2d6ccc2 军藏_格7__e262d19f
        军藏_格8__879a33b1 军藏_格9__b103dcdb 军藏_格10__1a75ce09
        军藏_格11__115567a5 军藏_格12__114089c8 军藏_槽1__11220c39
        军藏_槽2__9b5b6fdf 军藏_槽3__6a60ac33 军藏_遗选1__90e8c5b6
        军藏_遗选2__cba599ae 军藏_遗选8__9708f237 军藏_遗选11__5b824d22
        军藏_遗选12__95d1a494 军藏_遗选14__8dbc3582 军藏_遗选21__0dec7651
        军藏_遗选23__fde03dec 军藏_遗选31__32bd81da 军藏_遗选32__8286ed0a
        军藏_遗选3__003ee016 军藏_遗选4__498da4ad 军藏_遗选5__65226847
        军藏_遗选13__bb13e692 军藏_遗选15__4e32629f 军藏_遗选22__dfe47698
        军藏_遗选26__6f6bd090 军藏_遗选28__391cee77 军藏_遗选34__a5de6e18
        军藏_遗选35__a67f468b 军藏_遗选6__09f2239d 军藏_遗选10__791ae23c
        军藏_遗选16__0e341cb4 军藏_遗选17__f1b86ac6 军藏_遗选18__b32663dc
        军藏_遗选24__fa5228da 军藏_遗选27__22530fd6 军藏_遗选30__edddfb94
        军藏_遗选33__8602feb8 军藏_遗选36__d31c9be6 军藏_遗选7__11a9be32
        军藏_遗选9__a2a553d1 军藏_遗选19__d6fc7d16 军藏_遗选20__fe3773aa
        军藏_遗选25__fc1c7788 军藏_遗选29__65a1124f 军藏_遗选37__5d63c603
        军藏_遗选38__612af174 军藏_遗选39__b10a6b95 军藏_遗选40__1496f229
    ]])
end
