"""Replace the installed PVE reward readout with the compact timeline."""

from copy import deepcopy

import y3_run_hud as h


WIDTH, HEIGHT = 426, 70
LEFT, TRACK, TRACK_Y = 28, 370, 32
BREAKPOINTS = (33, 67)
BADGE_Y, POINTER_Y = 10, 50
GOLD, DIM = (255, 220, 143), (193, 166, 121)
PHASE = h.stage.PHASE_PATH


def layout(hud):
    pane = h.part(hud, h.uid('reward'))
    gauge = h.part(pane, h.uid('reward/gauge'))
    time = h.part(pane, h.uid('reward/time'))
    back = h.part(pane, h.uid('reward/bg'))
    center_x, center_y = 1691, 982
    h.place(pane, center_x, center_y, WIDTH, HEIGHT, 1920, 1080)
    pane.update(visible=False, open_adapter=True, swallow_touches=False, adapter_option=[
        True, False, False, True, 1080 - center_y - HEIGHT / 2, center_y - HEIGHT / 2,
        center_x - WIDTH / 2, 1920 - center_x - WIDTH / 2,
    ])
    h.place(gauge, LEFT + TRACK / 2, TRACK_Y, TRACK, 7, WIDTH, HEIGHT)
    for child in gauge['children']:
        h.place(child, TRACK / 2, 3.5, TRACK, 7, TRACK, 7)
        if child['type'] != 3:
            child.update(is_scale9_enable=False, cap_insets=h.tp(0, 0, 0, 0))
    h.part(gauge, gauge['bg_image']).update(color=[121, 108, 89, 255], opacity=.84)
    h.part(gauge, gauge['image']).update(color=[255, 201, 99, 255])

    def caption(key, name, text, x, y, width, height, fs, rgb, pw=WIDTH, ph=HEIGHT):
        line = h.label(time, 'reward/' + key, name, text, fs)
        line.update(font=h.tp('MSYH', fs), font_color=h.tp(*rgb, 255), border=True,
                    border_color=h.tp(31, 22, 15, 255))
        return h.place(line, x, y, width, height, pw, ph)

    pane['children'] = [gauge]
    for j, pct in enumerate(BREAKPOINTS):
        pane['children'].append(caption(f'tick/{j}', f'降档刻线{j + 1}', '\u2502',
                                        LEFT + TRACK * pct / 100, TRACK_Y, 12, 20, 16, DIM))

    boundaries = (0, *BREAKPOINTS, 100)
    for j in range(3):
        x = LEFT + TRACK * (boundaries[j] + boundaries[j + 1]) / 200
        badge = h.strip_copy(back, f'reward/badge/{j}', f'{3-j}星徽记底')
        badge.update(color=[101, 77, 48, 255], opacity=.95, is_scale9_enable=False,
                     cap_insets=h.tp(0, 0, 0, 0), swallow_touches=False)
        stars = '\u2605' * (3 - j)
        pane['children'].extend([
            h.place(badge, x, BADGE_Y, 60, 20, WIDTH, HEIGHT),
            caption(f'tier/{j}', f'{3-j}星', stars, x, BADGE_Y, 60, 20, 14, DIM),
            dict(caption(f'active/{j}', f'{3-j}星当前档', stars, x, BADGE_Y, 60, 20, 14, GOLD),
                 visible=False),
        ])

    pointer = h.strip_copy(pane, 'reward/pointer', '降档指针')
    h.place(pointer, LEFT, POINTER_Y, 56, 40, WIDTH, HEIGHT)
    pointer['children'] = [
        caption('time', '距降档倒计时', '', 28, 30, 56, 18, 15, GOLD, 56, 40),
        caption('tip', '降档指针箭头', '\u25bc', 28, 8, 18, 16, 12, GOLD, 56, 40),
    ]
    pane['children'].append(pointer)


def trigger(phase):
    t = phase['sub_trigger'][str(h.TIMER_TRIGGER)]
    _, stage_gate = t['action']
    formal_gate, = h.actions(stage_gate)
    _, _, _, render_gate = h.actions(formal_gate)
    configured = h.actions(render_gate)
    choose = configured[0]
    assert '快档秒数' in str(choose) and '中档秒数' in str(choose)
    e = h.m.builder(t)
    e.serial += 14000

    def control(key):
        return h.comp(h.uid(key))

    def show(key, state):
        return e.action('SET_UI_COMP_VISIBLE', h.picked, h.flag(state), control(key))

    rank = h.m.local('INTEGER', '当前星档')
    progress = h.m.local('FLOAT', '时间轴进度')
    clock = h.m.local('STRING', '倒计时文本')
    compare = lambda op, rhs: e.compare(rank, op, h.i(rhs), 'FLOAT_COMPARE')

    # The original first two segments still use the settlement thresholds. Park
    # the marker above the 1-star badge once there is no more time limit.
    middle, = h.actions(choose, False)
    final_progress = h.actions(middle, False)[-1]
    assert final_progress['args_list'][1] == h.b.f(100)
    final_progress['args_list'][1] = h.b.f((BREAKPOINTS[-1] + 100) / 2)
    pointer_x = h.b.math(h.b.f(LEFT), '+', h.b.math(progress, '*', h.b.f(TRACK / 100)))
    draw = [
        e.action('SET_UI_COMP_LOADINGBAR_CURRENT_VALUE', h.picked, control('reward/gauge'), progress),
        e.action('SET_UI_COMP_POSITION_NO_TRANS', h.picked, control('reward/pointer'),
                 pointer_x, h.b.f(POINTER_Y)),
        e.branch([compare('>', 1)], [
            e.action('SET_UI_COMP_TEXT', h.picked, control('reward/time'), clock),
            show('reward/time', True),
        ], [show('reward/time', False)]),
    ]
    for j in range(3):
        draw.append(e.branch([compare('==', 3 - j)], [show(f'reward/active/{j}', True),
                                                       show(f'reward/tier/{j}', False)],
                              [show(f'reward/active/{j}', False), show(f'reward/tier/{j}', True)]))

    # Reuse the loop's player group and lifecycle guards; it only writes UI.
    configured[-1]['args_list'][1]['args_list'][:] = [*draw, show('reward', True)]
    for gate in (render_gate, formal_gate, stage_gate):
        loop, = h.actions(gate, False)
        assert loop['action_type'] == 'PICK_PLAYER_DO_ACTION'
        loop['args_list'][1]['args_list'][:] = [show('reward', False)]
    types, lengths, order = t['var_data']
    for key in types.pop('BOOLEAN'):
        del lengths[key]
        order.remove(key)


def build(map_path):
    docs = {path: h.m.read(map_path / path) for path in (h.HUD, PHASE)}
    layout(docs[h.HUD])
    trigger(docs[PHASE])
    return docs
