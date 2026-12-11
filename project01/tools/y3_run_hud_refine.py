"""Refine the installed run HUD without replaying its first migration."""

from copy import deepcopy

import y3_run_hud as h


b, m, eca, i = h.b, h.m, h.eca, h.i
node, actions, uid, comp, part = h.node, h.actions, h.uid, h.comp, h.part
flag, player, picked = h.flag, h.player, h.picked
HERO_OPEN = '554136322'
CARD_OPEN = '411075303'
CARD_PANEL = '64398572-be74-4605-b834-81d525bc2045'
GEAR_PANEL = '75335536-3ea6-5ebf-a8f5-fa118cabc825'


def visible(role, subject):
    return b.n(100001, 'GET_UI_COMP_VISIBLE', role, subject)


def toggle_simple(trigger, panel):
    e = m.builder(trigger)
    e.serial += 9000
    previous = trigger['action']
    display = comp(panel)
    close = e.action('SET_UI_COMP_VISIBLE', player, flag(False), display)
    trigger['action'] = [e.branch([e.yes(visible(player, display))], [close], previous)]


def toggle_hero(doc):
    t = doc['sub_trigger'][HERO_OPEN]
    native_close = doc['sub_trigger']['889680646']
    e = m.builder(t)
    e.serial += 9000
    abort = deepcopy(node(native_close, 2101241001000272)['args_list'][2])
    quote, _ = abort['args_list']
    window = deepcopy(abort)
    window['args_list'][1] = b.text('伙伴选择面板')
    close_event = native_close['event'][0]['args_list'][0]['args_list'][0]
    assert close_event == b.text('choosePartnerAbort')
    close = e.action('TRIGGER_UI_EVENT', player, abort, close_event)
    close.update(op_arg=[flag(False)], op_arg_enable=[False])
    conditions, opened = t['condition'], t['action']
    assert len(conditions) == 1 and len(opened) == 1 and opened[0]['action_type'] == 'SEND_CUSTOM_EVENT'
    open_or_close_hidden = e.branch(conditions, opened)
    t['condition'] = []
    t['action'] = [e.branch([e.exists(quote)], [
        e.branch([e.yes(visible(player, window))], [close], [open_or_close_hidden]),
    ], [])]
    # Reuse the open gate on both paths without duplicating its element IDs.
    visible_instance = t['action'][0]
    hidden = actions(actions(visible_instance)[0], False)
    fallback = deepcopy(hidden[0])
    for n in b.walk(fallback):
        if 'element_id' in n:
            n['element_id'] = e.id()
    actions(visible_instance, False).append(fallback)


def disable_side_bag(doc):
    clear = deepcopy(node(doc, 303522606000015))
    assert clear['args_list'][1] == comp(h.ui.BAG) and clear['action_type'] == 'ITER_UI_COMP_DO'
    e = m.builder(doc)
    e.serial += 9500
    doc['action'] = [e.action('SET_UI_COMP_VISIBLE', m.local('PLAYER', '执行玩家'), flag(False),
                              comp(h.ui.BAG)), clear]


def pulse_pool_on_arrival(doc):
    success = actions(node(doc, 454042342980022))
    flight, = [a for a in h.b.walk(success) if a.get('action_type') == 'RUN_ONCE_TIMER_NO_SAVE'
               and h.NEW_POOL_EVENT in str(a)]
    e = m.builder(doc)
    e.serial += 9600
    pulse = e.action('SET_UI_COMP_ANIM_SCALE', m.local('PLAYER', '执行玩家'), comp(h.POOL_BUTTON),
                     b.f(1.22), b.f(1.22), b.f(1), b.f(1), b.f(.34))
    pulse.update(op_arg=[b.lit(100313, 3)], op_arg_enable=[True])
    flight['args_list'][1]['args_list'].insert(0, pulse)


def style_hud(hud, board):
    ring = part(hud, h.POOL_BUTTON)
    side = part(hud, h.ui.BAG)
    side.update(visible=False, swallow_touches=False)
    bar = part(hud, uid('opens'))
    h.place(bar, 1564, 50, 304, 100, 1920, 1080)
    bar['adapter_option'] = [False, True, False, True, 980, 0, 1412, 204]
    for j, button in enumerate(bar['children']):
        for key in ('normal_picture', 'disabled_picture', 'touch_scale', 'disabled_status_added',
                    'normal_cap_insets', 'disabled_cap_insets'):
            button[key] = deepcopy(ring[key])
        h.place(button, 49 + 102 * j, 50, 96, 96, 304, 100)
        icon, label = button['children']
        h.place(icon, 48, 55, 31, 31, 96, 96)
        h.place(label, 48, 26, 62, 18, 96, 96)
    pane = part(hud, uid('reward'))
    w, height = 540, 178
    h.place(pane, 1448, 812, w, height, 1920, 1080)
    bg = part(pane, uid('reward/bg'))
    sample = part(board, '826b513c-377b-5195-9667-0783bbb18d7e')
    progress = part(hud, '2416d121-ff38-441d-8426-907d541877c2')
    h.place(bg, w / 2, height / 2, w, height, w, height)
    bg.update(color=[88, 72, 58, 255], opacity=1.0)
    text_style = lambda d, rgb: dict(d, font_color=h.tp(*rgb, 255))
    gold, cream = (255, 218, 137), (247, 233, 204)

    def caption(key, name, text, x, y, width, font, tone=cream):
        return h.place(text_style(h.label(sample, 'reward/' + key, name, text, font), tone),
                       x, y, width, 26, w, height)

    body = h.place(h.strip_copy(pane, 'reward/body', '波次奖励时间轴明细'), 270, 89, w, height, w, height)
    gauge = h.strip_copy(progress, 'reward/gauge', '波次用时进度')
    gauge.update(current_value=0.0, reverse=False, swallow_touches=False)
    for field in ('bg_image', 'image', 'title_label'):
        native = part(progress, progress[field])
        child = h.strip_copy(native, 'reward/gauge/' + field, native['name'])
        child['swallow_touches'] = False
        if field == 'title_label':
            child.update(text=h.tp('', False), visible=False)
        h.place(child, 244, 6, 488, 12, 488, 12)
        gauge[field] = child['uid']
        gauge['children'].append(child)
    gauge = h.place(gauge, 270, 116, 488, 12, w, height)
    title = caption('title', '波次标题', '清怪奖励', 138, 155, 250, 23)
    time = caption('time', '距奖励降档', '开战后计时', 408, 155, 240, 23, gold)
    status = caption('bottom', '现在清完的奖励', '', 270, 18, 516, 16, gold)
    pane['children'] = [bg, title, time, body, status]
    body['children'] = [gauge]
    for j, (_, _, stars) in enumerate(h.TIER):
        x = 92 + 178 * j
        body['children'] += [
            caption('tier/' + str(j), stars, stars, x, 93, 161, 17, gold),
            caption('limit/' + str(j), stars + '时限', '', x, 69, 168, 15),
            caption('values/' + str(j), stars + '货币', '', x, 45, 170, 13, gold),
        ]


def redo_rewards(phase, reward):
    t = phase['sub_trigger'][str(h.TIMER_TRIGGER)]
    e = m.builder(t)
    e.serial += 12000
    loc = m.local
    setv = lambda lhs, rhs: m.set_local(e, lhs, rhs)
    compare = lambda a, op, b_: e.compare(a, op, b_, 'FLOAT_COMPARE')
    current = b.n(100002, 6, eca.native.tp(['INTEGER', '当前游戏进程阶段']))
    state = b.n(100002, 6, eca.native.tp(['INTEGER', '波次奖励_计时状态']))
    formal = b.n(100001, 'VARIABLE', eca.native.tp(['BOOLEAN', '局内招募_正式关卡']))
    mirror = b.n(100001, 'VARIABLE', eca.native.tp(['BOOLEAN', '镜像挑战模式']))
    group = b.n(100027, 14, eca.native.tp(['PLAYER_GROUP', 'playerList']))
    wave = eca.wave_number()
    row, rank, minutes, seconds = [loc('INTEGER', k) for k in ('预览行', '当前星档', '计时分', '计时秒')]
    elapsed, left, progress = [loc('FLOAT', k) for k in ('当前用时', '距降档秒数', '时间轴进度')]
    clock = loc('STRING', '倒计时文本')
    actual = node(reward, 2102819000000043)['args_list'][1]
    timer = actual['args_list'][2]['args_list'][0]
    live_row = b.n(100002, 6, eca.native.tp(['INTEGER', '波次奖励_配置行']))
    native_lookup = deepcopy(node(reward, 2102819000000024))
    map_name = deepcopy(node(reward, 2102819000000017))
    node(native_lookup, 2102819000000021)['args_list'][0] = b.n(100030, 1, *row['args_list'])
    for n in b.walk([native_lookup, map_name]):
        if 'element_id' in n:
            n['element_id'] = e.id()
    table = native_lookup['args_list'][0]
    value = lambda k: b.n(100000, 'GET_FLOAT_TABLE_VAR_ND', table, row, b.text(k))
    star3, star2 = value('快档秒数'), value('中档秒数')
    math = b.math
    fmt = lambda x: b.n(100003, 'ANY_VAR_TO_STR', x)
    integer = lambda x: b.n(100002, 'F2I', x)

    def join(*items):
        result = b.text(items[0]) if isinstance(items[0], str) else items[0]
        for item in items[1:]:
            result = eca.native.join(result, b.text(item) if isinstance(item, str) else item)
        return result

    label = lambda key, v: e.action('SET_UI_COMP_TEXT', picked, comp(uid('reward/' + key)), v)
    show = lambda key, v: e.action('SET_UI_COMP_VISIBLE', picked, flag(v), comp(uid(key)))
    per_role = lambda body: e.action('PICK_PLAYER_DO_ACTION', group, b.n(100022, 1, *body))
    choose = e.branch([compare(elapsed, '<=', star3)], [
        setv(rank, i(3)), setv(left, math(star3, '-', elapsed)),
        e.branch([compare(star3, '>', b.f(0))], [setv(progress, math(math(elapsed, '/', star3), '*', b.f(33.0)))],
                 [setv(progress, b.f(33))]),
    ], [e.branch([compare(elapsed, '<=', star2)], [
        setv(rank, i(2)), setv(left, math(star2, '-', elapsed)),
        setv(progress, math(b.f(33), '+', math(math(math(elapsed, '-', star3), '/', math(star2, '-', star3)), '*', b.f(34)))),
    ], [setv(rank, i(1)), setv(left, b.f(0)), setv(progress, b.f(100))])])
    ceil = integer(math(left, '+', b.f(.999)))
    p0 = lambda local: e.branch([compare(local, '<', i(10))],
        [setv(clock, join(clock, '0', fmt(local)))],
        [setv(clock, join(clock, fmt(local)))])
    clocks = [
        setv(minutes, integer(math(b.n(100000, 'I2F', ceil), '/', b.f(60)))),
        setv(seconds, b.n(100002, 'MATH_OPERATION', ceil, b.lit(100016, '-'),
                          b.n(100002, 'MATH_OPERATION', minutes, b.lit(100016, '*'), i(60)))),
        setv(clock, b.text('')), p0(minutes), setv(clock, join(clock, ':')), p0(seconds),
    ]
    flags = lambda k: stage.player_int(picked, stage.KEYS[k])
    bonus, double, nowood = [loc('BOOLEAN', k) for k in ('快档加成', '双倍奖励', '停发木材')]
    modifiers = [setv(v, flag(False)) for v in (bonus, double, nowood)]
    modifiers.extend([
        e.branch([compare(flags(14), '==', wave)], [setv(bonus, flag(True))]),
        e.branch([compare(flags(16), '==', wave)], [setv(double, flag(True))]),
        e.branch([compare(flags(22), '>', i(0)), compare(wave, '>', flags(22)), compare(
            wave, '<=', b.n(100002, 'MATH_OPERATION', flags(22), b.lit(100016, '+'), i(5)))],
            [setv(nowood, flag(True))]),
    ])
    draw = [show('reward/body', True), e.action('SET_UI_COMP_LOADINGBAR_CURRENT_VALUE',
                                                picked, comp(uid('reward/gauge')), progress)]
    draw.append(e.branch([compare(current, '==', i(1))], [label('time', join('待开战 ', clock))], [
        e.branch([compare(rank, '>', i(1))], [label('time', join('剩余 ', clock))],
                 [label('time', b.text('1 星保底'))])]))
    limits = [join(fmt(star3), ' 秒内'), join(fmt(star2), ' 秒内'), join('超过 ', fmt(star2), ' 秒')]
    for j, (prefix, _, stars) in enumerate(h.TIER):
        numeric = []
        for k, suffix in enumerate(('金币', '木', '徽章')):
            ratio = stage.expr(100000, 4, flag(j == 0), bonus, double, flag(k == 1), nowood)
            numeric.append(fmt(b.n(100000, 'ROUND_DEC', math(value(prefix + suffix), '*', ratio), i(2))))
        amounts = join('金 ', numeric[0], '  木 ', numeric[1], '  徽 ', numeric[2])
        draw.extend([label(f'limit/{j}', limits[j]), label(f'values/{j}', amounts),
                     e.branch([compare(rank, '==', i(3 - j))], [
                         label(f'tier/{j}', join('◆ ', stars)),
                         label('bottom', join('现在清完可得  ', stars, '  ·  ', amounts)),
                     ], [label(f'tier/{j}', b.text(stars))])])
    title = lambda: label('title', join('第 ', fmt(wave), ' 波 · 清怪奖励'))
    reward_visible = visible(picked, comp(uid('reward')))
    displays = [title(), e.branch([e.no(reward_visible)], [show('reward', True)]), *modifiers, *draw]
    missing = [title(), e.branch([e.no(reward_visible)], [show('reward', True)]), show('reward/body', False),
               label('time', b.text('不计时')), label('bottom', b.text('本波无计时奖励'))]
    display = e.branch([e.yes(formal), e.no(mirror), compare(wave, '>', i(0))], [
        setv(row, i(0)), setv(elapsed, b.f(0)),
        e.branch([compare(current, '==', i(1))], [map_name, native_lookup], [
            e.branch([compare(state, '>', i(0)), compare(state, '<=', i(2)), e.cond('IS_TIMER_VALID', timer)],
                     [setv(row, live_row), setv(elapsed, actual)]),
        ]),
        e.branch([compare(row, '>', i(0))], [choose, *clocks, per_role(displays)], [per_role(missing)]),
    ], [per_role([e.branch([e.yes(reward_visible)], [show('reward', False)])])])
    old_toggle, _ = t['action']
    t['action'] = [old_toggle, e.branch([compare(current, '>=', i(1)), compare(current, '<=', i(2))], [display], [
        per_role([e.branch([e.yes(reward_visible)], [show('reward', False)])]),
    ])]
    values = {'INTEGER': {'预览行': 0, '当前星档': 0, '计时分': 0, '计时秒': 0},
              'FLOAT': {'当前用时': 0.0, '距降档秒数': 0.0, '时间轴进度': 0.0},
              'STRING': {'关卡编号': '', '倒计时文本': ''},
              'BOOLEAN': {'快档加成': False, '双倍奖励': False, '停发木材': False}}
    order = [k for typed in values.values() for k in typed]
    t['var_data'] = [values, {k: 0 for k in order}, order]


stage = h.stage


def build(map_path):
    docs = {k: m.read(map_path / k) for k in (h.HUD, h.RECRUIT, h.EQUIP, h.BAG, eca.CHEAT,
                                              stage.PHASE_PATH, m.GRANT)}
    style_hud(docs[h.HUD], m.read(map_path / h.BOARD))
    toggle_hero(docs[h.RECRUIT])
    toggle_simple(docs[h.EQUIP], GEAR_PANEL)
    toggle_simple(docs[eca.CHEAT]['sub_trigger'][CARD_OPEN], CARD_PANEL)
    disable_side_bag(docs[h.BAG])
    pulse_pool_on_arrival(docs[m.GRANT])
    redo_rewards(docs[stage.PHASE_PATH], m.read(map_path / stage.REWARD_PATH))
    return docs
