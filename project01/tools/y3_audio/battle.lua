-- map3 native events. Keep all configuration here so the module can be copied alone.
local heroes, casts, weapons = {}, {}, {}
local function hero(unit, weapon, a, first, b, second, c, third)
    heroes[unit], weapons[unit] = true, weapon
    casts[a] = {unit, first}
    casts[b] = {unit, second}
    casts[c] = {unit, third}
end

-- 单位技能配置表, slots 1-3, in order. Passive signatures are NOT cast sounds.
hero(134235305, 'spear', 134259221,'S55',  134248066,'S54',  134259394,'S48')  -- 吕布
hero(134230636, 'bow',   134223239,'S93',  134280536,'S56',  134266460,'S47')  -- 黄忠
hero(134235416, 'blade', 134239928,'S120', 134266613,'S108', 134276391,'S48')  -- 吕蒙
hero(134270097, 'spear', 134223225,'S123', 134268037,'S110', 134278144,'S53')  -- 张飞
hero(134229701, 'spear', 134238829,'S48',  134271401,'S124', 134275990,'S121') -- 赵云
hero(134236938, 'blade', 134232470,'S53',  134269479,'S108', 134265726,'S109') -- 夏侯惇
hero(134245859, 'blade', 134228529,'S52',  134256840,'S53',  134263195,'S59')  -- 刘备
hero(134268516, 'magic', 134232552,'S114', 134248064,'S50',  134272691,'S58')  -- 诸葛亮
hero(134262145, 'magic', 134230908,'S115', 134219918,'S119', 134268586,'S126') -- 司马懿
hero(134232125, 'bow',   134235613,'S127', 134244603,'S119', 134266021,'S93')  -- 甘宁
hero(134267035, 'blade', 134228461,'S54',  134253524,'S49',  134231116,'S128') -- 曹仁
hero(134249908, 'blade', 134273207,'S129', 134267273,'S49',  134267726,'S51')  -- 典韦
hero(134235822, 'blade', 134255058,'S48',  134273095,'S130', 134240904,'S51')  -- 张辽
hero(134268301, 'horse', 134228583,'S48',  134264317,'S131', 134222927,'S51')  -- 马超
hero(134260324, 'magic', 134235373,'S119', 134231070,'S53',  134260801,'S132') -- 荀彧
hero(134219460, 'bow',   134219500,'S133', 134222169,'S108', 134219344,'S51')  -- 孙尚香
hero(134264969, 'blade', 134259517,'S134', 134273833,'S119', 134275696,'S108') -- 太史慈
hero(134276481, 'bow',   134275177,'S115', 134256160,'S111', 134263364,'S135') -- 夏侯渊
hero(134242131, 'blade', 134283918,'S54',  134283919,'S110', 134283921,'S53')  -- 许褚
hero(134260498, 'blade', 134283924,'S49',  134283926,'S110', 134283928,'S51')  -- 孙策
hero(134255426, 'blade', 134283931,'S119', 134283933,'S118', 134283935,'S54')  -- 孟获
hero(134230459, 'magic', 134284040,'S52',  134284042,'S50',  134284044,'S53')  -- 大乔
hero(134249677, 'bow',   134284020,'S93',  134284022,'S118', 134284024,'S111') -- 张郃
hero(134255270, 'bow',   134284030,'S112', 134284032,'S112', 134284034,'S113') -- 祝融
hero(134256942, 'bow',   134284010,'S93',  134284012,'S111', 134284014,'S53')  -- 韩当
hero(134274301, 'blade', 134284050,'S49',  134284052,'S48',  134284054,'S51')  -- 关羽
hero(134287001, 'magic', 134287011,'S115', 134287013,'S54',  134287015,'S50')  -- 貂蝉

-- editorunit: friendly soldier, enemy soldier, formation captain.
local captains = {}
local function troop(weapon, friendly, enemy, captain)
    weapons[friendly], weapons[enemy], weapons[captain] = weapon, weapon, weapon
    captains[captain] = true
end
troop('blade',  134270627, 134258132, 134222862)
troop('spear',  134278489, 134231603, 134267990)
troop('shield', 134236300, 134255117, 134233924)
troop('bow',    134281982, 134224536, 134230974)
troop('horse',  134278285, 134247767, 134222406)

-- 武将 KV 默认普攻类型 and soldier common_atk. Do not treat arbitrary
-- abilities reporting __is_normal_hit as attacks (including 仆从特殊能力表).
local attacks = {
    [134269839] = true, [134270652] = true,
    [134221302] = true, [134220019] = true,
}
local special = {
    [134264096] = true, [134251949] = true,
    [134237798] = true, [134277652] = true,
}
local passiveHits = {
    [134259316] = {134236938, 'S125'}, -- 刚烈反斩
    [134283901] = {134242131, 'S136'}, -- 虎势震地
    [134283925] = {134260498, 'S137'}, -- 潮势冲斩
    [134284021] = {134249677, 'S140'}, -- 雁阵齐射
    [134284011] = {134256942, 'S142'}, -- 备矢援射
    [134287016] = {134287001, 'S60'},  -- 断弦, not the first three reflections
}
local swings = {
    blade = {'S26','S27','S83'}, spear = {'S28','S29','S84'},
    bow = {'S32','S33','S86'},
}
swings.horse, swings.shield = swings.spear, swings.blade
local arrows, flight = {'S34','S35','S87'}, {'S93','S94'}
local metal, armor = {'S37','S38','S88'}, {'S39','S40','S89'}
local shield, cavalry = {'S30','S31','S85'}, {'S91','S92'}
local critical, dodge, fallen = {'S95','S96','S97'}, {'S106','S107'}, {'S43','S44'}

local function positive(value)
    if not value then return false end
    if type(value) ~= 'number' then value = value:float() end -- py.Fixed
    return value > 0
end

return function(A)
    -- Role 31 is shared by enemy squads. Require the local side of each
    -- exchange, even when both armies use identical hero templates.
    local enemy = 31
    local function localRole()
        local player = GameAPI.get_client_role()
        return player and player:api_get_role_id()
    end

    local function exchange(data)
        local source, target = data.__source_unit, data.__target_unit
        if not source or not target then return end
        local from, to = source:api_get_role_id(), target:api_get_role_id()
        local me = localRole()
        if not me or me == enemy then return end
        if not ((from == me and to == enemy) or (from == enemy and to == me)) then return end
        local src, dst = source:api_get_key(), target:api_get_key()
        if weapons[src] and weapons[dst] then return src, dst, to end
    end

    local function signature(sound)
        A.play(sound, 'battle.signature', 0.42, 65)
    end

    local function listen(id, name, event, callback)
        A.listen(id, name, event, function(data)
            if data and A.fighting() then callback(data) end
        end)
    end

    listen(50151, '战斗音效-出手', 'ET_ABILITY_SP_END', function(data)
        local ability = data.__ability
        if not ability then return end
        local id = ability:api_get_ability_id()
        local cast = casts[id]
        if not cast and not attacks[id] then return end
        local owner = ability:api_get_owner()
        if not owner then return end
        local key, role, me = owner:api_get_key(), owner:api_get_role_id(), localRole()
        if not weapons[key] or not me or me == enemy then return end
        if role ~= me and role ~= enemy then return end
        local targetId = data.__ability_target_unit_id
        if targetId and targetId > 0 then
            local target = GameAPI.get_unit_by_id(targetId)
            if not target or not weapons[target:api_get_key()] then return end
            local targetRole = target:api_get_role_id()
            if targetRole ~= me and (role ~= me or targetRole ~= enemy) then return end
            if attacks[id] and targetRole == role then return end
        elseif role ~= me then
            return
        end
        if role == me and heroes[key] and A.first_hero_action then A.first_hero_action(key) end
        if cast then
            if cast[1] ~= key then return end
            local sound = cast[2]
            local index = tonumber(sound:sub(2))
            if (index >= 55 and index <= 60) or index >= 122 then
                signature(sound)
            elseif sound == 'S93' then
                A.pick(flight, 'battle.skill', 0.32, 50)
            else
                A.play(sound, 'battle.skill', 0.32, 55)
            end
        else
            local pool = swings[weapons[key]]
            if pool then A.pick(pool, 'battle.swing', 0.15, 32) end
        end
    end)

    listen(50152, '战斗音效-闪避', 'ET_UNIT_BE_HURT_BEFORE_APPLY', function(data)
        local state = data.__damage_result_state
        if not state or not GameAPI.get_cur_damage_is_miss(state) then return end
        local id = data.__ability and data.__ability:api_get_ability_id()
        if attacks[id] and exchange(data) then A.pick(dodge, 'battle.dodge', 0.42, 43) end
    end)

    listen(50153, '战斗音效-命中', 'ET_UNIT_BE_HURT_COMPLETE', function(data)
        local id = data.__ability and data.__ability:api_get_ability_id()
        local passive, cast = passiveHits[id], casts[id]
        if not (attacks[id] or passive or cast) or not positive(data.__damage) then return end
        local src, dst = exchange(data)
        if not src then return end
        if passive then
            if src == passive[1] then signature(passive[2]) end
            return
        end
        if cast and cast[1] ~= src then return end
        local pool
        if data.__is_critical_hit then
            pool = critical
        elseif cast then
            return -- cast already sounded; no extra hit per tick or target
        elseif weapons[dst] == 'shield' then
            pool = shield
        elseif weapons[src] == 'bow' then
            pool = arrows
        elseif weapons[src] == 'horse' then
            pool = cavalry
        elseif heroes[dst] or captains[dst] then
            pool = armor
        else
            pool = metal
        end
        A.pick(pool, 'battle.hit', 0.17, 36)
    end)

    listen(50154, '战斗音效-阵亡', 'ET_UNIT_DIE', function(data)
        if data.__ability and special[data.__ability:api_get_ability_id()] then return end
        local src, dst, role = exchange(data)
        if not src then return end
        if heroes[dst] or captains[dst] then
            if role == enemy then
                A.play('S46', 'battle.defeat', 0.75, 62)
            else
                A.play('S45', 'battle.loss', 2.8, 65)
            end
        else
            A.pick(fallen, 'battle.fallen', 0.50, 34)
        end
    end)

    -- Local-only passives without a reliable opposing unit in the event.
    local function mine(unit, key)
        if not unit or unit:api_get_key() ~= key then return false end
        local me = localRole()
        return me and me ~= enemy and unit:api_get_role_id() == me
    end

    listen(50155, '战斗音效-狂化', 'ET_OBTAIN_MODIFIER', function(data)
        if data.__modifier and data.__modifier:api_get_modifier_key() == 134283939
            and mine(data.__owner_unit, 134255426) then signature('S138') end
    end)

    listen(50156, '战斗音效-破隐', 'ET_LOSS_MODIFIER', function(data)
        local owner = data.__owner_unit
        if data.__modifier and data.__modifier:api_get_modifier_key() == 134240706
            and mine(owner, 134235416) and owner:api_is_alive() then signature('S122') end
    end)

    -- Stacks include a base layer. 虎势 releases at 4; 炎种 awards 火势 on explosion.
    listen(50157, '战斗音效-震地炎爆', 'ET_MODIFIER_LAYER_CHANGE', function(data)
        local buff = data.__modifier
        if not buff or (data.__layer_change_values or 0) <= 0 then return end
        local key = buff:api_get_modifier_key()
        if key == 134284036 and (buff:api_get_modifier_layer() or 0) > 1
            and mine(data.__owner_unit, 134255270) then
            signature('S141')
        elseif key == 134283902 and buff:api_get_modifier_layer() == 4
            and mine(data.__owner_unit, 134242131) then
            signature('S136')
        end
    end)

    -- customevent.conf: 武威 sends 2099456004 only after a confirmed execution;
    -- 凝露 sends 2099456003 after healing (also shared by its second target).
    local function passive(id, event, key, sound)
        listen(id, '战斗音效-' .. sound, {'ET_EVENT_CUSTOM',event}, function(data)
            if not data.__c_param_dict then return end
            local unit = GameAPI.get_custom_param(data.__c_param_dict, '触发单位')
            if mine(unit, key) then signature(sound) end
        end)
    end
    passive(50158, 2099456004, 134274301, 'S57')
    passive(50159, 2099456003, 134230459, 'S139')
end
