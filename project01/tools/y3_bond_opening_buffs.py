"""Independent native timed modifiers for experimental cards 41 and 45."""

from copy import deepcopy

import y3_bond_legacy_pilot as market
import y3_bond_recruitment as recruit
import y3_bond_damage_guards as guards


eca, b, i = market.eca, market.b, market.i
CARDS = {41: '披坚御阵', 45: '疾战先发'}
BUFFS = {41: (134274812, 134286141, (996392961, 1919213570)),
         45: (134242281, 134286145, (1625518081, 1726324738))}
RESCUE = (134258685, guards.PROTECT_BUFF, (1625518081, 1726324738))
PURCHASED = {n: f'实验羁绊_开场已获卡{n}' for n in CARDS}
APPLIED = {n: f'实验羁绊_开场已触发波{n}' for n in CARDS}
NAMES = {29: '29_为我方小队处理开场魔法效果'}
FOLDER = 'editor/folderinfo/folderinfo_modifier_all.json'


def assets(formal_map, payload):
    folder = market.read(formal_map / FOLDER)
    items = folder['d']
    language = payload['zhlanguage.json']
    for card, (source, target, triggers) in (BUFFS | {42: RESCUE}).items():
        prop_path = f'editor_table/modifierall/{target}.json'
        code_path = f'modifier/{target}.json'
        labels = 1918790200 + card, 1918790300 + card
        if ((formal_map / prop_path).exists() or (formal_map / code_path).exists()
                or str(target) in items or any(str(key) in language for key in labels)):
            raise ValueError(f'Opening Buff ID is occupied: {target}')
        props = market.read(formal_map / f'editor_table/modifierall/{source}.json')
        code = market.read(formal_map / f'modifier/{source}.json')
        language[str(labels[0])] = (CARDS | guards.CARDS)[card]
        language[str(labels[1])] = {41: '开场获得自身最大生命20%的护盾，持续5秒。',
                                    42: '拦截本波首个英雄致死，并无敌5秒。',
                                    45: '开场攻速提高30%，持续5秒。'}[card]
        props.update(_ref_=target, key=target, uid=str(target), kv={},
                     name=labels[0], desc=labels[1], description=labels[1], suffix='实验羁绊')
        parent = items[str(source)]['items'][0]
        slot = max(v['items'][1] for v in items.values()
                   if v.get('__tuple__') and v['items'][0] == parent) + 1
        items[str(target)] = eca.native.tp([parent, slot])
        gain, loss = (code['trigger_dict'][str(key)] for key in triggers)
        modifier = b.n(100076, 'CUR_MODIFIER')
        if card == 41:
            shield, = [a for a in gain['action'] if a['action_type'] == 'SET_BUFF_SHIELD']
            owner = b.n(100006, 'MODIFIER_OWNER')
            shield['args_list'] = [modifier, b.math(b.attr(owner, 'hp_max'), '*', b.f(0.2))]
            gain['action'] = [shield]
        elif card == 45:
            attr, = [a for a in gain['action'] if a['action_type'] == 'ADD_MODIFIER_OWNER_ATTR']
            if [arg['args_list'] for arg in attr['args_list'][1:3]] != [['attack_speed'], ['ATTR_ALL_RATIO']]:
                raise ValueError('Expected native attack speed percentage Buff')
            attr['args_list'][3] = b.f(30)
        else:
            owner = b.n(100006, 'MODIFIER_OWNER')
            gain['action'], loss['action'] = [], []
            e = market.builder(gain)
            for state in (4096, 8192):
                value = b.lit(100075, state)
                key = f'实验羁绊_本实例写入状态{state}'
                present = b.n(100001, 'HAS_BUFF_STATUS', owner, value)
                gain['action'].append(e.branch([e.exists(owner)], [
                    e.branch([e.no(present)], [e.action('ADD_STATE', owner, value),
                                               e.setkv(modifier, key, eca.native.flag(True))]),
                ]))
                loss['action'].append(e.branch([e.exists(owner),
                                                e.cond('HAS_KV_ANY', modifier, b.text(key))],
                                               [e.action('REMOVE_STATE', owner, value)]))
            for k in ('variable_dict', 'variable_group_info', 'variable_length_dict'):
                if k in code:
                    code[k] = [] if isinstance(code[k], list) else {}
        if card != 42 and len(loss['action']) != 1:
            raise ValueError('Unexpected attack speed or shield Buff cleanup')
        remap = dict(zip(triggers, (2098676440 + card, 2098676540 + card), strict=True))
        for id_, trigger in code['trigger_dict'].items():
            fresh = remap[int(id_)]
            trigger.update(group_id=target, trigger_id=fresh)
            for index, n in enumerate(b.walk(trigger), 1):
                if 'element_id' in n:
                    n['element_id'] = fresh * 1000000 + index
        for entry in b.walk(code['trigger_group_info']):
            if entry.get('_trigger_group_'):
                entry.update(key=target, name=str(target))
            if entry.get('__tuple__') and entry['items'][0] in remap:
                entry['items'][0] = remap[entry['items'][0]]
        code['trigger_dict'] = {str(remap[int(k)]): v for k, v in code['trigger_dict'].items()}
        payload[prop_path], payload[code_path] = props, code
    payload[FOLDER] = folder


def team_buffs(template):
    f = eca.DraftFunction(template, 29, [('BOOLEAN', '进入战斗')],
                          '只操作独立开场Buff：每波最多一次，结束或重试前移除尚存实例。',
                          name=NAMES[29])
    opening = f.var('BOOLEAN', '进入战斗')
    player = b.n(100025, 'PICKED_PLAYER')
    players = b.n(100027, 14, eca.native.tp(['PLAYER_GROUP', 'playerList']))
    phase = b.n(100002, 6, eca.native.tp(['INTEGER', '当前游戏进程阶段']))
    wave = eca.wave_number()
    hero = f.var('UNIT_ENTITY', '当前队长')
    unit = b.unit('FOR_EACH_SELECTED_UNIT')
    group = b.n(100026, 'GET_UNIT_GROUP_KV', hero, b.text('带领小队'))

    def team_action(card, add):
        buff = b.lit(100046, BUFFS[card][1])

        def affected(target):
            if not add:
                return [f.action('REMOVE_BUFF_TYPE', target, buff)]
            apply = f.action('ADD_MODIFIER', target, buff)
            apply.update(op_arg=[None, None, b.f(5), None, None, None],
                         op_arg_enable=[False, False, True, False, False, False])
            return [f.branch([f.alive(target), f.no(b.n(100001, 'UNIT_HAS_TAG', target, b.text('已死亡')))],
                             [apply])]

        return f.pick(recruit.team(player), [
            f.set(hero, unit),
            f.branch([f.exists(hero)], [
                *affected(hero),
                f.branch([f.cond('HAS_KV_ANY', hero, b.text('带领小队'))], [
                    f.branch([f.exists(group)], [f.pick(group, [
                        f.branch([f.exists(unit)], affected(unit)),
                    ])]),
                ]),
            ]),
        ])

    actions = []
    for card in CARDS:
        owned = eca.kv(player, PURCHASED[card], 'INTEGER')
        applied = eca.kv(player, APPLIED[card], 'INTEGER')
        actions.append(f.branch([f.cond('HAS_KV_ANY', player, b.text(PURCHASED[card]))], [
            f.branch([f.integer_condition(owned, '==', i(1))], [
                f.branch([f.yes(opening)], [
                    f.branch([f.integer_condition(applied, '!=', wave),
                              f.integer_condition(phase, '==', i(2))], [
                        f.setkv(player, APPLIED[card], wave), team_action(card, True),
                    ]),
                ], [f.branch([f.integer_condition(applied, '>', i(0))], [team_action(card, False)])]),
            ]),
        ]))
    actions.append(f.branch([f.no(opening), f.cond('HAS_KV_ANY', player, b.text(guards.WAVE[42]))], [
        f.branch([f.integer_condition(eca.kv(player, guards.WAVE[42], 'INTEGER'), '>', i(0))], [
            f.pick(recruit.team(player), [
                f.branch([f.exists(unit)], [
                    f.action('REMOVE_BUFF_TYPE', unit, b.lit(100046, guards.PROTECT_BUFF)),
                ]),
            ]),
        ]),
    ]))
    return f.finish([f.branch([f.no(b.n(100001, 'VARIABLE', eca.native.tp(['BOOLEAN', '镜像挑战模式'])))], [
        f.action('PICK_PLAYER_DO_ACTION', players, b.n(100022, 1, *actions)),
    ])])
