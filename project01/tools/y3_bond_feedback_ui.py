"""Reuse the native wave scroll and attach a non-interactive card reveal."""

from copy import deepcopy
from uuid import NAMESPACE_URL, uuid5

import y3_bond_legacy_pilot as market


BOARD = 'ui/动态白板(勿删).json'
CARD_PREFAB = 'ui/prefab/军略卡牌.json'
BAG_PREFAB = 'ui/prefab/技能卡牌02.json'
GOLD_RING = 134276229
GOLD_FLECKS = 134238532
BAG = '36ec7c93-69d4-43be-a456-fa099e5fcf65'
ROOT = '0241802c-5ba5-57e9-a00d-29e715fca2f4'
SCROLL = '6b30fcea-7619-5b5b-ba48-27bb34b72071'
FACE = '8932ce39-c79f-5ed2-908b-73f49717fd5a'
TITLE = '826b513c-377b-5195-9667-0783bbb18d7e'
SUBTITLE = '4e07f219-a03f-5d0a-bdda-c4f74692a2fe'
WOOD = '0f0f230a-3dc7-5012-a894-b4805a30d629'
ICON = '2ef0d758-a9f3-57ed-b453-7b93f79f4591'
WOOD_PARTS = {FACE, TITLE, SUBTITLE, WOOD, '13283b88-8897-5b61-a347-fc1b2e6633e9',
              '1328ded1-10f0-57b3-b1a4-9c4c0a31bea6'}
FLY_FPS = 30
REVEAL_FRAME = 9
DEPART_FRAME = 48
ARRIVE_FRAME = 67
PUBLISH_FRAME = ARRIVE_FRAME + 7
FLY_FRAMES = 88
HOLD_FRAMES = 56


def uid(label):
    return str(uuid5(NAMESPACE_URL, 'project01/y3/bond-feedback/v2/' + label))


def tree_part(doc, key):
    part, = [n for n in market.b.walk(doc) if n.get('uid') == key]
    return part


def tuple_data(*items):
    return {'__tuple__': True, 'items': list(items)}


def pos(x, y, w=1920, h=1080):
    return tuple_data(x, y, x / w * 100, y / h * 100, 0, 0)


def move(x, y):
    return tuple_data(x / 1920 * 100, y / 1080 * 100, x, y)


def bag_prefab(source):
    d = deepcopy(source)
    tile, = d['data']['children']
    bg, = [child for child in tile['children'] if child['name'] == 'bg']
    if tile['name'] != '技能卡牌' or tile['size']['items'] != [100, 100] or bg['type'] != 4:
        raise ValueError('Native bag slot layout changed')
    flash = deepcopy(bg)
    flash.update(name='入袋金光', image=GOLD_RING, visible=False, opacity=1.0,
                 prefab_sub_key=uid('bag/landing-flash'), swallow_touches=False,
                 is_scale9_enable=False, cap_insets=tuple_data(0, 0, 0, 0))
    tile['children'].append(flash)
    return d


def track(key, *tracks):
    return {'name': key, 'enabled': True,
            'dt': [{'tp': mode, 'dt': {str(frame): {'val': value} for frame, value in frames.items()}}
                   for mode, frames in tracks]}


def attach(doc, label, root, animation):
    anim = uid(label + '/animation')
    ids = {n['uid'] for n in market.b.walk(root) if 'uid' in n}
    existing = {n['uid'] for n in market.b.walk(doc) if 'uid' in n}
    if (animation['group'] != doc['uid'] or ids & existing or anim in doc['anim_data']
            or any(t['name'] not in ids for t in animation['dt'])):
        raise ValueError('Experimental presentation has duplicate or invalid UI IDs')
    doc['children'].append(root)
    doc['anim_data'][anim] = animation
    doc['ui_anims'].append(anim)


def build(source, hud, prefab):
    d = deepcopy(source)
    root = tree_part(source, ROOT)
    original = source['anim_data'][SCROLL]
    if (root['size']['items'] != [1920, 1080] or original['max_frame'] != 60
            or original['f_rt'] != FLY_FPS):
        raise ValueError('Unexpected native reward canvas or animation duration')
    wood = deepcopy(root)
    wood['name'] = '实验羁绊_征材卷轴'
    wood['children'] = [child for child in wood['children'] if child['uid'] in WOOD_PARTS]
    if {child['uid'] for child in wood['children']} != WOOD_PARTS:
        raise ValueError('Native reward scroll structure changed')
    mapping = {}
    for n in market.b.walk(wood):
        if 'uid' in n:
            old = n['uid']
            mapping[old] = n['uid'] = uid('wood/' + old)
    scroll = deepcopy(original)
    scroll['anim_name'] = '实验羁绊_征材开卷'
    scroll['dt'] = [t for t in scroll['dt'] if t['name'] in mapping]
    for t in scroll['dt']:
        t['name'] = mapping[t['name']]
    attach(d, 'wood', wood, scroll)

    x, y, *_ = tree_part(hud, BAG)['pos_data']['items']
    shell = deepcopy(root)
    shell.update(uid=uid('card/root'), name='实验羁绊_购卡揭晓', children=[])
    card = deepcopy(tree_part(source, WOOD))
    w, h = 210, 350
    cx, cy = 960, 812
    card.update(uid=uid('card/group'), name='亮牌与入袋', children=[],
                size=tuple_data(w, h), pos_data=pos(cx, cy))
    native_parts = {n['name']: n for n in prefab['data']['children'][0]['children']}
    native_face = native_parts['bg']
    if native_face['size']['items'] != [300.0, 500.0] or native_face['is_scale9_enable']:
        raise ValueError('Native portrait card frame changed')
    face = deepcopy(tree_part(source, FACE))
    face.update(uid=uid('card/face'), name='军略竖卡框', size=tuple_data(w, h),
                pos_data=pos(w / 2, h / 2, w, h), opacity=1.0, image=native_face['image'],
                is_scale9_enable=False, cap_insets=tuple_data(0, 0, 0, 0))
    icon = deepcopy(tree_part(source, ICON))
    icon.update(uid=uid('card/icon'), size=tuple_data(170, 170), pos_data=pos(w / 2, 220, w, h))
    native_name = native_parts['skillName']
    native_label, = native_name['children']
    title_x, title_y = native_name['pos_data']['items'][:2]
    name = deepcopy(tree_part(source, TITLE))
    name.update(uid=uid('card/title'), name='军略名称', size=tuple_data(168, 27),
                pos_data=pos(title_x * w / 300, title_y * h / 500, w, h),
                opacity=1.0, font=tuple_data('HKSongW9', 16),
                alignment=deepcopy(native_label['alignment']), font_color=deepcopy(native_label['font_color']))
    card['children'] = [icon, face, name]
    ring = deepcopy(tree_part(source, ICON))
    ring.update(uid=uid('card/flash'), name='亮牌与收牌金光', image=GOLD_RING,
                opacity=0.0, size=tuple_data(446, 446), pos_data=pos(cx, cy))
    sparks = deepcopy(ring)
    sparks.update(uid=uid('card/sparks'), name='亮牌金屑与落袋冲击', image=GOLD_FLECKS,
                  size=tuple_data(586, 586), pos_data=pos(cx, cy))
    shell['children'] = [ring, sparks, card]
    fly = deepcopy(original)
    fly.update(anim_name='实验羁绊_亮牌飞入右侧卡栏', max_frame=FLY_FRAMES, dt=[
        track(shell['uid'], (5, {0: True, FLY_FRAMES: False})),
        track(card['uid'],
              (1, {0: move(cx, cy), DEPART_FRAME: move(cx, cy), ARRIVE_FRAME: move(x, y)}),
              (2, {0: tuple_data(.83, .83), 5: tuple_data(1.14, 1.14), REVEAL_FRAME: tuple_data(1, 1),
                   DEPART_FRAME: tuple_data(1, 1), ARRIVE_FRAME: tuple_data(.21, .21),
                   ARRIVE_FRAME + 3: tuple_data(.31, .31), ARRIVE_FRAME + 8: tuple_data(.17, .17)}),
              (3, {0: 0, DEPART_FRAME: 0, DEPART_FRAME + 5: 90, DEPART_FRAME + 10: 180,
                   DEPART_FRAME + 15: 270, ARRIVE_FRAME: 360, FLY_FRAMES: 360}),
              (4, {0: 0.0, 4: 1.0, ARRIVE_FRAME + 3: 1.0, PUBLISH_FRAME: 0.0})),
        track(ring['uid'],
              (1, {0: move(cx, cy), 15: move(cx, cy), ARRIVE_FRAME - 1: move(x, y)}),
              (2, {0: tuple_data(.71, .71), 15: tuple_data(1.24, 1.24),
                   ARRIVE_FRAME - 1: tuple_data(.16, .16), FLY_FRAMES - 1: tuple_data(.55, .55)}),
              (4, {0: 0.0, 4: .95, 14: 0.0, ARRIVE_FRAME - 1: 0.0,
                   ARRIVE_FRAME + 3: .95, FLY_FRAMES - 1: 0.0})),
        track(sparks['uid'],
              (1, {0: move(cx, cy), 17: move(cx, cy), ARRIVE_FRAME - 1: move(x, y)}),
              (2, {0: tuple_data(.52, .52), 17: tuple_data(1.10, 1.10),
                   ARRIVE_FRAME - 1: tuple_data(.17, .17), FLY_FRAMES - 1: tuple_data(.58, .58)}),
              (4, {0: 0.0, 6: 1.0, 17: 0.0, ARRIVE_FRAME - 1: 0.0,
                   PUBLISH_FRAME: 1.0, FLY_FRAMES - 1: 0.0})),
    ])
    attach(d, 'card', shell, fly)
    overflow = deepcopy(shell)
    overflow['name'] = '实验羁绊_满栏购卡揭晓'
    renamed = {}
    for label in ('root', 'group', 'icon', 'face', 'title', 'flash', 'sparks'):
        old = uid('card/' + label)
        child = tree_part(overflow, old)
        renamed[old] = child['uid'] = uid('card-hold/' + label)
    hold = deepcopy(fly)
    hold.update(anim_name='实验羁绊_满栏只亮牌', max_frame=HOLD_FRAMES)
    for item in hold['dt']:
        item['name'] = renamed[item['name']]
        for subtrack in item['dt']:
            subtrack['dt'] = {k: v for k, v in subtrack['dt'].items() if int(k) <= DEPART_FRAME}
            if subtrack['tp'] == 1:
                subtrack['dt'] = {'0': {'val': move(cx, cy)}}
    hold['dt'][0]['dt'][0]['dt'][str(HOLD_FRAMES)] = {'val': False}
    opacity = next(t for t in hold['dt'][1]['dt'] if t['tp'] == 4)['dt']
    opacity[str(DEPART_FRAME)] = {'val': 1.0}
    opacity[str(HOLD_FRAMES - 1)] = {'val': 0.0}
    attach(d, 'card-hold', overflow, hold)
    return d
