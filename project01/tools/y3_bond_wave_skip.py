"""Reuse the existing PVE victory path for normal wins and card 18."""

from copy import deepcopy

import y3_bond_legacy_pilot as market


eca, b, i = market.eca, market.b, market.i
CARD = {18: '不战而胜'}
ARMED = '实验羁绊_待跳过波次'
NAMES = {23: '23_执行本波PVE胜利结算', 24: '24_尝试羁绊自动过波'}
REWARD = '3023f89e823a5d17b2717c152a80a92d'
VICTORY = '1459212972'
VICTORY_IF = 711856397986260
NATIVE_VICTORY_ACTIONS = (2102819001000005, 1459212972986950, 2100363942986836,
                         711856397986313, 711856397986341)
LIMIT = '最终波次数'
SKIP_REWARD_OP = 6


def node(part, element):
    result, = [n for n in b.walk(part) if n.get('element_id') == element]
    return result


def actions(branch, passed=True):
    return branch['args_list'][1 if passed else 2]['args_list']


def draft(template, index, params, comment):
    return eca.DraftFunction(template, index, params, comment, name=NAMES[index])


def victory_function(template, phase):
    f = draft(template, 23, [('INTEGER', LIMIT), ('BOOLEAN', '自动过波')],
              '搬移原PVE胜利结算动作。先发奖，再扣敌方战斗血条、推进波次和发出原阶段事件。')
    f.var('INTEGER', LIMIT)
    skip = f.var('BOOLEAN', '自动过波')
    original = deepcopy(actions(node(phase['sub_trigger'][VICTORY]['action'], VICTORY_IF)))
    if tuple(n['element_id'] for n in original) != NATIVE_VICTORY_ACTIONS:
        raise ValueError('Expected native PVE victory sequence')
    if original[0]['args_list'][0]['sub_type'] != REWARD:
        raise ValueError('Native victory reward function changed')
    reward = f.branch([f.yes(skip)], [eca.call(f, REWARD, i(SKIP_REWARD_OP))], [original[0]])
    return f.finish([reward, *original[1:]])


def attempt_skip(template, discount_key):
    f = draft(template, 24, [('INTEGER', LIMIT)],
              '在正式PVE实际开战前消费自动过波。移除本波敌人后走正式胜利结算，不进入战斗阶段。')
    limit = f.var('INTEGER', LIMIT)
    skip = f.var('BOOLEAN', '已自动过波')
    wave = eca.wave_number()
    player = b.n(100025, 'PICKED_PLAYER')
    group = b.n(100027, 14, eca.native.tp(['PLAYER_GROUP', 'playerList']))
    enemies = b.n(100011, 'VARIABLE', eca.native.tp(['TABLE', '敌人单位信息-表']))
    row = b.n(100002, 'ITER_TABLE_KEY_INT')
    unit = f.var('UNIT_ENTITY', '跳过波次中的敌人')
    clear = f.action('TRAVERSE_TABLE_NEW', enemies, b.n(100022, 1,
        f.branch([f.integer_condition(eca.table_int(enemies, row, '归属波次'), '==', wave)], [
            f.set(unit, b.n(100006, 'GET_UNIT_ENTITY_TABLE_VAR_ND', enemies, row, b.text('单位'))),
            f.action('SET_TABLE_VALUE_ND', enemies, row, b.text('是否击杀'), eca.native.flag(True)),
            f.branch([f.exists(unit)], [f.action('DELETE_UNIT', unit)]),
        ]),
    ))
    clear.update(op_arg=[eca.native.flag(True)], op_arg_enable=[True])
    return f.finish([
        f.set(skip, eca.native.flag(False)),
        f.branch([*eca.market_open(f),
                  f.yes(b.n(100001, 'VARIABLE', eca.native.tp(['BOOLEAN', '局内招募_正式关卡']))),
                  f.integer_condition(wave, '>', i(0)), f.integer_condition(wave, '<=', limit)], [
            f.action('PICK_PLAYER_DO_ACTION', group, b.n(100022, 1,
                f.branch([f.cond('HAS_KV_ANY', player, b.text(ARMED))], [
                    f.branch([f.integer_condition(eca.kv(player, ARMED, 'INTEGER'), '==', wave)], [
                        f.set(skip, eca.native.flag(True)), f.setkv(player, ARMED, i(0)),
                    ]),
                ]),
            )),
            f.branch([f.yes(skip)], [
                f.action('PICK_PLAYER_DO_ACTION', group, b.n(100022, 1, f.setkv(player, discount_key, i(0)))),
                eca.call(f, REWARD, i(0)),
                clear,
                eca.call(f, eca.function_id(23), limit, eca.native.flag(True)),
            ]),
        ]),
        f.ret('BOOLEAN', skip),
    ])


def hook_phase(doc, battle_actions, start_action):
    natural = doc['sub_trigger'][VICTORY]
    original = actions(node(natural['action'], VICTORY_IF))
    if tuple(n['element_id'] for n in original) != NATIVE_VICTORY_ACTIONS:
        raise ValueError('Native victory path changed')
    e = market.builder(natural)
    limit = market.local('INTEGER', LIMIT)
    original[:] = [eca.call(e, eca.function_id(23), limit, eca.native.flag(False))]

    phase = doc['sub_trigger']['1252758182']
    e = market.builder(phase)
    e.serial += 2000
    mark = node(battle_actions, 1252758182001195)
    start = battle_actions.index(mark)
    if battle_actions[start + 1] is not start_action:
        raise ValueError('Native phase switch no longer precedes the opening hooks')
    click = doc['sub_trigger']['2100363942']
    accepted = actions(node(click['action'], 2101241001000028))
    hide = node(accepted, 2100363942986847)
    if accepted[-1] is not hide or hide['action_type'] != 'PICK_PLAYER_DO_ACTION':
        raise ValueError('Native PVE start-button cleanup changed')
    accepted.pop()
    for n in b.walk(hide):
        if 'element_id' in n:
            n['element_id'] = e.id()
    # A skipped wave can finish synchronously inside the phase-2 request.
    battle_actions.insert(start + 1, hide)
    attempt = b.n(100001, eca.function_id(24), limit, call_rt_index=0, op_arg=[], op_arg_enable=[])
    battle_actions[start:] = [e.branch([e.no(attempt)], battle_actions[start:])]


def hook_reward(doc, e, operation):
    settle = node(doc['action'], 2102819000000098)
    native_check, = settle['args_list'][0]['args_list']
    settle['args_list'][0]['args_list'] = [e.cond(
        'OR', native_check, e.integer_condition(operation, '==', i(SKIP_REWARD_OP)))]
    capture = actions(node(settle, 2102819000000072))
    actual_time = market.local('FLOAT', '实际用时')
    fast_tier = node(capture, 2102819000000066)
    capture.insert(capture.index(fast_tier),
                   e.branch([e.integer_condition(operation, '==', i(SKIP_REWARD_OP))],
                            [market.set_local(e, actual_time, b.f(0))]))
