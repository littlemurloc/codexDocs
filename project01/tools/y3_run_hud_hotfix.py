"""Fix the recruit toggle and focus flight on the anchored pool button."""

from copy import deepcopy

import y3_run_hud_refine as r


h = r.h
b, m, eca = h.b, h.m, h.eca
node, actions = h.node, h.actions
FIRST_KEY = r.HERO_OPEN
CARDS = ('group', 'flash', 'sparks')


def stamp(e, doc):
    for n in b.walk(doc):
        if 'element_id' in n:
            n['element_id'] = e.id()
    return doc


def fix_recruit(doc):
    t = doc['sub_trigger'][FIRST_KEY]
    native = doc['sub_trigger']['889680646']
    safe_close = node(native, 2101241001000275)
    source_open = node(t, 554136322000004)
    open_gate = node(t, 554136322000003)
    assert source_open['action_type'] == 'SEND_CUSTOM_EVENT'
    assert open_gate['condition_type'] == 'BOOL_COMPARE' and '局内伙伴召唤开关' in str(open_gate)
    assert node(t, 554136322989004)['args_list'][0]['sub_type'] == 'GET_UI_COMP_VISIBLE'
    e = m.builder(t)
    e.serial += 10800
    mode_checks = node(native, 2101241001000278)['args_list'][0]['args_list']
    close_checks = safe_close['args_list'][0]['args_list']
    event_check = node(safe_close, 2101241001000272)
    assert close_checks[-1] is event_check and event_check['condition_type'] == 'ANY_COMPARE'
    protect = deepcopy([*mode_checks, *close_checks[:-1]])
    close = deepcopy(actions(safe_close))
    quote, = node(close, 2101241001000274)['args_list']
    assert '首将招募_当前弹窗' in str(quote)
    # The originating control is the HUD shortcut, not the prefab's Cancel button.
    # Use the same state guard and cleanup without looking up a child of the prefab.
    t['action'] = [e.branch([open_gate], [source_open], [
        e.branch(stamp(e, protect), [e.branch([e.exists(quote)], stamp(e, close))]),
    ])]


def fix_flight(board, grant):
    animation = board['anim_data'][h.ui.uid('card/animation')]
    moving = {h.ui.uid('card/' + k) for k in CARDS}
    changed = set()
    for channel in animation['dt']:
        if channel['name'] in moving:
            assert sum(track['tp'] == 1 for track in channel['dt']) == 1
            channel['dt'] = [track for track in channel['dt'] if track['tp'] != 1]
            changed.add(channel['name'])
    assert moving == changed
    # Keep visibility, rotation, scale and opacity on the existing authored timeline.
    # Translation is driven only by the live target, not by the old right-column track.
    launch = node(grant, 454042342985226)
    assert launch['action_type'] == 'PLAY_UI_COMP_ANIM_NEW'
    parent, = [d['args_list'] for d in b.walk(grant['action'])
               if d.get('arg_type') == 100022 and any(n is launch for n in d['args_list'])]
    role = m.local('PLAYER', '执行玩家')
    origin = h.comp(h.ui.uid('card/group'))
    root = h.comp(h.ui.uid('card/root'))
    target = h.comp(h.POOL_BUTTON)
    position = lambda axis, component: b.n(100000, 'GET_UI_COMP_POS_' + axis, component)
    world = lambda axis, component: b.n(100000, 'GET_UI_COMP_WORLD_POS_' + axis, component)
    scale = lambda axis: b.n(100000, 'GET_UI_COMP_WORLD_SCALE_' + axis, root)
    end = lambda axis: b.math(position(axis, origin), '+',
                              b.math(b.math(world(axis, target), '-', world(axis, origin)), '/', scale(axis)))
    e = m.builder(grant)
    e.serial += 12200
    for n in animation['dt']:
        if n['name'] in moving:
            shape = h.part(board, n['name'])
            x, y = shape['pos_data']['items'][:2]
            reset = e.action('SET_UI_COMP_POSITION_NO_TRANS', role, h.comp(n['name']), b.f(x), b.f(y))
            parent.insert(parent.index(launch), reset)
    names = ('飞牌起点X', '飞牌起点Y', '飞牌目标X', '飞牌目标Y')
    values, lengths, order = grant['var_data']
    for key in names:
        assert key not in lengths
        values.setdefault('FLOAT', {})[key] = 0.0
        lengths[key] = 0
        order.append(key)
    sx, sy, dx, dy = (m.local('FLOAT', key) for key in names)
    body = [
        m.set_local(e, sx, position('X', origin)), m.set_local(e, sy, position('Y', origin)),
        m.set_local(e, dx, end('X')), m.set_local(e, dy, end('Y')),
    ]
    for k in CARDS:
        point = h.comp(h.ui.uid('card/' + k))
        move = e.action('SET_UI_COMP_ANIM_POS', role, point, sx, sy, dx, dy,
                        b.f((h.ui.ARRIVE_FRAME - h.ui.DEPART_FRAME) / h.ui.FLY_FPS))
        move.update(op_arg=[b.lit(100313, 3)], op_arg_enable=[False])
        body.append(move)
    native_num = lambda lhs, rhs: e.compare(lhs, '>', rhs, 'FLOAT_COMPARE')
    step = e.branch([native_num(scale('X'), b.f(0)), native_num(scale('Y'), b.f(0))], body)
    timer = e.action('RUN_ONCE_TIMER_NO_SAVE', b.f(h.ui.DEPART_FRAME / h.ui.FLY_FPS),
                     b.n(100022, 1, step))
    timer['local_var'] = eca.native.tp([{}, {}])
    parent.insert(parent.index(launch) + 1, timer)


def build(map_path):
    docs = {p: m.read(map_path / p) for p in (h.RECRUIT, h.BOARD, m.GRANT)}
    fix_recruit(docs[h.RECRUIT])
    fix_flight(docs[h.BOARD], docs[m.GRANT])
    return docs
