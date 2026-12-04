"""Stage the two-card pilot on the existing Y3 market. Never modify production."""

import argparse
from copy import deepcopy
import json
from pathlib import Path
import shutil

import y3_bond_experiment_eca as eca


b, i = eca.b, eca.i
STAGE = eca.STAGE.parent / 'legacy-market-stage'
RESOURCE_STAGE = STAGE.parent / 'legacy-market-table-stage'
PURCHASE_CHECK = 'global_trigger/function/new/条件判断/判断是否符合购买军略卡牌条件.json'
GRANT = 'global_trigger/function/new/功能执行/3选1军略卡牌处理.json'
DESCRIPTION = 'tables/技能作用描述表.json'
TABLE_GROUPS = 'editor/tableeditorgroupinfo.json'
UI_INDEX = 'global_trigger/trigger/UI/index.txt'
MAIN_INDEX = 'global_trigger/function/new/index.txt'
NEW_INDEX = f'{eca.FOLDER}/index.txt'
DISPATCH = f'{eca.FOLDER}/{eca.NAMES[2]}.json'
LEGACY_BASE_TID = '2865cc4b-f637-44e5-a7c8-173e184f285d'
PILOT_KIND = '实验羁绊'
PILOT_LEVELS = ('map3', 'EntryMap')
RETIRED = [eca.PILOT_SHORTCUT, *(f'{eca.FOLDER}/{name}.json'
                               for k, name in eca.NAMES.items() if k != 2)]


def read(path):
    return json.loads(path.read_bytes())


def builder(doc):
    e = eca.DraftFunction({}, 2, [], '')
    e.serial = doc['trigger_id'] * 1000000 + 980000
    return e


def local(kind, name):
    arg, sub, _ = eca.TYPES[kind]
    return b.n(arg, sub, eca.native.tp([kind, name, 'local']))


def set_local(e, var, value):
    return e.action('SET_VARIABLE', b.n(100030, 1, *var['args_list']), value)


def build_universe(source):
    d = deepcopy(source)
    init = d['action'][0]['args_list'][1]['args_list'][0]
    table = init['args_list'][1]
    if (init['action_type'] != 'SET_VARIABLE' or table['sub_type'] != 'GET_COPY_OF_TABLE'
            or table['args_list'][0]['args_list'] != [LEGACY_BASE_TID]):
        raise ValueError('Original market configuration source changed')
    table['args_list'][0]['args_list'] = [eca.PILOT_TID]

    # Pilot cards are independent: preserve the ordinary UI, but do not render old set levels.
    render = d['sub_trigger']['1029231331']['action']
    actions = render[2]['args_list'][1]['args_list']
    if (render[1]['args_list'][0]['sub_type'] != 'd12a81b7840611f192ff819965134a73'
            or actions[9]['action_type'] != 'IF_THEN_ELSE'
            or actions[9]['args_list'][1]['args_list'][0]['action_type'] != 'SET_UI_COMP_VISIBLE'):
        raise ValueError('Original market renderer changed')
    actions[9] = actions[9]['args_list'][1]['args_list'][0]
    del actions[5]
    output = render[1]['args_list'][1]
    render[3]['args_list'][1] = b.n(100001, 'BOOL_NOT', b.n(100001, 'IS_TABLE_EMPTY', output))
    registrations = d['action'][1]['args_list'][1]['args_list']
    for tid in (1005163318, 799056695):
        registrations.remove(tid)
    return d


def build_purchase_check(source):
    d = deepcopy(source)
    e = builder(d)
    found = '已找到可购买军略'
    d['var_data'][0]['BOOLEAN'][found] = False
    d['var_data'][1][found] = 0
    d['var_data'][2].append(found)
    var = local('BOOLEAN', found)
    reset, traverse, afford, ret = d['action']
    if traverse['action_type'] != 'TRAVERSE_TABLE_NEW' or afford['action_type'] != 'IF_THEN_ELSE':
        raise ValueError('Original affordability check changed')
    pool = traverse['args_list'][0]
    matched = traverse['args_list'][1]['args_list'][0]
    if matched['args_list'][0]['args_list'][0]['condition_type'] != 'ABILITY_COMPARE':
        raise ValueError('Original card match changed')
    row = b.n(100002, 'ITER_TABLE_KEY_INT')
    kind = eca.native.get(pool, row, '升级机制')
    allowed = e.cond('OR', e.compare(kind, '!=', b.text(PILOT_KIND), 'STRING_COMPARE'),
                     e.cond('AND', e.yes(eca.native.get(pool, row, '是否解锁', 'BOOLEAN')),
                            e.no(eca.native.get(pool, row, '是否已抽取', 'BOOLEAN'))))
    matched['args_list'][0]['args_list'].append(allowed)
    matched['args_list'][1]['args_list'].insert(1, set_local(e, var, eca.native.flag(True)))
    afford['args_list'][0]['args_list'].insert(0, e.yes(var))
    d['action'] = [reset, set_local(e, var, eca.native.flag(False)), traverse, afford, ret]
    return d


def build_grant(source):
    d = deepcopy(source)
    e = builder(d)
    locate, *followup = d['action']
    loop = locate['args_list'][1]['args_list'][0]
    match = loop['args_list'][1]['args_list'][0]
    common = match['args_list'][1]['args_list'][6]
    native_actions = common['args_list'][1]['args_list']
    if ([a['action_type'] for a in native_actions[:4]] != ['SET_TABLE_VALUE_ND'] * 3 + ['SET_VARIABLE']
            or native_actions[3]['args_list'][1]['sub_type'] != 'UNIT_ADD_ABILITY'):
        raise ValueError('Original common grant path changed')
    pool = loop['args_list'][0]
    row = b.n(100002, 'ITER_TABLE_KEY_INT')
    saved_row = local('INTEGER', 'index')
    player = local('PLAYER', '执行玩家')
    added = local('ABILITY', '新增军略技能')
    kind = local('STRING', '升级机制')
    pilot = lambda: e.compare(kind, '==', b.text(PILOT_KIND), 'STRING_COMPARE')
    grant_record = native_actions[4:]
    mark_unclaimed = [e.action('SET_TABLE_VALUE_ND', pool, row, b.text(field), eca.native.flag(False))
                      for field in ('是否已抽取', '是否格子展示')]
    price = b.n(100000, 'I2F', eca.table_int(pool, row, '价格'))
    refund = eca.call(e, eca.MONEY_FID, player, b.lit(100037, eca.GOLD), price, optional=1)
    exists = lambda: e.exists(added)
    native_actions[4:] = [e.branch([pilot()], [
        e.branch([exists()], grant_record, [*mark_unclaimed, refund])
    ], deepcopy(grant_record))]
    # Both paths reuse the existing grant nodes. The copy needs fresh element IDs.
    alternate = native_actions[4]['args_list'][2]
    for n in b.walk(alternate):
        if 'element_id' in n:
            n['element_id'] = e.id()
    d['action'] = [locate, e.branch([pilot()], [
        e.branch([exists()], [eca.call(e, eca.function_id(2), player, saved_row)])
    ], followup)]
    return d


def add_descriptions(source):
    t = deepcopy(source)
    data = t['table_data']['data']
    last = max(int(r[0]) for r in data[2:] if r[0])
    for offset, (card_id, ability) in enumerate(eca.PILOT_ABILITIES.items(), 1):
        text = f'立即随机获得 30 至 300 {eca.PILOT_CURRENCY_NAMES[card_id]}。每局只能获得一次。'
        values = {'key': str(last + offset), '技能类型': ability, '类型倾向标记': '被动',
                  '默认描述': text, '技能描述等级1': text}
        data.append([values.get(field, '') for field in data[0]])
    return t


def build_payload(map_path):
    source = lambda rel: read(map_path / rel)
    payload = eca.build_pilot_card_assets(map_path)
    payload.update({
        eca.UNIVERSE: build_universe(source(eca.UNIVERSE)),
        eca.CHEAT: source(eca.CHEAT),
        PURCHASE_CHECK: build_purchase_check(source(PURCHASE_CHECK)),
        GRANT: build_grant(source(GRANT)),
        DESCRIPTION: add_descriptions(source(DESCRIPTION)),
        UI_INDEX: source(UI_INDEX),
        DISPATCH: eca.build_immediate_currency(source(eca.TEMPLATE)),
        NEW_INDEX: {Path(DISPATCH).name: 0},
        MAIN_INDEX: source(MAIN_INDEX),
    })
    payload[MAIN_INDEX]['实验羁绊军略.folder'] = max(payload[MAIN_INDEX].values()) + 1
    return payload


def pilot_registrations(groups):
    return [n['items'][1] for n in b.walk(groups)
            if n.get('__tuple__') and n.get('items', [None])[0] == eca.PILOT_TID]


def register_pilot_table(source, group_name=None):
    groups = deepcopy(source)
    name = Path(eca.PILOT_TABLE).stem
    previous = pilot_registrations(groups)
    if previous:
        if previous != [name]:
            raise ValueError('Pilot TID has duplicate or conflicting table registrations')
        return groups
    target = groups if group_name is None else next(g['group'] for g in groups if g.get('name') == group_name)
    target.append(eca.native.tp([eca.PILOT_TID, name]))
    return groups


def validate_tables(resources, runtime_tid, expected_rows=None):
    name = Path(eca.PILOT_TABLE).stem
    if runtime_tid != eca.PILOT_TID:
        raise ValueError('Market source references a different table ID')
    if expected_rows is None:
        expected_rows = eca.PILOT_ABILITIES
    reference = None
    for level in PILOT_LEVELS:
        prefix = f'maps/{level}/'
        tbl = resources.get(prefix + eca.PILOT_TABLE)
        if tbl is None:
            raise ValueError(f'{level}: missing pilot table')
        if tbl['tid'] != runtime_tid:
            raise ValueError(f'{level}: table ID differs from the market source')
        if pilot_registrations(resources.get(prefix + TABLE_GROUPS, [])) != [name]:
            raise ValueError(f'{level}: missing or ambiguous pilot table registration')
        data = tbl['table_data']['data']
        rows = {int(r[0]): r[1] for r in data[2:]}
        if tbl['table_data']['key'] != [0] or rows != expected_rows or len(data[2:]) != len(expected_rows):
            raise ValueError(f'{level}: pilot key or card rows differ from the configured abilities')
        if reference is not None and reference != data:
            raise ValueError(f'{level}: pilot table schema or data differs across levels')
        reference = data


def market_table_id(doc):
    init = doc['action'][0]['args_list'][1]['args_list'][0]
    dst, copy = init['args_list']
    literal, = copy['args_list']
    if (init['action_type'] != 'SET_VARIABLE' or dst['args_list'][0]['items'] != ['TABLE', '军令卡牌base-表']
            or copy['sub_type'] != 'GET_COPY_OF_TABLE' or literal['arg_type'] != 100011
            or literal['sub_type'] != 1):
        raise ValueError('Market does not copy a static table into the original pool')
    tid, = literal['args_list']
    return tid


def build_table_resources(formal_map, market):
    project = formal_map.parents[1]
    table = eca.build_pilot_card_assets(formal_map)[eca.PILOT_TABLE]
    resources = {}
    for level in PILOT_LEVELS:
        prefix = f'maps/{level}/'
        map_path = project / prefix
        resources[prefix + eca.PILOT_TABLE] = deepcopy(table)
        resources[prefix + TABLE_GROUPS] = register_pilot_table(
            read(map_path / TABLE_GROUPS), 'new' if level == 'map3' else None)
    resources['maps/EntryMap/' + DESCRIPTION] = add_descriptions(
        read(project / 'maps/EntryMap' / DESCRIPTION))
    validate_tables(resources, market_table_id(market))
    return resources


def checked_probe(formal_map):
    probe = eca.PROBE.resolve()
    formal = formal_map.resolve().parents[1]
    if (not probe.is_relative_to(eca.STAGE.parent.resolve()) or probe.name != 'CodexBondMarketProbe'
            or probe.is_relative_to(formal) or (probe / 'header.lock').exists()):
        raise ValueError('Expected a closed, isolated pilot project')
    header = read(probe / 'header.project')
    formal_header = read(formal / 'header.project')
    if (header['project_name'] != probe.name or header['entry_map']['name'] != 'map3'
            or header['project_id'] == formal_header['project_id']):
        raise ValueError('Pilot project identity could not be verified')
    return probe


def update_table_resources(resources, formal_map):
    probe = checked_probe(formal_map)
    original = formal_map.resolve().parents[1]
    market = read(probe / 'maps/map3' / eca.UNIVERSE)
    validate_tables(resources, market_table_id(market))
    backup = STAGE.parent / 'before-pilot-table-registration'
    changes = {}
    for rel, doc in resources.items():
        path = probe / rel
        if not path.resolve().is_relative_to(probe):
            raise ValueError(f'Path escapes pilot project: {rel}')
        if path.is_file():
            current = read(path)
            if current == doc:
                continue
            donor = original / rel
            if not donor.is_file() or read(donor) != current:
                raise ValueError(f'Pilot file has unexpected edits; not replacing: {rel}')
        changes[rel] = doc
    if changes and backup.exists():
        raise ValueError('Previous table backup exists; refusing to replace it')
    for rel in changes:
        path = probe / rel
        if path.is_file():
            previous = backup / rel
            previous.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, previous)
    eca.write_payload(probe, changes)
    validate_tables({rel: read(probe / rel) for rel in resources}, market_table_id(market))
    return len(changes)


def update_probe(payload, formal_map):
    probe = checked_probe(formal_map)
    target = probe / 'maps/map3'
    backup = STAGE.parent / 'before-legacy-market'
    if backup.exists():
        raise ValueError('Previous backup exists; refusing to replace it')
    old_paths = [*payload, *RETIRED]
    for name in old_paths:
        dst = target / name
        if not dst.resolve().is_relative_to(target.resolve()):
            raise ValueError(f'Path escapes pilot map: {name}')
        candidates = [eca.STAGE / name, formal_map / name]
        if dst.exists() and not any(base.is_file() and read(base) == read(dst) for base in candidates):
            raise ValueError(f'Pilot file differs from the original and previous stage: {name}')
    for name in old_paths:
        dst = target / name
        if dst.is_file():
            previous = backup / name
            previous.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(dst, previous)
    eca.write_payload(target, payload)
    for name in RETIRED:
        dst = target / name
        if dst.is_file():
            dst.unlink()
    return probe / 'header.project'


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    flags = cli.add_mutually_exclusive_group()
    flags.add_argument('--apply-to-existing-probe', action='store_true')
    flags.add_argument('--apply-table-resources', action='store_true')
    args = cli.parse_args()
    if args.apply_to_existing_probe or args.apply_table_resources:
        cli.error('The bond pilot was retired after formal acceptance. Do not write it back.')
    payload = build_payload(b.MAP)
    resources = build_table_resources(b.MAP, payload[eca.UNIVERSE])
    eca.write_payload(STAGE, payload)
    print(f'{len(payload)} files staged in {STAGE}')
    eca.write_payload(RESOURCE_STAGE, resources)
    print(f'{len(resources)} cross-map resources staged in {RESOURCE_STAGE}')


if __name__ == '__main__':
    main()
