"""Small pilot-only guards for two late skill actions and a retired HUD control."""

from copy import deepcopy

import y3_bond_legacy_pilot as market
from y3_bond_wave_skip import node


eca, b, i = market.eca, market.b, market.i
HUANG = 'ability/134223239.json'
LV = 'ability/134259394.json'
WIND = 'ability/134248064.json'
LUMENG = 'ability/134243085.json'
HENGJIANG = 'ability/134283926.json'
MANWANG = 'ability/134283935.json'
LIUBEI_REGEN = 'ability/134221456.json'
REGEN_BUFF = 'modifier/134228469.json'
SELF_HEAL = 'modifier/134251180.json'
WHITE_AMBUSH = 'ability/134239928.json'
DANGYANG = 'ability/134223225.json'
SETTLEMENT = 'global_trigger/trigger/UI/通关结算信息.json'
REWARD_EVENT = 'global_trigger/trigger/UI/初始化主要事件处理.json'
REWARD_GRID = 'f586331d-0325-40c9-b459-c8e613adf09d'
REWARD_ROW = '2c88537e-4d15-572d-9f25-64bc79803e18'
LEGACY_REWARD_ROW = '6d4674a3-af99-4900-bcc3-9f686f5ff9dd'
TEAM_PANEL = '4a09b44e-eb10-4759-9e6c-27dd575aecd1'
DEBUG_SHOW = 1252758182002408
DEBUG_GROUP = '49bab52d-5e6b-4ad3-8eda-b6b338256c81'
DEBUG_BUTTON = 'f8aa075b-5f5c-40ad-a28b-8f61a1bdb52a'


def hide_debug_win(phase, hud):
    group, = [n for n in b.walk(hud) if n.get('uid') == DEBUG_GROUP]
    button, = group['children']
    show = node(phase, DEBUG_SHOW)
    if (button['uid'] != DEBUG_BUTTON or show['action_type'] != 'SET_UI_COMP_VISIBLE'
            or show['args_list'][1:] != [eca.native.flag(True), b.lit(100070, DEBUG_GROUP)]):
        raise ValueError('Debug victory HUD or original show hook changed')
    show['args_list'][1] = eca.native.flag(False)


def living(e, unit):
    return [e.alive(unit), e.no(b.n(100001, 'UNIT_HAS_TAG', unit, b.text('已死亡')))]


def phase_active(e):
    return e.integer_condition(b.n(100002, 6, eca.native.tp(['INTEGER', '当前游戏进程阶段'])), '==', i(2))


def caster_active(e, owner, body):
    return e.branch([phase_active(e)], [
        e.branch([e.exists(b.n(100014, 'CUR_ABILITY')), e.exists(owner)], [e.branch(living(e, owner), body)]),
    ])


def combat(e, owner, target, body):
    # Check the phase before evaluating ability-event references that may be gone after a wave.
    return e.branch([phase_active(e)], [
        e.branch([e.exists(b.n(100014, 'CUR_ABILITY')), e.exists(owner), e.exists(target)], [
            e.branch([*living(e, owner), *living(e, target), e.cond('IS_ENEMY', target, owner)], body),
        ]),
    ])


def huang(source):
    d = deepcopy(source)
    t = d['trigger_dict']['893440004']
    e = market.builder(t)
    actions = t['action']
    move = node(actions, 476327941000043)
    start = node(actions, 925941762620036)
    if move['action_type'] != 'CREATE_STRAIGHT_MOVER' or actions[-1] is not move:
        raise ValueError('Native Dingjun arrow launcher changed')
    projectile, angle = move['args_list'][:2]
    owner, target = [part['args_list'][0] for part in angle['args_list']]
    callback = move['args_list'][5]['args_list']
    cleanup = callback[-1]
    if cleanup['action_type'] != 'PROJECTILE_DELETE':
        raise ValueError('Native Dingjun projectile cleanup changed')
    callback[:] = [combat(e, owner, target, callback[:-1]), e.branch([e.exists(projectile)], [cleanup])]
    end = actions.index(start)
    actions[end:] = [combat(e, owner, target, [*actions[end:-1], e.branch([e.exists(projectile)], [move])])]
    return d


def lv(source):
    d = deepcopy(source)
    t = d['trigger_dict']['893440004']
    e = market.builder(t)
    prepare = node(t['action'], 893440004975010)
    move = node(t['action'], 893440004974051)
    follow = node(t['action'], 893440004975011)
    shot = move['args_list'][5]['args_list']
    if (prepare['action_type'] != 'APPLY_DAMAGE' or follow['action_type'] != 'UNIT_RELEASE_COMMAND'
            or not any(a is follow for a in shot)):
        raise ValueError('Native Lu Bu mover follow-up changed')
    owner = follow['args_list'][0]
    aim = follow['args_list'][1]['args_list'][0]
    original_target, = aim['args_list']
    if aim['sub_type'] != 'GET_UNIT_AI_BATTLE_TARGET_UNIT' or original_target != prepare['args_list'][2]:
        raise ValueError('Native Lu Bu follow-up target changed')
    guarded = e.branch([e.exists(aim)], [
        e.branch([*living(e, aim), e.cond('IS_ENEMY', aim, owner)], [follow]),
    ])
    shot[shot.index(follow)] = combat(e, owner, original_target, [guarded])
    return d


def wind(source):
    d = deepcopy(source)
    t = d['trigger_dict']['893440004']
    e = market.builder(t)
    knockup = node(t['action'], 476327941000042)
    body = knockup['args_list'][3]
    target = b.unit('MOVER_COLLIDE_UNIT')
    owner = b.unit('ABILITY_OWNER')
    edits = {476327941000041: ('APPLY_DAMAGE', 2), 893440004974216: ('ADD_MODIFIER', 0)}
    for key, (action_type, target_arg) in edits.items():
        effect = node(body, key)
        if effect['action_type'] != action_type or effect['args_list'][target_arg] != target:
            raise ValueError('Native wind collision effect changed')
        container, = [a['args_list'] for a in b.walk(body) if a.get('arg_type') == 100022
                      and any(child is effect for child in a['args_list'])]
        container[container.index(effect)] = combat(e, owner, target, [effect])
    guarded = node(body, 893440004974463)
    body['args_list'][body['args_list'].index(guarded)] = combat(e, owner, target, [guarded])
    return d


def lumeng(source):
    d = deepcopy(source)
    t = d['trigger_dict']['58232837']
    e = market.builder(t)
    native = t['condition']
    if (t['event'][0]['args_list'][0]['args_list'] != ['ET_LOSS_MODIFIER']
            or native[0]['element_id'] != 58232837974093):
        raise ValueError('Native Lu Meng modifier-loss trigger changed')
    ability = b.n(100014, 'CUR_ABILITY')
    owner = b.unit('ABILITY_OWNER')
    phase = b.n(100002, 6, eca.native.tp(['INTEGER', '当前游戏进程阶段']))
    t['condition'] = [e.integer_condition(phase, '==', i(2))]
    t['action'] = [e.branch([e.exists(ability), e.exists(owner)], [
        e.branch(living(e, owner), [e.branch(native, t['action'])]),
    ])]
    return d


def end_cast_guard(source, *, aoe):
    d = deepcopy(source)
    t = d['trigger_dict']['893440004']
    e = market.builder(t)
    tail = t['action']
    animation = node(tail, 925941762620036)
    fx = node(tail, 893440004978647 if aoe else 893440004978501)
    if fx['action_type'] != 'CREATE_SFX_ON_POINT_NEW' or fx['args_list'][1]['sub_type'] != 'UNIT_ENTITY_POINT':
        raise ValueError('Native cast effect target changed')
    owner = b.unit('ABILITY_OWNER')
    target, = fx['args_list'][1]['args_list']
    if aoe:
        damage = node(tail, 893440004990300)
        tail[tail.index(damage)] = combat(e, owner, damage['args_list'][2], [damage])
        follow = node(tail, 893440004978631)
        tail[tail.index(follow)] = combat(e, owner, target, [follow])
        status = node(tail, 893440004978648)
        spread = node(tail, 893440004978646)
        a = tail.index(status)
        if tail[a:] != [status, spread]:
            raise ValueError('Native wind area follow-up changed')
        tail[a:] = [caster_active(e, owner, [status, spread])]
    else:
        follow = node(tail, 893440004990020)
        tail[tail.index(follow)] = combat(e, owner, target, [follow])
    a = tail.index(animation)
    tail[a:] = [combat(e, owner, target, tail[a:])]
    return d


def liubei_regen(source):
    d = deepcopy(source)
    t = d['trigger_dict']['58232837']
    e = market.builder(t)
    for key in (1342214569200010, 1342214569200003):
        old = node(t['action'], key)
        unit, = old['args_list']
        if old['condition_type'] != 'IS_UNIT_ALIVE':
            raise ValueError('Native heal eligibility changed')
        conds, = [a['args_list'] for a in b.walk(t['action']) if a.get('arg_type') == 100021
                  and any(child is old for child in a['args_list'])]
        conds.insert(conds.index(old) + 1, living(e, unit)[1])
    return d


def guard_heal_action(source, tid, element, *, timed=False):
    d = deepcopy(source)
    t = d['trigger_dict'][str(tid)]
    e = market.builder(t)
    hit = node(t['action'], element)
    if hit['action_type'] != 'ADD_CUR_HP':
        raise ValueError('Native heal action changed')
    scopes = [t['action'], *[n['args_list'] for n in b.walk(t['action']) if n.get('arg_type') == 100022]]
    body, = [scope for scope in scopes if any(child is hit for child in scope)]
    owner = hit['args_list'][0]
    ready = [e.exists(owner)]
    if timed:
        ready.insert(0, e.exists(b.n(100076, 'CUR_MODIFIER')))
    guarded = e.branch(ready, [e.branch(living(e, owner), [hit])])
    body[body.index(hit)] = e.branch([phase_active(e)], [guarded]) if timed else guarded
    return d


def guard_finished_cast(source, *, ambush):
    d = deepcopy(source)
    t = d['trigger_dict']['893440004']
    e = market.builder(t)
    tail = t['action']
    resolve = node(tail, 893440004974041)
    if resolve['action_type'] != 'IF_THEN_ELSE':
        raise ValueError('Native cast target capture changed')
    owner = b.unit('ABILITY_OWNER')
    if ambush:
        hit = node(tail, 1959489540000225)
        if hit['action_type'] != 'FORCE_TRANSMIT_UNIT':
            raise ValueError('Native white ambush destination changed')
        target, = hit['args_list'][1]['args_list'][0]['args_list']
        timer = node(tail, 893440004974279)
        tick = timer['args_list'][-1]['args_list']
        personal = node(tick, 893440004974356)
        tick[tick.index(personal)] = caster_active(e, owner, [personal])
        tick[:] = [combat(e, owner, target, list(tick))]
    else:
        hit = node(tail, 893440004973983)
        taunt = node(tail, 893440004973973)
        if hit['action_type'] != 'APPLY_DAMAGE' or taunt['action_type'] != 'ADD_MODIFIER':
            raise ValueError('Native Dangyang damage or taunt changed')
        target = taunt['args_list'][0]
        tail[tail.index(hit)] = combat(e, owner, hit['args_list'][2], [hit])
        tail[tail.index(taunt)] = combat(e, owner, target, [taunt])
    at = tail.index(resolve) + 1
    tail[at:] = [combat(e, owner, target, tail[at:])]
    return d


def replace_legacy_reward_display(source):
    d = deepcopy(source)
    t = d['sub_trigger']['1150812736']
    e = market.builder(t)
    award = node(t['action'], 1150812736000059)['args_list'][1]['args_list']
    preview = node(award, 1150812736000054)
    loot = node(award, 1150812736000168)
    if (preview['action_type'] != 'LIST_LOOP' or loot['action_type'] != 'PICK_ITEM_DO_ACTION'
            or any(a['action_type'] not in ('SET_VARIABLE', 'SET_UI_COMP_IMAGE_NEW', 'SET_UI_COMP_TEXT',
                                           'CREATE_UI_COMP_EVENT_EX_EX') for a in preview['args_list'][1]['args_list'])):
        raise ValueError('Legacy reward display is no longer purely visual')
    for part, element in ((preview, 1150812736000049), (loot, 1150812736000180)):
        create = node(part, element)['args_list'][1]
        if (create['sub_type'] != 'CREATE_UI_PREFAB_INSTANCE' or create['args_list'][1:] != [
                b.lit(1001556, LEGACY_REWARD_ROW), b.lit(100070, REWARD_GRID)]):
            raise ValueError('Legacy reward rendering target changed')
    award.remove(preview)
    node(loot, 1150812736000180)['args_list'][1]['args_list'][1] = b.lit(1001556, REWARD_ROW)
    paths = {'道具物品.image': '战报奖励行.图标', '道具物品.text': '战报奖励行.名称'}
    for a in b.walk(loot):
        if a.get('sub_type') == 'GET_UI_PREFAB_CHILD_BY_PATH':
            path = a['args_list'][1]
            path['args_list'] = [paths[path['args_list'][0]]]
    lines = loot['args_list'][1]['args_list']
    paint = node(lines, 1150812736000195)
    lines.insert(lines.index(paint) + 1, e.action('SET_UI_COMP_VISIBLE', paint['args_list'][0],
                                                 eca.native.flag(True), paint['args_list'][1]))
    return d


def settlement(source, board):
    d = deepcopy(source)
    panel, = [part for part in b.walk(board) if part.get('uid') == TEAM_PANEL]
    t = d['sub_trigger']['498086070']
    e = market.builder(t)
    result = node(t['action'], 498086070976482)
    if panel['name'] != '战斗阶段队伍信息' or result['action_type'] != 'SET_UI_COMP_VISIBLE':
        raise ValueError('Native settlement or battle roster panel changed')
    hidden = e.action('SET_UI_COMP_VISIBLE', result['args_list'][0], eca.native.flag(False),
                      b.lit(100070, TEAM_PANEL))
    t['action'].insert(t['action'].index(result), hidden)
    valid_reward = node(t['action'], 2112719040000050)
    key = node(t['action'], 2112719040000046)['args_list'][0]
    valid_reward['args_list'][0]['args_list'].append(e.compare(key, '!=', b.lit(100046, 0),
                                                              'MODIFIER_CLASS_COMPARE'))
    for action_id in (2112719040000048, 498086070978211):
        paint = node(t['action'], action_id)
        if paint['action_type'] != 'SET_UI_COMP_IMAGE_NEW':
            raise ValueError('Native reward icon renderer changed')
        audience, component = paint['args_list'][:2]
        body, = [a['args_list'] for a in b.walk(t['action']) if a.get('arg_type') == 100022
                 and any(child is paint for child in a['args_list'])]
        body.insert(body.index(paint) + 1, e.action('SET_UI_COMP_VISIBLE',
                    audience, eca.native.flag(True), component))
    return d
