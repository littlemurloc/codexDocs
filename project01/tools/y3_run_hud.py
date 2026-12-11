"""Build an offline candidate against the saved run HUD and native ECA."""

from copy import deepcopy
from pathlib import Path

import y3_bond_combined_stage as stage
import y3_bond_feedback_ui as ui


b, m, eca, i = stage.b, stage.market, stage.eca, stage.i
node, actions = stage.skip.node, stage.skip.actions
HUD = 'ui/GameHUD.json'
BOARD = ui.BOARD
GATHER = 'global_trigger/trigger/关卡初始化内容/universe02.json'
RECRUIT = stage.RECRUIT_PATH
EQUIP = 'global_trigger/trigger/UI/装备补给_F键打开.json'
BAG = stage.feedback.BAG_PATH
PREFAB = 'ui/prefab/已获军略卡格.json'
PREFAB_INDEX = 'editor/uiprefabtreegroupinfo.json'
TAB = 'aec4524d-4d95-44a5-8995-641692280c5b'
GRIDS = ('4b63e2dc-a1fc-4e29-8350-ae9fdff65dbc', '1b05315f-0436-49b4-97b7-5b938b8f8666')
POOL_PANEL = '94742066-2bc1-4de9-ae03-6bd338b9663a'
POOL_BUTTON = '1b40c31a-bc88-4a8f-897e-5b1f3adc8bc8'
NEW_POOL_EVENT = '战斗HUD_已获军略切页_0'
POOL_TRIGGER, TIMER_TRIGGER = 2114108011, 2114108012
OPEN = (('hero', '招募武将', 'G', 34), ('card', '军略', 'D', 32), ('gear', '装备补给', 'F', 33))
KEYS = {'hero': '战斗HUD_招募武将_0', 'card': '战斗HUD_军略_0', 'gear': '战斗HUD_装备补给_0'}
TIER = (('快', '快档', '3 星'), ('中', '中档', '2 星'), ('保底', '保底档', '1 星'))
RES = ('金币', '木头', '徽章')
tp = ui.tuple_data
part = ui.tree_part
player = b.n(100025, 'TRIGGER_PLAYER')
picked = b.n(100025, 'PICKED_PLAYER')


def uid(key):
    return ui.uid('run-hud-v1/' + key)


def comp(key):
    return b.lit(100070, key)


def flag(v):
    return eca.native.flag(v)


def strip_copy(source, key, name):
    d = deepcopy(source)
    d.update(uid=uid(key), name=name, children=[], event_list=[])
    for field in ('adapter_option', 'open_adapter', 'visible', 'size_adaptive'):
        d.pop(field, None)
    return d


def place(d, x, y, w, h, pw, ph):
    d.update(pos_data=ui.pos(x, y, pw, ph), size=tp(w, h))
    return d


def button(source, key, name, event, caption):
    d = strip_copy(source, key, name)
    event_source, = [x for x in source['event_list'] if x['type'] == 30 and x['enabled']]
    d.update(event_list=[dict(event_source, name=event, action_list=[])],
             normal_text=tp(caption, False))
    return d


def label(source, key, name, caption, fs):
    d = strip_copy(source, key, name)
    d.update(text=tp(caption, False), font=tp('HKSongW9', fs), alignment=tp(2, 8),
             opacity=1.0, swallow_touches=False)
    return d


def hud_layout(hud, board):
    old = part(hud, 'b5b5b55a-04be-4a6d-a92f-c5bd674d2798')
    tab_skin = part(board, 'f6f65cfe-ac40-4f3a-aaa8-47234f5303d5')
    sample = part(board, '826b513c-377b-5195-9667-0783bbb18d7e')
    bg_source = part(board, '5980e0fd-dd65-4436-9203-ac6a9adacb91')
    bar = place(strip_copy(old, 'opens', '战斗三选一快捷入口'), 1624, 41, 184, 62, 1920, 1080)
    bar.update(visible=False, open_adapter=True, adapter_option=[False, True, False, True, 1008, 10, 1532, 204])
    for j, (key, name, hotkey, _) in enumerate(OPEN):
        icon = strip_copy(bg_source, 'open/icon/' + key, name + '图标')
        icon.update(image={'hero': 134219052, 'card': 134268058, 'gear': 107838}[key],
                    is_scale9_enable=False, cap_insets=tp(0, 0, 0, 0), swallow_touches=False)
        item = button(tab_skin, 'open/' + key, name, KEYS[key], '')
        item['normal_cap_insets'] = tp(12, 12, 12, 12)
        bar['children'].append(place(item, 30 + j * 62, 31, 60, 58, 184, 62))
        heading = ('武将' if key == 'hero' else '军略' if key == 'card' else '装备') + ' ' + hotkey
        caption = label(sample, 'open/label/' + key, name + '键位', heading, 12)
        caption['font_color'] = tp(255, 239, 194, 255)
        caption['border'] = True
        item['children'] = [place(icon, 30, 35, 29, 29, 60, 58),
                            place(caption, 30, 11, 56, 18, 60, 58)]
    hud['children'].append(bar)

    pane = place(strip_copy(old, 'reward', '波次星级奖励'), 1555, 827, 360, 124, 1920, 1080)
    pane.update(visible=False, swallow_touches=False)
    bg = place(strip_copy(bg_source, 'reward/bg', '波次奖励底板'), 180, 62, 360, 124, 360, 124)
    bg['swallow_touches'] = False
    pane['children'].append(bg)
    pane['children'].append(place(label(sample, 'reward/time', '奖励倒计时', '波次奖励', 16), 78, 102, 137, 24, 360, 124))
    for j, name in enumerate(RES):
        pane['children'].append(place(label(sample, 'reward/col/' + str(j), name, name, 14),
                                      177 + 68 * j, 102, 66, 24, 360, 124))
    for j, (_, _, stars) in enumerate(TIER):
        y = 75 - j * 25
        pane['children'].append(place(label(sample, 'reward/tier/' + str(j), stars, stars, 16), 77, y, 122, 24, 360, 124))
        for k, name in enumerate(RES):
            pane['children'].append(place(label(sample, f'reward/{j}/{k}', stars + name, '0', 15),
                                          177 + 68 * k, y, 66, 24, 360, 124))
    hud['children'].append(pane)


def fixed_grid(n):
    place(n, 215, 206, 430, 380, 430, 430)
    n.update(size_adaptive=False, open_adapter=False, grid_size=tp(100, 100),
             grid_count=tp(0, 4), grid_margin=[5, 5, 5, 5], grid_space=tp(3, 8),
             scroll_bar_enable=True, scroll_bar_v_color=tp(102, 133, 107, 220))
    n.pop('adapter_option', None)


def card_tile(source, index):
    root = source['data']
    tile, = root['children']
    assert tile['name'] == '技能卡牌'
    children = {child['name']: child for child in tile['children']}
    tile['children'] = [children[k] for k in ('bg', 'icon', 'name')]
    for n in b.walk(root):
        if n.get('prefab_sub_key'):
            n['prefab_sub_key'] = uid('owned/tile/' + n['prefab_sub_key'])
    icon, title = children['icon'], children['name']
    place(icon, 50, 64, 54, 54, 100, 100)
    icon['open_adapter'] = False
    place(title, 50, 20, 94, 32, 100, 100)
    title.update(alignment=tp(2, 8), font=tp('MSYH', 12), font_min_size=10, over_pattern=4)
    root['name'] = '已获军略卡格'
    match, = [n for n in b.walk(index)
              if isinstance(n.get('group'), list)
              and any(isinstance(x, dict) and source['key'] in x.get('items', []) for x in n['group'])]
    match['group'].append(tp(uid('owned/tile'), '已获军略卡格'))
    return dict(source, key=uid('owned/tile'), name='已获军略卡格')


def board_layout(board, hud):
    widget = part(board, TAB)
    active_btn, active, passive_btn, passive = widget['children']
    owned_btn = button(passive_btn, 'owned/button', '已获军略切页', NEW_POOL_EVENT, '已获军略')
    owned_pane = place(strip_copy(passive, 'owned/pane', '已获军略内容'), 215, 215, 430, 430, 430, 430)
    owned_grid = strip_copy(part(board, GRIDS[1]), 'owned/grid', '已获军略Grid')
    for grid in (*[part(board, k) for k in GRIDS], owned_grid):
        fixed_grid(grid)
    empty = label(part(board, '826b513c-377b-5195-9667-0783bbb18d7e'), 'owned/empty',
                  '军略列表空态', '暂无已获军略', 20)
    owned_pane['children'] = [owned_grid, place(empty, 215, 210, 330, 36, 430, 430)]
    for j, btn in enumerate((owned_btn, active_btn, passive_btn)):
        place(btn, 72 + j * 143, 422, 132, 36, 430, 430)
        btn.pop('adapter_option', None)
        btn['open_adapter'] = False
    widget['btn_layout'] = 2
    widget['children'] = [owned_btn, owned_pane, active_btn, active, passive_btn, passive]
    widget['item_list'] = [[a['uid'], x['uid']] for a, x in ((owned_btn, owned_pane), (active_btn, active), (passive_btn, passive))]

    pool = part(hud, POOL_BUTTON)
    x, y = part(hud, 'b5b5b55a-04be-4a6d-a92f-c5bd674d2798')['pos_data']['items'][:2]
    px, py = pool['pos_data']['items'][:2]
    dest = ui.move(x - 100 + px, y - 50 + py)
    fly = board['anim_data'][ui.uid('card/animation')]
    anchor_names = {ui.uid('card/' + k) for k in ('group', 'flash', 'sparks')}
    for channel in (c for c in fly['dt'] if c['name'] in anchor_names):
        move, = [track for track in channel['dt'] if track['tp'] == 1]
        for frame, pose in move['dt'].items():
            if int(frame) >= ui.ARRIVE_FRAME - 1:
                pose['val'] = dest


def add_click(trigger, key, hotkey):
    sample, = [n for n in trigger['event'] if n['event_type'] == 'KEYBOARD_KEY_DOWN_EVENT'
               and n['enable'] and n['args_list'][0]['args_list'] == [hotkey]]
    click = dict(sample, event_type='TRIGGER_COMPONENT_EVENT',
                 element_id=m.builder(trigger).id(), args_list=[b.lit(100067, KEYS[key])])
    assert all(n.get('element_id') != click['element_id'] for n in b.walk(trigger))
    trigger['event'].append(click)


def request_owned_tab(template, role):
    click = deepcopy(template)
    assert click['action_type'] == 'TRIGGER_UI_EVENT'
    click['args_list'] = [role, comp(uid('owned/button')), b.text(NEW_POOL_EVENT)]
    return click


def add_sub(root, source, key, name, event, body, var=None):
    assert str(key) not in root['sub_trigger']
    d = deepcopy(source)
    d.update(trigger_id=key, p_trigger_id=root['trigger_id'], trigger_name=name,
             event=[event], action=body, condition=[], valid=True, enabled=True,
             var_data=var or [{}, {}, []])
    root['sub_trigger'][str(key)] = d


def owned_pool(root):
    tab = root['sub_trigger']['502985452']
    e = m.builder({'trigger_id': POOL_TRIGGER})
    clear = deepcopy(tab['action'][0])
    assert clear['action_type'] == 'ITER_UI_COMP_DO' and clear['args_list'][1] == comp(GRIDS[1])
    clear['args_list'][1] = comp(uid('owned/grid'))
    for item in b.walk(clear):
        if 'element_id' in item:
            item['element_id'] = e.id()
    table = deepcopy(node(tab, 502985452000023)['args_list'][0])
    table['args_list'][0]['items'][1] = '军令卡牌base-表'
    row = b.n(100002, 'ITER_TABLE_KEY_INT')
    attr = lambda kind, field: eca.native.get(table, row, field, kind)
    # Read the awarded type, including overflow cards that do not own a display instance.
    skill = attr('ABILITY_NAME', '技能类型')
    create = deepcopy(node(tab, 502985452000007))
    create['element_id'] = e.id()
    create['args_list'][1]['args_list'][1:] = [b.lit(1001556, uid('owned/tile')), comp(uid('owned/grid'))]
    paint = deepcopy(node(tab, 502985452000008))
    paint['element_id'] = e.id()
    paint['args_list'][2] = b.n(100115, 'GET_ICON_BY_ABILITY_TYPE', skill)
    title = deepcopy(node(tab, 502985452000009))
    title['element_id'] = e.id()
    title['args_list'][2] = b.n(100003, 'GET_ABILITY_CONF_STR_ATTR', skill, b.lit(100221, 'name'))
    empty = lambda yes: e.action('SET_UI_COMP_VISIBLE', player, flag(yes), comp(uid('owned/empty')))
    loop = e.action('TRAVERSE_TABLE_NEW', table, b.n(100022, 1, e.branch([
        e.compare(attr('STRING', '升级机制'), '==', b.text(m.PILOT_KIND), 'STRING_COMPARE'),
        e.yes(attr('BOOLEAN', '是否已抽取')),
    ], [empty(False), create, paint, title])))
    loop.update(op_arg=[flag(True)], op_arg_enable=[True])
    ev = dict(tab['event'][0], element_id=e.id(), args_list=[b.lit(100067, NEW_POOL_EVENT)])
    add_sub(root, tab, POOL_TRIGGER, '刷新已获军略分页', ev,
            [clear, empty(True), e.branch([e.exists(table)], [loop])],
            [{'UI_PREFAB_INSTANCE': {'卡池技能-元件': ''}}, {'卡池技能-元件': 0}, ['卡池技能-元件']])
    registered = actions(node(root, 875815623989998))
    registered.append(POOL_TRIGGER)
    op = root['sub_trigger']['1284977363']
    summon = request_owned_tab(op['action'][0], player)
    # The former default tab still has an independent click handler.
    op['action'][0] = summon


def legacy_bag(doc):
    e = m.builder(doc)
    e.serial += 6000
    loop = node(doc, 303522606000488)
    row = b.n(100002, 'ITER_TABLE_KEY_INT')
    guard = node(loop, 303522606000520)
    guard['args_list'][0]['args_list'].append(e.compare(
        eca.native.get(loop['args_list'][0], row, '升级机制'), '!=', b.text(m.PILOT_KIND),
        'STRING_COMPARE'))


def redirect_flight(doc, open_owned):
    success = actions(node(doc, 454042342980022))
    fx = next(n for n in success if '实验羁绊_待入袋展示行' in str(n))
    choose, = actions(fx)
    overflow = actions(choose)
    fly_branch, = actions(choose, False)
    native_body = actions(fly_branch)
    assert len(overflow) == 4 and len(native_body) == 8
    pending, arrive = native_body[4], native_body[-1]
    assert pending['action_type'] == 'SET_ENTITY_KV' and arrive['action_type'] == 'RUN_ONCE_TIMER_NO_SAVE'
    callback = arrive['args_list'][1]['args_list']
    assert len(callback) == 2 and callback[-1]['action_type'] == 'IF_THEN_ELSE'
    owner = m.local('PLAYER', '执行玩家')
    e = m.builder(doc)
    e.serial += 8100
    refresh = request_owned_tab(open_owned, owner)
    refresh['element_id'] = e.id()
    callback[0] = e.branch([e.yes(b.n(100001, 'GET_UI_COMP_VISIBLE', owner, comp(POOL_PANEL)))],
                           [refresh])
    # Both owned paths fly to the pool, without publishing a slot to the old side grid.
    native_body.remove(pending)
    actions(fx)[:] = [fly_branch]


def reward_hud(root, reward, journal):
    e = m.builder({'trigger_id': TIMER_TRIGGER})
    round_row = b.n(100002, 6, eca.native.tp(['INTEGER', '波次奖励_配置行']))
    wave = eca.wave_number()
    state = b.n(100002, 6, eca.native.tp(['INTEGER', '波次奖励_计时状态']))
    compare = lambda left, op, right: e.compare(left, op, right, 'FLOAT_COMPARE')
    source = node(reward, 2102819000000051)['args_list'][2]['args_list'][0]
    val = lambda key: b.n(100000, 'GET_FLOAT_TABLE_VAR_ND', source, round_row, b.text(key))
    elapsed = node(reward, 2102819000000043)['args_list'][1]
    timer = elapsed['args_list'][2]['args_list'][0]
    selected = m.local('INTEGER', '可达星档')
    left = m.local('FLOAT', '距降档秒数')
    display = lambda key, value: e.action('SET_UI_COMP_TEXT', picked, comp(uid(key)), value)
    show = lambda yes: e.action('SET_UI_COMP_VISIBLE', picked, flag(yes), comp(uid('reward')))
    format_value = lambda v: b.n(100003, 'ANY_VAR_TO_STR', v)
    star2, star3 = val('中档秒数'), val('快档秒数')
    fmt_seconds = lambda v: format_value(b.n(100002, 'F2I', b.math(v, '+', b.f(.999))))
    when = lambda v: b.math(v, '-', elapsed)
    countdown = lambda tier: eca.native.join(eca.native.join(
        b.text(f'{tier} 星剩 '), fmt_seconds(left)), b.text(' 秒'))
    current = b.n(100002, 6, eca.native.tp(['INTEGER', '当前游戏进程阶段']))
    flags = lambda k: stage.player_int(picked, stage.KEYS[k])
    bool_locals = {k: m.local('BOOLEAN', k) for k in ('有快档加成', '有双倍', '停木材')}
    toggles = []
    for k, conds in (
        ('有快档加成', [compare(flags(14), '==', wave)]),
        ('有双倍', [compare(flags(16), '==', wave)]),
        ('停木材', [compare(flags(22), '>', i(0)), compare(wave, '>', flags(22)),
                  compare(wave, '<=', b.n(100002, 'MATH_OPERATION', flags(22), b.lit(100016, '+'), i(5)))]),
    ):
        local = bool_locals[k]
        toggles.extend([m.set_local(e, local, flag(False)), e.branch(conds, [m.set_local(e, local, flag(True))])])
    paint = []
    for j, (key, _, stars) in enumerate(TIER):
        tier = 3 - j
        paint.append(e.branch([compare(selected, '==', i(tier))],
                              [display(f'reward/tier/{j}', b.text(stars + ' · 当前'))],
                              [e.branch([compare(selected, '<', i(tier))],
                                        [display(f'reward/tier/{j}', b.text(stars + ' · 超时'))],
                                        [display(f'reward/tier/{j}', b.text(stars))])]))
        for k, res in enumerate(RES):
            name = key + ('木' if k == 1 else res)
            rate = stage.expr(100000, 4, flag(tier == 3), bool_locals['有快档加成'], bool_locals['有双倍'],
                              flag(k == 1), bool_locals['停木材'])
            value = b.n(100000, 'ROUND_DEC', b.math(val(name), '*', rate), i(2))
            paint.append(display(f'reward/{j}/{k}', format_value(value)))
    timer_display = e.branch([compare(elapsed, '<=', star3)],
        [m.set_local(e, selected, i(3)), m.set_local(e, left, when(star3)),
         display('reward/time', countdown(3))],
        [e.branch([compare(elapsed, '<=', star2)],
            [m.set_local(e, selected, i(2)), m.set_local(e, left, when(star2)),
             display('reward/time', countdown(2))],
            [m.set_local(e, selected, i(1)), display('reward/time', b.text('1 星保底'))])])
    group = b.n(100027, 14, eca.native.tp(['PLAYER_GROUP', 'playerList']))
    visible = b.n(100001, 'GET_UI_COMP_VISIBLE', picked, comp(uid('reward')))
    opens = comp(uid('opens'))
    opens_visible = b.n(100001, 'GET_UI_COMP_VISIBLE', picked, opens)
    toggle = lambda enabled: e.action('PICK_PLAYER_DO_ACTION', group, b.n(100022, 1, e.branch(
        [e.no(opens_visible) if enabled else e.yes(opens_visible)],
        [e.action('SET_UI_COMP_VISIBLE', picked, flag(enabled), opens)])))
    body = [e.branch([compare(current, '>=', i(1)), compare(current, '<=', i(2))],
                     [toggle(True)], [toggle(False)]),
            e.branch([compare(current, '==', i(2)), compare(round_row, '>', i(0)), compare(state, '>', i(0)),
                      compare(state, '<=', i(2)), e.cond('IS_TIMER_VALID', timer)], [
        e.action('PICK_PLAYER_DO_ACTION', group, b.n(100022, 1, *toggles, timer_display, *paint,
                 e.branch([e.no(visible)], [show(True)]))),
    ], [e.action('PICK_PLAYER_DO_ACTION', group, b.n(100022, 1, e.branch([e.yes(visible)], [show(False)])))])]
    demo = next(t for t in journal['sub_trigger'].values()
                if any(n['event_type'] == 'GAME_ELAPSE_REPEAT' for n in t['event']))
    event = dict(demo['event'][0], element_id=e.id(), args_list=[b.f(1)])
    values = {'INTEGER': {'可达星档': 0}, 'FLOAT': {'距降档秒数': 0.0},
              'BOOLEAN': {k: False for k in bool_locals}}
    order = [k for typed in values.values() for k in typed]
    add_sub(root, demo, TIMER_TRIGGER, '每秒显示波次星级奖励', event, body,
            [values, {k: 0 for k in order}, order])
    actions(node(root, 875520669986824)).append(TIMER_TRIGGER)


def build(map_path: Path):
    paths = (HUD, BOARD, GATHER, RECRUIT, EQUIP, BAG, eca.CHEAT, m.GRANT, stage.PHASE_PATH, PREFAB_INDEX)
    docs = {k: m.read(map_path / k) for k in paths}
    if (map_path / PREFAB).exists():
        raise ValueError('Owned card tile already exists')
    docs[PREFAB] = card_tile(m.read(map_path / ui.BAG_PREFAB), docs[PREFAB_INDEX])
    hud_layout(docs[HUD], docs[BOARD])
    board_layout(docs[BOARD], docs[HUD])
    owned_pool(docs[GATHER])
    legacy_bag(docs[BAG])
    redirect_flight(docs[m.GRANT], docs[GATHER]['sub_trigger']['1284977363']['action'][0])
    for key, trigger, k in (
        ('hero', docs[RECRUIT]['sub_trigger']['554136322'], 34),
        ('card', docs[eca.CHEAT]['sub_trigger']['411075303'], 32),
        ('gear', docs[EQUIP], 33),
    ):
        add_click(trigger, key, k)
    reward_hud(docs[stage.PHASE_PATH], m.read(map_path / stage.REWARD_PATH),
               m.read(map_path / 'global_trigger/trigger/军略卡牌日志与持卡快照.json'))
    return docs
