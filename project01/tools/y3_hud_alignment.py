"""Align the installed reward timeline and the existing native card reveal."""

import y3_reward_timeline as timeline


h = timeline.h
PHASE = timeline.PHASE
LIMIT, START = '923ed26f-6792-4b31-b604-3319b7c12803', '2e63e9a7-61e6-453e-b919-1d66fa2450f7'
HP = '956a3365-4938-4c85-b9de-794c77a8b6fe'
PHASE_UI = '364f97f6-a8c2-40b7-85a1-0043fbda42f7'
LAYERS = ('group', 'flash', 'sparks')
W, H = 1920, 1080


def geometry(n):
    return n['pos_data']['items'][:2], n['size']['items']


def behind_start(hud):
    pane = h.part(hud, h.uid('reward'))
    overlay = h.part(hud, PHASE_UI)
    assert h.part(overlay, START) and not pane['swallow_touches']
    siblings = hud['children']
    siblings.remove(pane)
    siblings.insert(siblings.index(overlay), pane)


def render_loops(phase):
    t = phase['sub_trigger'][str(h.TIMER_TRIGGER)]
    _, stage_gate = t['action']
    formal_gate, = h.actions(stage_gate)
    render = h.actions(formal_gate)[-1]
    return t, h.actions(render)[-1], h.actions(render, False)[0]


def restore_installed_start(map_path):
    docs = {p: h.m.read(map_path / p) for p in (h.HUD, PHASE)}
    behind_start(docs[h.HUD])
    _, draw, clear = render_loops(docs[PHASE])
    for loop in (draw, clear):
        body = loop['args_list'][1]['args_list']
        old, = [a for a in body if a['action_type'] == 'IF_THEN_ELSE'
                and any(n['action_type'] == 'SET_UI_COMP_POSITION_NO_TRANS'
                        and n['args_list'][1] == h.comp(START) for n in h.actions(a))]
        assert len(h.actions(old)) == 1 and not h.actions(old, False)
        body.remove(old)
    return docs


def center_timeline(hud, phase):
    pane = h.part(hud, h.uid('reward'))
    blood = h.part(hud, HP)
    (bx, by), (bw, bh) = geometry(blood)
    bars = [geometry(n) for n in blood['children']]
    x = bx - bw / 2 + sum(p[0] for p, _ in bars) / len(bars)
    bottom = by - bh / 2 + min(p[1] - s[1] / 2 for p, s in bars)
    _, (w, height) = geometry(pane)
    y = bottom - height / 2 - 5
    h.place(pane, x, y, w, height, W, H)
    # Use the same centered canvas positioning as the health bars.
    pane.pop('adapter_option', None)
    pane.pop('open_adapter', None)
    behind_start(hud)

    t, draw, _ = render_loops(phase)
    e = h.m.builder(t)
    e.serial += 15000
    draw['args_list'][1]['args_list'].append(
        e.action('SET_UI_COMP_VISIBLE', h.picked, h.flag(False), h.comp(LIMIT)))


def flight(hud, board, grant):
    button = h.part(hud, h.POOL_BUTTON)
    area, = [n for n in hud['children'] if button in n.get('children', [])]
    (ax, ay), (aw, ah) = geometry(area)
    (bx, by), _ = geometry(button)
    end_x, end_y = ax - aw / 2 + bx, ay - ah / 2 + by
    root = h.part(board, h.ui.uid('card/root'))
    assert hud['adapt_mode'] == board['adapt_mode'] and geometry(root)[1] == [W, H]
    assert any(ev['name'] == '卡牌卡池按钮_0' for ev in button['event_list'])
    # With the same bottom-right origin, the card lands at the button inset
    # even when the engine adapts the logical canvas to another aspect ratio.
    assert area['open_adapter'] and area['adapter_option'][1]
    area['adapter_option'][2:4] = [False, True]
    area['adapter_option'][7] = W - ax - aw / 2
    root.update(open_adapter=True, adapter_option=[False, True, False, True, 0, 0, 0, 0])
    anim = board['anim_data'][h.ui.uid('card/animation')]
    anim['anim_name'] = '实验羁绊_亮牌飞入右下卡池'
    controls = {h.ui.uid('card/' + k) for k in LAYERS}
    depart, arrive = h.ui.DEPART_FRAME, h.ui.ARRIVE_FRAME
    assert controls <= {n['name'] for n in anim['dt']}
    for channel in anim['dt']:
        if channel['name'] not in controls:
            continue
        (x, y), _ = geometry(h.part(root, channel['name']))
        assert not any(z['tp'] == 1 for z in channel['dt'])
        arc = h.ui.move(x + (end_x - x) * .52, y + (end_y - y) * .52 + 50)
        channel['dt'].insert(0, {'tp': 1, 'dt': {
            '0': {'val': h.ui.move(x, y)},
            str(depart): {'val': h.ui.move(x, y)},
            str(depart + 10): {'val': arc},
            str(arrive): {'val': h.ui.move(end_x, end_y)},
        }})

    animation = h.node(grant, 454042342985226)
    assert animation['args_list'][1]['args_list'] == [h.ui.uid('card/animation')]
    actions, = [n['args_list'] for n in h.b.walk(grant['action'])
                if n.get('arg_type') == 100022 and any(a is animation for a in n['args_list'])]
    for a in list(actions):
        resets_layer = (a.get('action_type') == 'SET_UI_COMP_POSITION_NO_TRANS'
                        and a['args_list'][1]['args_list'][0] in controls)
        old_move = a.get('action_type') == 'RUN_ONCE_TIMER_NO_SAVE' and '飞牌起点X' in str(a)
        if resets_layer or old_move:
            actions.remove(a)
    t, n, order = grant['var_data']
    for key in ('飞牌起点X', '飞牌起点Y', '飞牌目标X', '飞牌目标Y'):
        del t['FLOAT'][key], n[key]
        order.remove(key)
    if not t['FLOAT']:
        del t['FLOAT']


def build(map_path):
    docs = {p: h.m.read(map_path / p) for p in (h.HUD, h.BOARD, PHASE, h.m.GRANT)}
    center_timeline(docs[h.HUD], docs[PHASE])
    flight(docs[h.HUD], docs[h.BOARD], docs[h.m.GRANT])
    return docs
