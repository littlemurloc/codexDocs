"""Stage cards 1-11 on the legacy market and its registered damage trigger."""

from copy import deepcopy
from pathlib import Path

import y3_bond_legacy_pilot as market


eca, b, i = market.eca, market.b, market.i
STAGE = market.STAGE.parent / 'fixed-damage-stage'
CATALOG = Path(__file__).resolve().parents[1] / 'docs/design/data/y3-bond-experiment-catalog.json'
DAMAGE_TRIGGER = 'global_trigger/trigger/关卡初始化内容/universe05.json'
DAMAGE_CHILD = '1404961588'
BONUS_FID = eca.function_id(10)
BONUS_NAME = '10_计算实验羁绊固定增伤'
BONUS_PATH = f'{eca.FOLDER}/{BONUS_NAME}.json'
READY = '实验羁绊_已获得固定增伤'
ABILITY_IDS = {n: 134286000 + n for n in range(1, 12)}
FACTIONS = ('蜀国', '魏国', '吴国', '群雄')
RANKS = ('前排', '中排', '后排')
TROOP_TAGS = (('盾兵',), ('骑兵',), ('弓兵',), ('刀兵', '枪兵'))
NAMES = (*FACTIONS, *RANKS, '盾兵', '骑兵', '弓兵', '步兵')


def bonus_function(template, extend=None):
    f = eca.DraftFunction(template, 10, [('UNIT_ENTITY', '伤害来源单位')],
                          '读取伤害来源和当前持卡，不写单位属性。返回给原伤害公式的百分数。',
                          name=BONUS_NAME)
    source = f.var('UNIT_ENTITY', '伤害来源单位')
    player = f.var('PLAYER', '来源玩家')
    pool = f.var('TABLE', '玩家当前军略配置')
    amount = f.var('FLOAT', '新增伤害百分数')
    rank = f.var('INTEGER', '英雄战前阵型编号')
    index = f.var('INTEGER', '玩家队伍索引')

    def tag(name):
        return f.cond('UNIT_HAS_TAG', source, b.text(name))

    def held_add(key, points):
        row = i(key)
        return f.branch([f.cond('TABLE_HAS_KEY', pool, row)], [
            f.branch([f.yes(eca.native.get(pool, row, '是否已抽取', 'BOOLEAN'))],
                     [f.set(amount, b.math(amount, '+', b.f(points)))])
        ])

    hero = [f.branch([tag(t)], [held_add(n, 10)]) for n, t in enumerate(FACTIONS, 1)]
    hero.append(f.branch([f.cond('HAS_KV_ANY', source, b.text('归属阵型编号'))], [
        f.set(rank, b.n(100002, 'GET_INTEGER_KV', source, b.text('归属阵型编号'))),
        *(f.branch([f.integer_condition(rank, '>=', i(lo)), f.integer_condition(rank, '<=', i(lo + 2))],
                   [held_add(n, 20)]) for n, lo in enumerate((1, 4, 7), 5))
    ]))
    soldiers = [f.branch([tag(tags[0]) if len(tags) == 1 else f.cond('OR', *(tag(t) for t in tags))],
                         [held_add(n, 20)]) for n, tags in enumerate(TROOP_TAGS, 8)]
    player_index = b.n(100002, '9384d061198e11ef967be8c829c05699', player,
                       call_rt_index=0, op_arg=[], op_arg_enable=[])
    source_pool = b.n(100011, 'VARIABLE', eca.native.tp(['TABLE', '军令卡牌base-表']), index)
    players = b.n(100027, 14, eca.native.tp(['PLAYER_GROUP', 'playerList']))
    ready = b.n(100001, 'GET_BOOLEAN_KV', player, b.text(READY))
    classify = f.branch([tag('仆从伙伴')], hero, [
        f.branch([f.cond('HAS_KV_ANY', source, b.text('所属英雄'))], [
            f.branch([f.exists(b.ukv(source, '所属英雄'))], soldiers)
        ])
    ])
    extras = extend(f, source, player, pool, amount) if extend else []
    return f.finish([
        f.set(amount, b.f(0)),
        f.branch([f.exists(source)], [
            f.set(player, b.player(source)),
            f.branch([f.cond('ROLE_IN_GROUP', player, players),
                      f.cond('HAS_KV_ANY', player, b.text(READY))], [
                f.branch([f.yes(ready)], [
                    f.set(index, player_index),
                    f.branch([f.integer_condition(index, '>', i(0))], [f.set(pool, source_pool), classify, *extras])
                ])
            ])
        ]),
        f.ret('FLOAT', amount),
    ])


def hook_damage(source):
    d = deepcopy(source)
    registrations = d['action'][0]
    if not registrations['enable'] or registrations['args_list'][1]['args_list'].count(int(DAMAGE_CHILD)) != 1:
        raise ValueError('Expected exactly one active native injury handler')
    tr = d['sub_trigger'][DAMAGE_CHILD]
    targets = [n for n in b.walk(tr['action']) if n.get('element_id') == 1404961588000053]
    node, = targets
    dest, original = node['args_list']
    if (node['action_type'] != 'SET_VARIABLE' or '所有伤害%加成' not in str(dest)
            or original['sub_type'] != 'GET_UNIT_ATTR' or original['args_list'][2]['args_list'] != ['extra_dmg']):
        raise ValueError('Native extra damage calculation changed')
    source_unit = original['args_list'][0]
    bonus = b.n(100000, BONUS_FID, source_unit, call_rt_index=0, op_arg=[], op_arg_enable=[])
    node['args_list'][1] = b.math(original, '+', bonus)
    return d


def extend_market(payload):
    universe = payload[eca.UNIVERSE]
    e = market.builder(universe)
    universe['action'][0]['args_list'][1]['args_list'].append(
        e.setkv(b.n(100025, 'PICKED_PLAYER'), READY, eca.native.flag(False)))
    grant = payload[market.GRANT]
    e = market.builder(grant)
    e.serial += 1000
    award = grant['action'][1]['args_list'][1]['args_list'][0]['args_list'][1]['args_list']
    row = market.local('INTEGER', 'index')
    player = market.local('PLAYER', '执行玩家')
    award.append(e.branch([e.integer_condition(row, '>=', i(1)), e.integer_condition(row, '<=', i(11))],
                          [e.setkv(player, READY, eca.native.flag(True))]))


def extend_assets(payload, map_path, card_names=None, group='固定增伤'):
    if card_names is None:
        card_names = {card: f'{NAMES[card - 1]}增伤' for card in ABILITY_IDS}
    catalog = market.read(CATALOG)['table_data']['data']
    descriptions = {int(row[0]): row[1] for row in catalog[2:]}
    display = market.read(map_path / 'editor_table/abilityall/134250143.json')
    language = payload['zhlanguage.json']
    cards = payload[eca.PILOT_TABLE]['table_data']['data']
    labels = cards[0]
    for card_id, name in card_names.items():
        ability_id = 134286000 + card_id
        path = f'editor_table/abilityall/{ability_id}.json'
        keys = 1918790000 + card_id, 1918790100 + card_id
        if (map_path / path).exists() or any(str(k) in language for k in keys):
            raise ValueError(f'Fixed damage card ID already occupied: {card_id}')
        language[str(keys[0])] = f'军略试验·{name}'
        language[str(keys[1])] = descriptions[card_id]
        payload[path] = dict(display, _ref_=ability_id, key=ability_id, uid=str(ability_id),
                             name=keys[0], desc=keys[1], description=keys[1],
                             suffix='实验羁绊', kv={}, ability_max_level=1)
        row = list(cards[2])
        for field, value in {'key': str(card_id), '技能类型': ability_id, '子归类': group}.items():
            row[labels.index(field)] = value
        cards.append(row)
    cards[2:] = sorted(cards[2:], key=lambda row: int(row[0]))
    return descriptions


def extend_descriptions(table, descriptions, ability_ids=None):
    data = table['table_data']['data']
    last = max(int(row[0]) for row in data[2:] if row[0])
    for card_id, ability_id in (ABILITY_IDS if ability_ids is None else ability_ids).items():
        values = {'key': str(last + card_id), '技能类型': ability_id, '类型倾向标记': '被动',
                  '默认描述': descriptions[card_id], '技能描述等级1': descriptions[card_id]}
        data.append([values.get(field, '') for field in data[0]])


def build_project(formal_map):
    payload = market.build_payload(formal_map)
    resources = market.build_table_resources(formal_map, payload[eca.UNIVERSE])
    extend_market(payload)
    descriptions = extend_assets(payload, formal_map)
    payload[BONUS_PATH] = bonus_function(market.read(formal_map / eca.TEMPLATE))
    payload[market.NEW_INDEX][Path(BONUS_PATH).name] = 1
    payload[DAMAGE_TRIGGER] = hook_damage(market.read(formal_map / DAMAGE_TRIGGER))
    for level in market.PILOT_LEVELS:
        resources[f'maps/{level}/{eca.PILOT_TABLE}'] = deepcopy(payload[eca.PILOT_TABLE])
    extend_descriptions(payload[market.DESCRIPTION], descriptions)
    extend_descriptions(resources[f'maps/EntryMap/{market.DESCRIPTION}'], descriptions)
    market.validate_tables(resources, market.market_table_id(payload[eca.UNIVERSE]),
                           ABILITY_IDS | eca.PILOT_ABILITIES)
    return {f'maps/map3/{n}': v for n, v in payload.items()} | resources


if __name__ == '__main__':
    files = build_project(b.MAP)
    eca.write_payload(STAGE, files)
    print(f'Staged {len(files)} project-relative files under {STAGE}; no project was modified.')
