"""Presentation-only hooks for experimental card acquisition and effects."""

from copy import deepcopy

import y3_bond_legacy_pilot as market
import y3_bond_feedback_ui as ui
from y3_bond_market_bundle import FREE_ROW, OVERFLOW
import y3_bond_recruitment as recruit
from y3_bond_wave_skip import SKIP_REWARD_OP, actions, node


eca, b, i = market.eca, market.b, market.i
FLY_TIMER = '实验羁绊_亮牌播放计时器'
BAG_PENDING = '实验羁绊_待入袋展示行'
BAG_REFRESH = '56b19c02b4b811f1b65385df42a38b0b'
BAG_PATH = 'global_trigger/function/new/UI/刷新军略卡牌背包格子界面UI展示.json'


def component(label):
    return b.lit(100070, ui.uid(label))


def text(e, player, label, message):
    return e.action('SET_UI_COMP_TEXT', player, component(label), message)


def play(e, player, root, label, frames):
    start = e.action('SET_UI_COMP_VISIBLE', player, eca.native.flag(True), component(root))
    animate = e.action('PLAY_UI_COMP_ANIM_NEW', player, b.lit(100239, ui.uid(label + '/animation')))
    animate.update(op_arg=[i(0), i(frames), b.f(1), b.lit(100340, 0)], op_arg_enable=[True] * 4)
    return [start, animate]


def hook_grant(grant):
    e = market.builder(grant)
    e.serial += 5200
    success = actions(node(grant['action'], 454042342980022))
    card = market.local('ABILITY_NAME', '处理技能类型')
    player = market.local('PLAYER', '执行玩家')
    row = market.local('INTEGER', 'index')
    pending = eca.kv(player, BAG_PENDING, 'INTEGER')
    overflow = market.local('BOOLEAN', OVERFLOW)
    local_name = '军略飞牌本次计时器'
    values, lengths, order = grant['var_data']
    values.setdefault('NEW_TIMER', {})[local_name] = -1
    lengths[local_name] = 0
    order.append(local_name)
    timer = market.local('NEW_TIMER', local_name)
    previous = b.n(100181, 'GET_NEW_TIMER_KV', player, b.text(FLY_TIMER))
    expired = b.n(100181, 'CURRENT_EXPIRED_TIMER')
    limit = recruit.player_integer(player, '玩家卡牌背包格子上限')
    publish = e.branch([e.integer_condition(pending, '>', i(0))], [
        e.setkv(player, BAG_PENDING, b.n(100002, 'MATH_OPERATION', i(0), b.lit(100016, '-'), pending)),
        eca.call(e, BAG_REFRESH, player, limit),
        e.setkv(player, BAG_PENDING, i(0)),
    ])
    arrival = e.action('RUN_ONCE_TIMER_NO_SAVE', b.f(ui.PUBLISH_FRAME / ui.FLY_FPS), b.n(100022, 1,
        publish,
        e.branch([e.cond('IS_TIMER_VALID', expired)], [e.action('DELETE_TIMER', expired)]),
    ))
    arrival['local_var'] = eca.native.tp([{}, {}])
    clock = e.action('RUN_ONCE_TIMER', timer, b.f(ui.FLY_FRAMES / ui.FLY_FPS + 0.12), b.n(100022, 1,
        e.branch([e.cond('IS_TIMER_VALID', expired)], [e.action('DELETE_TIMER', expired)]),
    ))
    clock['local_var'] = eca.native.tp([{}, {}])
    name = b.n(100003, 'GET_ABILITY_CONF_STR_ATTR', card, b.lit(100221, 'name'))
    def face(label):
        return [
            e.action('SET_UI_COMP_IMAGE_NEW', player, component(label + '/icon'),
                     b.n(100115, 'GET_ICON_BY_ABILITY_TYPE', card)),
            text(e, player, label + '/title', name),
        ]

    success.append(e.branch([e.integer_condition(eca.kv(player, FREE_ROW, 'INTEGER'), '==', i(0))], [
        e.branch([e.yes(overflow)], [
            *face('card-hold'),
            *play(e, player, 'card-hold/root', 'card-hold', ui.HOLD_FRAMES),
        ], [e.branch([e.no(b.n(100001, 'IS_TIMER_VALID', previous))], [
            clock, e.setkv(player, FLY_TIMER, timer),
            *face('card'),
            e.setkv(player, BAG_PENDING, row),
            *play(e, player, 'card/root', 'card', ui.FLY_FRAMES),
            arrival,
        ])]),
    ]))


def hold_bag_refresh(source):
    d = deepcopy(source)
    e = market.builder(d)
    player = market.local('PLAYER', '执行玩家')
    pending = eca.kv(player, BAG_PENDING, 'INTEGER')
    created = node(d['action'], 303522606000544)
    visible = actions(node(d['action'], 303522606000520))
    if created['args_list'][1]['sub_type'] != 'CREATE_UI_PREFAB_INSTANCE' or visible[-1]['element_id'] != 303522606000580:
        raise ValueError('Native bag card construction changed')
    prefab = created['args_list'][0]
    slot = b.n(100070, 'GET_UI_PREFAB_CHILD_BY_PATH', prefab, b.text('技能卡牌'))
    flash = b.n(100070, 'GET_UI_PREFAB_CHILD_BY_PATH', prefab, b.text('技能卡牌.入袋金光'))
    pop = e.action('SET_UI_COMP_ANIM_SCALE', player, slot, b.f(1.42), b.f(1.42), b.f(1), b.f(1), b.f(.42))
    pop.update(op_arg=[b.lit(100313, 3)], op_arg_enable=[True])
    burst = e.action('SET_UI_COMP_ANIM_SCALE', player, flash, b.f(1.18), b.f(1.18), b.f(0), b.f(0), b.f(.45))
    burst.update(op_arg=[b.lit(100313, 3)], op_arg_enable=[True])
    current_row = b.n(100002, 'ITER_TABLE_KEY_INT')
    landed = b.n(100002, 'MATH_OPERATION', i(0), b.lit(100016, '-'), pending)
    visible.append(e.branch([e.integer_condition(pending, '<', i(0)),
                             e.integer_condition(current_row, '==', landed)], [
        e.action('SET_UI_COMP_VISIBLE', player, eca.native.flag(True), flash), pop, burst,
    ]))
    d['action'] = [e.branch([e.integer_condition(pending, '<=', i(0))], d['action'])]
    return d


def hook_currency(currency):
    e = market.builder(currency)
    e.serial += 5200
    before, delta = '征材到账前余额', '征材实际到账'
    values, lengths, order = currency['var_data']
    for name in (before, delta):
        values.setdefault('FLOAT', {})[name] = 0.0
        lengths[name] = 0
        order.append(name)
    before = market.local('FLOAT', before)
    delta = market.local('FLOAT', delta)
    player = market.local('PLAYER', '获卡玩家')
    wood = b.lit(100037, eca.RESOURCES[19])
    balance = b.n(100000, 'GET_ROLE_RES', player, wood)
    grant, = actions(currency['action'][0])
    if grant['args_list'][0]['args_list'][1] != wood:
        raise ValueError('Card 19 wood payout changed')
    render_amount = b.n(100003, 'ANY_VAR_TO_STR', delta)
    actions(currency['action'][0])[:] = [
        market.set_local(e, before, balance), grant,
        market.set_local(e, delta, b.math(balance, '-', before)),
        e.branch([e.compare(delta, '>', b.f(0))], [
            text(e, player, 'wood/' + ui.TITLE, b.text('征材')),
            text(e, player, 'wood/' + ui.SUBTITLE, b.text('即时获得木头')),
            text(e, player, 'wood/3b10c6b6-46a7-5ebd-b876-8f5b43ac58ad',
                 eca.native.join(b.text('+'), render_amount)),
            *play(e, player, 'wood/' + ui.ROOT, 'wood', 60),
        ]),
    ]


def hook_skip_reward(reward):
    e = market.builder(reward)
    e.serial += 5200
    operation = market.local('INTEGER', '操作')
    render = actions(node(reward['action'], 2102819014000013))
    original = render[:2]
    if [a['element_id'] for a in original] != [2102819014000001, 2102819014000002]:
        raise ValueError('Native reward header structure changed')
    skipped = [e.action('SET_UI_COMP_TEXT', *a['args_list'][:2], b.text(caption))
               for a, caption in zip(original, ('不战而胜 · 快档', '本波自动通过'))]
    render[:2] = [e.branch([e.integer_condition(operation, '==', i(SKIP_REWARD_OP))], skipped, original)]


def hook_rescue(rescue, source):
    e = market.builder(rescue)
    e.serial += 5200
    hero = market.local('UNIT_ENTITY', '即将死亡的英雄')
    display = deepcopy(node(source, 1050472449000093))
    if display['action_type'] != 'CREATE_HARM_TEXT_NEW':
        raise ValueError('Native unit feedback template changed')
    display['element_id'] = e.id()
    display['args_list'][0] = b.n(100004, 'UNIT_ENTITY_POINT', hero)
    display['args_list'][2] = b.text('绝处逢生')
    success, = [a['args_list'][1]['args_list'] for a in b.walk(rescue['action'])
                if a.get('action_type') == 'IF_THEN_ELSE'
                and any(op.get('action_type') == 'SET_ENTITY_KV'
                        and '实验羁绊_生存有效波42' in str(op['args_list'][1])
                        for op in a['args_list'][1]['args_list'])]
    success.append(display)
