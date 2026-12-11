"""Synchronize the card timeline used by the editor and map runtime."""

from copy import deepcopy

import y3_run_hud as h


REGISTRY = 'uianim.json'
FLIGHT = h.ui.uid('card/animation')


def build(map_path):
    board, registry, hud, grant = (h.m.read(map_path / p) for p in (h.BOARD, REGISTRY, h.HUD, h.m.GRANT))
    launch = h.node(grant, 454042342985226)
    assert launch['action_type'] == 'PLAY_UI_COMP_ANIM_NEW'
    assert launch['args_list'][1]['args_list'] == [FLIGHT]
    flight = board['anim_data'][FLIGHT]
    old = registry[FLIGHT]
    assert old['group'] == flight['group'] == board['uid']
    assert FLIGHT in board['ui_anims']

    button = h.part(hud, h.POOL_BUTTON)
    area, = [n for n in hud['children'] if button in n.get('children', [])]
    target = [origin - size / 2 + offset for origin, size, offset in zip(
        area['pos_data']['items'][:2], area['size']['items'], button['pos_data']['items'][:2])]
    for name in ('group', 'flash', 'sparks'):
        uid = h.ui.uid('card/' + name)
        channel, = [ch for ch in flight['dt'] if ch['name'] == uid]
        track, = [ch['dt'] for ch in channel['dt'] if ch['tp'] == 1]
        assert track[str(h.ui.ARRIVE_FRAME)]['val']['items'][2:] == target

    registry[FLIGHT] = deepcopy(flight)
    return {REGISTRY: registry}
