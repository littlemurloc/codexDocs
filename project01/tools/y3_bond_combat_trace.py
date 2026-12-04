"""Pilot-only, bounded diagnostics for opening movement and stage banners."""

from copy import deepcopy

import y3_bond_legacy_pilot as market
from y3_bond_wave_skip import actions, node


eca, b, i = market.eca, market.b, market.i
STAGE_UI = 'global_trigger/function/new/UI/展示战斗阶段UI界面.json'
MOVEMENT = '819237541'
TRACE_KEYS = ('军略试玩_最近记录移动命令场次', '军略试玩_最近记录移动跳过场次')


def stringify(value):
    return b.n(100003, 'ANY_VAR_TO_STR', value)


def log(e, prefix, *parts):
    message = b.text(prefix)
    for part in parts:
        message = eca.native.join(message, part)
    return e.action('PRINT_MESSAGE_ACTION_TO_DIALOG', b.lit(100175, 3), message)


def stage_banner(source):
    d = deepcopy(source)
    e = market.builder(d)
    label = market.local('STRING', '阶段名称')
    d['action'].insert(0, log(e, '[BondStage] 波次=', stringify(eca.wave_number()), b.text(' 展示='), label))
    return d


def hook_movement(phase):
    t = phase['sub_trigger'][MOVEMENT]
    e = market.builder(t)
    name = '军略试玩_本次发令目标'
    values, lengths, order = t['var_data']
    values.setdefault('POINT', {})[name] = eca.native.tp([0, 0, 0])
    lengths[name] = 0
    order.append(name)
    target = b.n(100004, 19, eca.native.tp(['POINT', name, 'local']))
    serial = b.n(100002, 6, eca.native.tp(['INTEGER', '装备战斗场次序号']))
    unit = b.unit('FOR_EACH_SELECTED_UNIT')
    current = b.n(100004, 'UNIT_ENTITY_POINT', unit)
    hero = b.n(100003, 'GET_UNIT_NAME', unit)

    def point_parts(point):
        axes = [stringify(b.n(100000, axis, point)) for axis in ('POINT_X_AXIS', 'POINT_Z_AXIS')]
        return [b.text('('), axes[0], b.text(','), axes[1], b.text(')')]

    def once(key, entries):
        tags = e.cond('OR', *(e.cond('UNIT_HAS_TAG', unit, b.text(tag)) for tag in ('仆从伙伴', '阵型队长')))
        return e.branch([tags, e.integer_condition(eca.kv(unit, key, 'INTEGER'), '!=', serial)], [
            e.setkv(unit, key, serial),
            *entries,
        ])

    for side, gate_id, cmd_id in (('我方', 819237541000107, 819237541000071),
                                  ('敌方', 819237541000129, 819237541000104)):
        gate = node(t['action'], gate_id)
        command = node(actions(gate), cmd_id)
        dest = command['args_list'][1]
        if dest['sub_type'] != 'UNIT_COMMAND_ATTACK_MOVE' or len(actions(gate)) != 1:
            raise ValueError('Native movement gate changed')
        original = dest['args_list'][0]
        dest['args_list'][0] = deepcopy(target)
        assign = e.action('SET_VARIABLE', b.n(100030, 1, *target['args_list']), original)

        def entry(status, *details):
            return log(e, '[BondMove] 场次=', stringify(serial), b.text(' 波次='), stringify(eca.wave_number()),
                       b.text(' ' + side + ' '), hero, b.text(' ' + status + ' 当前位置='),
                       *point_parts(current), *details)

        issued = e.branch([e.exists(target)],
                          [entry('尝试攻击移动', b.text(' 目标='), *point_parts(target))],
                          [entry('尝试攻击移动：目标为空')])
        locked = e.branch([e.yes(b.n(100001, 'HAS_BUFF_STATUS', unit, b.lit(100075, 8)))],
                          [entry('尝试发令时仍带状态8')])
        actions(gate)[:] = [assign, once(TRACE_KEYS[0], [issued, locked]), command]
        skip = e.branch([e.cond('BOOL_NOT', b.n(100001, 'UNIT_HAS_RUNNING_ABILITY', unit))],
                        [entry('未发令：状态1004')], [entry('未发令：技能运行中')])
        gate['args_list'][2]['args_list'].append(once(TRACE_KEYS[1], [skip]))
