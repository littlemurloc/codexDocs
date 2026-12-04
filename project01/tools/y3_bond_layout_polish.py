"""Pilot UI bounds fixes using the existing prefab bindings."""

from copy import deepcopy

from y3_bond_feedback_ui import pos, tree_part, tuple_data
from y3_bond_legacy_pilot import b
from y3_bond_runtime_polish import TEAM_PANEL


HERO_OFFER = 'ui/prefab/伙伴选择面板.json'
TEAM_ROW = 'ui/prefab/英雄队伍信息02.json'
REWARD_ROW = 'ui/prefab/战报奖励行.json'
TEAM_GRID = 'd3311193-6074-4956-89a7-2ddebcffb236'
TILE_W, TILE_H, PANEL_W, PANEL_H = 392, 56, 414, 570


def hero_badges(source):
    d = deepcopy(source)
    badges = [n for n in b.walk(d['data']) if n.get('name') == '品质' and n.get('type') == 4]
    if len(badges) != 3:
        raise ValueError('Hero offer badge layout changed')
    for n in badges:
        n.update(size_adaptive=False, open_adapter=False, size=tuple_data(44, 44),
                 pos_data=pos(35, 378, 250, 416.67))
    return d


def compact_roster(source):
    d = deepcopy(source)
    root = d['data']
    if root['size']['items'] != [500.0, 80.0]:
        raise ValueError('Native roster tile bounds changed')
    sx, sy = TILE_W / 500, TILE_H / 80
    for elem in b.walk(root):
        if 'prefab_sub_key' not in elem:
            continue
        if 'size' in elem:
            w, h = elem['size']['items']
            elem['size'] = tuple_data(round(w * sx, 4), round(h * sy, 4))
        if elem is not root and 'pos_data' in elem:
            xy = elem['pos_data']['items']
            elem['pos_data'] = tuple_data(round(xy[0] * sx, 4), round(xy[1] * sy, 4), *xy[2:])
        if 'adapter_option' in elem:
            opts = elem['adapter_option']
            elem['adapter_option'] = [*opts[:4], opts[4] * sy, opts[5] * sy, opts[6] * sx, opts[7] * sx]
        if 'font' in elem:
            font, size = elem['font']['items']
            elem['font'] = tuple_data(font, max(15, round(size * sy)))
    return d


def constrain_roster(artboard):
    root = tree_part(artboard, TEAM_PANEL)
    left, bottom = 14, 184
    root.update(size=tuple_data(PANEL_W, PANEL_H), pos_data=pos(left + PANEL_W / 2, bottom + PANEL_H / 2),
                adapter_option=[False, True, True, False, 1080 - bottom - PANEL_H,
                                bottom, left, 1920 - left - PANEL_W])
    for key in ('9b13f066-ce8a-45cc-b643-dba1eb0c439b', 'fa72fafa-8361-4530-a2cc-4201fc0b09a8', TEAM_GRID):
        n = tree_part(root, key)
        n.update(size=tuple_data(PANEL_W, PANEL_H),
                 pos_data=pos(PANEL_W / 2, PANEL_H / 2, PANEL_W, PANEL_H))
    title = tree_part(root, '909df869-defe-4654-a5ea-3e83f9d908b0')
    title['pos_data'] = pos(50, PANEL_H + 18, PANEL_W, PANEL_H)
    grid = tree_part(root, TEAM_GRID)
    grid.update(grid_space=tuple_data(8, 6), grid_size=tuple_data(TILE_W, TILE_H))


def no_preview_reward_icon(source):
    d = deepcopy(source)
    icon, = [a for a in b.walk(d['data']) if a.get('name') == '图标' and a.get('type') == 4]
    icon.update(image=999, visible=False)
    return d
