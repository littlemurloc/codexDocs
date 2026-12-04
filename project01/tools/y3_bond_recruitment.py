"""Native recruitment effects for the cumulative experimental card candidate."""

from copy import deepcopy

import y3_bond_legacy_pilot as market
from y3_bond_wave_skip import actions, node


eca, b, i = market.eca, market.b, market.i
DIRECT_CARDS = {30: '双将来投', 31: '蜀将来投', 32: '魏将来投', 33: '吴将来投', 34: '群雄来投'}
CARDS = {27: '同袍来投', **DIRECT_CARDS}
NAMES = {19: '19_筛选可招募武将', 20: '20_检查直接招募名额', 21: '21_发放直接招募武将',
         22: '22_返回付费招募阵营限制'}
PENDING_CARD = '实验羁绊_待入队军略编号'
PENDING_COUNT = '实验羁绊_待入队名额'
FACTION_USES = '实验羁绊_阵营招募剩余次数'
QUOTE_FACTION = '实验羁绊_本次招募限定阵营'
PLAYER_KEYS = (PENDING_CARD, PENDING_COUNT, FACTION_USES, QUOTE_FACTION)
ROSTER = '7db9ce05-ebe6-47f0-8332-c9c5a24fa1d3'
INDEX = '9384d061198e11ef967be8c829c05699'
IS_UNLOCKED = 'bf86edf4477311f0a422c7171cb39319'
IS_IN_TEAM = '0b87c2a29b6a11f1bb48bbedd4def87d'
CREATE_HERO = 'df4b0357949e11f1bc8dc596ba0dbd93'
LOCK_TEAM = 'cdfb90cf7a8311f195011da7dafc7da7'
LOCK_PATH = 'global_trigger/function/new/功能执行/是否锁定队伍行动状态.json'
PREP_LOCK = '实验羁绊_本次备战移动锁'
REFRESH_FORMATION = '342aa6139aae11f1bf14ad17605e3274'
FACTIONS = {31: '蜀国', 32: '魏国', 33: '吴国', 34: '群雄'}


def expr(arg, fid, *args):
    return b.n(arg, fid, *args, call_rt_index=0, op_arg=[], op_arg_enable=[])


def exp(arg, index, *args):
    return expr(arg, eca.function_id(index), *args)


def draft(template, index, args, comment):
    return eca.DraftFunction(template, index, args, comment, name=NAMES[index])


def count(table):
    return b.n(100002, 'GET_TABLE_LENGTH', table)


def nd_unit(table, row, field='单位类型'):
    return b.n(100116, 'GET_UNIT_NAME_TABLE_VAR_ND', table, row, b.text(field))


def team(player):
    return b.n(100026, 14, eca.native.tp(['UNIT_GROUP', '玩家队伍']), expr(100002, INDEX, player))


def prevent_duplicate_prep_locks(source):
    """Treat repeated lock calls during the same preparation as enrollment, not stacking."""
    d = deepcopy(source)
    e = market.builder(d)
    for pick, release in ((1632015069000030, 1632015069000069), (1632015069000049, 1632015069000088)):
        lock_body = actions(node(d['action'], pick))
        add, = lock_body
        unit, state = add['args_list']
        if add['action_type'] != 'ADD_STATE' or state != b.lit(100075, 8):
            raise ValueError('Unexpected native preparation lock action')
        owned = b.n(100001, 'GET_BOOLEAN_KV', unit, b.text(PREP_LOCK))
        active = b.n(100001, 'HAS_BUFF_STATUS', unit, state)
        lock_body[:] = [e.branch([e.cond('OR', e.no(owned), e.no(active))], [
            add, e.setkv(unit, PREP_LOCK, eca.native.flag(True)),
        ])]
        # Clear the marker even if native release skips a dead unit; keep the original
        # release predicates and loop so this patch does not alter other state behavior.
        actions(node(d['action'], release)).append(e.setkv(unit, PREP_LOCK, eca.native.flag(False)))
    return d


def player_flag(player, field):
    return b.n(100001, 'VARIABLE', eca.native.tp(['BOOLEAN', field]), expr(100002, INDEX, player))


def player_integer(player, field):
    return b.n(100002, 6, eca.native.tp(['INTEGER', field]), expr(100002, INDEX, player))


def matches_faction(f, card, kind):
    return f.cond('OR', f.integer_condition(card, '==', i(0)),
        *(f.cond('AND', f.integer_condition(card, '==', i(n)),
                 f.cond('UNIT_HAS_TAG', kind, b.text(tag))) for n, tag in FACTIONS.items()))


def can_recruit_here(f, player):
    return [
        *eca.market_open(f),
        f.yes(b.n(100001, 'VARIABLE', eca.native.tp(['BOOLEAN', '局内招募_正式关卡']))),
        f.yes(player_flag(player, '首将招募_已入队')),
        f.no(player_flag(player, '首将招募_提交中')),
    ]


def roster_candidates(template):
    f = draft(template, 19, [('PLAYER', '执行玩家'), ('INTEGER', '限定阵营'),
                             ('BOOLEAN', '满队升级模式')],
              '沿用原招募解锁条件，按招募模式筛选新武将或可升级的已有武将。')
    player = f.var('PLAYER', '执行玩家')
    faction = f.var('INTEGER', '限定阵营')
    upgrade = f.var('BOOLEAN', '满队升级模式')
    result = f.var('TABLE', '可入队武将')
    duplicate = f.var('BOOLEAN', '类型已登记')
    kind = f.var('UNIT_NAME', '正在检查武将')
    roster = b.lit(100011, ROSTER)
    row = b.n(100002, 'ITER_TABLE_KEY_INT')
    selected = nd_unit(roster, row)
    allowed = f.cond('OR', f.yes(expr(100001, IS_UNLOCKED, player, kind)),
                     f.yes(eca.native.get(roster, row, '是否解锁', 'BOOLEAN')))
    next_slot = b.n(100002, 'INT_PLUS_ONE', count(result))
    belongs = f.compare(expr(100001, IS_IN_TEAM, player, kind), '==', upgrade, 'BOOL_COMPARE')
    dedupe = f.action('TRAVERSE_TABLE_NEW', result, b.n(100022, 1,
        f.branch([f.compare(nd_unit(result, row), '==', kind, 'UNIT_CLASS_COMPARE')],
                 [f.set(duplicate, eca.native.flag(True))])))
    dedupe.update(op_arg=[eca.native.flag(True)], op_arg_enable=[True])
    collect = f.action('TRAVERSE_TABLE_NEW', roster, b.n(100022, 1,
        f.set(kind, selected),
        f.branch([f.compare(kind, '!=', b.n(100116, 'NONE_UNIT_KEY'), 'UNIT_CLASS_COMPARE')], [
            f.branch([allowed, matches_faction(f, faction, kind), belongs], [
                f.set(duplicate, eca.native.flag(False)), dedupe,
                f.branch([f.no(duplicate)], [
                    f.action('SET_TABLE_VALUE_ND', result, next_slot, b.text('单位类型'), kind)
                ]),
            ]),
        ]),
    ))
    collect.update(op_arg=[eca.native.flag(True)], op_arg_enable=[True])
    return f.finish([f.set(result, b.n(100011, 'GET_NEW_TABLE')), collect, f.ret('TABLE', result)])


def direct_faction(f, card, faction):
    return [f.set(faction, card),
            f.branch([f.integer_condition(card, '==', i(30))], [f.set(faction, i(0))])]


def purchase_allowed(template):
    f = draft(template, 20, [('PLAYER', '执行玩家'), ('ABILITY_NAME', '军略技能')],
              '非直招牌快速返回；直招检查现有英雄、可用阵位与候选数量，不提前抽签。')
    player = f.var('PLAYER', '执行玩家')
    ability = f.var('ABILITY_NAME', '军略技能')
    card = f.var('INTEGER', '招募牌编号')
    faction = f.var('INTEGER', '限定阵营')
    need = f.var('INTEGER', '需要空位数')
    ranks = f.var('TABLE', '已占阵位')
    ok = f.var('BOOLEAN', '可购买')
    unit = b.unit('FOR_EACH_SELECTED_UNIT')
    rank = eca.kv(unit, '归属阵型编号', 'INTEGER')
    scan = f.pick(team(player), [f.branch([f.exists(unit)], [
        f.branch([f.cond('HAS_KV_ANY', unit, b.text('归属阵型编号'))], [
            f.branch([f.integer_condition(rank, '>=', i(1)), f.integer_condition(rank, '<=', i(9))], [
                f.action('SET_TABLE_VALUE_1D', ranks, rank, eca.native.flag(True)),
            ]),
        ]),
    ])])
    return f.finish([
        f.set(ok, eca.native.flag(True)), f.set(card, i(0)), f.set(need, i(1)),
        *(f.branch([f.compare(ability, '==', b.lit(100039, 134286000 + n), 'ABILITY_COMPARE')],
                   [f.set(card, i(n))]) for n in DIRECT_CARDS),
        f.branch([f.integer_condition(card, '>', i(0))], [
            f.set(ok, eca.native.flag(False)),
            f.branch([*can_recruit_here(f, player),
                      f.integer_condition(eca.kv(player, PENDING_COUNT, 'INTEGER'), '==', i(0))], [
                f.branch([f.integer_condition(card, '==', i(30))], [f.set(need, i(2))]),
                f.set(ranks, b.n(100011, 'GET_NEW_TABLE')), scan,
                f.branch([f.integer_condition(b.n(100002, 'MATH_OPERATION', i(9), b.lit(100016, '-'),
                                                    count(ranks)), '>=', need)], [
                    *direct_faction(f, card, faction),
                    f.branch([f.integer_condition(count(exp(100011, 19, player, faction, eca.native.flag(False))), '>=', need)],
                             [f.set(ok, eca.native.flag(True))]),
                ]),
            ]),
        ]),
        f.ret('BOOLEAN', ok),
    ])


def grant_pending(template):
    f = draft(template, 21, [('PLAYER', '执行玩家')],
              '复用原入队操作并回查；只有实际入队才消耗名额，失败留待下一次备战。')
    player = f.var('PLAYER', '执行玩家')
    pool = f.var('TABLE', '可选武将')
    round_ = f.var('INTEGER', '本次尝试序号')
    card = f.var('INTEGER', '招募牌编号')
    faction = f.var('INTEGER', '限定阵营')
    kind = f.var('UNIT_NAME', '抽中武将')
    credited = f.var('BOOLEAN', '本次有武将入队')
    owed = eca.kv(player, PENDING_COUNT, 'INTEGER')
    active = f.integer_condition(owed, '>', i(0))
    free_slot = expr(100002, 'a59bedc194a011f1aa6ec596ba0dbd93', team(player))
    enough = f.integer_condition(free_slot, '>', i(0))
    draw = f.branch([enough], [
        f.set(pool, exp(100011, 19, player, faction, eca.native.flag(False))),
        f.branch([f.integer_condition(count(pool), '>', i(0))], [
            f.set(kind, nd_unit(pool, b.n(100002, 'RANDOM_INT', i(1), count(pool)))),
            eca.call(f, CREATE_HERO, kind, player),
            f.branch([f.yes(expr(100001, IS_IN_TEAM, player, kind))], [
                f.setkv(player, PENDING_COUNT, b.n(100002, 'MATH_OPERATION', owed, b.lit(100016, '-'), i(1))),
                f.set(credited, eca.native.flag(True)),
            ], [f.action('BREAK_LOOP')]),
        ], [f.action('BREAK_LOOP')]),
    ], [f.action('BREAK_LOOP')])
    loop = f.action('FOR_INT_DO_ACTION_NEW', round_, i(1), i(2), b.n(100022, 1,
                    f.branch([active], [draw], [f.action('BREAK_LOOP')])))
    loop.update(op_arg=[None], op_arg_enable=[False])
    return f.finish([
        f.branch([active, *can_recruit_here(f, player)], [
            f.set(card, eca.kv(player, PENDING_CARD, 'INTEGER')),
            *direct_faction(f, card, faction),
            f.set(credited, eca.native.flag(False)), loop,
            f.branch([f.yes(credited)], [
                eca.call(f, LOCK_TEAM, eca.native.flag(True)),
                eca.call(f, REFRESH_FORMATION, player, eca.native.flag(True)),
            ]),
            f.branch([f.integer_condition(owed, '>', i(0))], [
                eca.trace(f, b.text('[实验羁绊] 直招武将尚未入队，剩余名额保留至下次备战。'))
            ]),
        ]),
    ])


def quote_faction(template):
    f = draft(template, 22, [('PLAYER', '执行玩家'), ('INTEGER', '报价模式')],
              '只锁定付费报价；人数平局按固定阵营顺序，同为最多但无候选则尝试下一并列阵营。')
    player = f.var('PLAYER', '执行玩家')
    mode = f.var('INTEGER', '报价模式')
    largest = f.var('INTEGER', '最多阵营人数')
    chosen = f.var('INTEGER', '限定阵营')
    upgrade = f.var('BOOLEAN', '满队升级模式')
    roster_counts = {n: f.var('INTEGER', tag + '队伍人数') for n, tag in FACTIONS.items()}
    selected = b.unit('FOR_EACH_SELECTED_UNIT')
    tally = f.pick(team(player), [f.branch([f.exists(selected)], [
        f.branch([f.cond('UNIT_HAS_TAG', selected, b.text('仆从伙伴'))], [
            f.branch([f.cond('UNIT_HAS_TAG', selected, b.text(tag))],
                     [f.set(roster_counts[n], b.n(100002, 'INT_PLUS_ONE', roster_counts[n]))])
            for n, tag in FACTIONS.items()
        ]),
    ])])
    return f.finish([
        f.set(chosen, i(0)),
        f.branch([f.integer_condition(mode, '>=', i(2)),
                  f.integer_condition(eca.kv(player, FACTION_USES, 'INTEGER'), '>', i(0))], [
            f.set(largest, i(0)), f.set(upgrade, eca.native.flag(False)),
            f.branch([f.integer_condition(mode, '==', i(3))], [f.set(upgrade, eca.native.flag(True))]),
            *(f.set(value, i(0)) for value in roster_counts.values()), tally,
            *(f.branch([f.integer_condition(value, '>', largest)], [f.set(largest, value)])
              for value in roster_counts.values()),
            *(f.branch([f.integer_condition(chosen, '==', i(0)), f.integer_condition(value, '>', i(0)),
                        f.integer_condition(value, '==', largest)], [
                f.branch([f.integer_condition(count(exp(100011, 19, player, i(n), upgrade)), '>', i(0))],
                         [f.set(chosen, i(n))]),
            ]) for n, value in roster_counts.items()),
        ]),
        f.ret('INTEGER', chosen),
    ])


def hook_faction_quote(offer, confirm):
    opening = market.builder(offer)
    draw, = [n for n in b.walk(offer['action']) if n.get('element_id') == 2101241001000111]
    original, = [n for n in draw['args_list'][1]['args_list'] if n.get('element_id') == 2101241001000110]
    role = b.n(100025, 'GET_CUS_EVENT_PARAM', b.lit(100240, '执行玩家'))
    mode = player_integer(role, '首将招募_报价状态')
    draw['args_list'][1]['args_list'].insert(0, opening.setkv(role, QUOTE_FACTION, exp(100002, 22, role, mode)))
    candidate, = [n for n in b.walk(original) if n.get('element_id') == 2101241001000074]
    kind = market.local('UNIT_NAME', '招募_正在检查武将')
    candidate['args_list'][0]['args_list'].append(matches_faction(opening, eca.kv(role, QUOTE_FACTION, 'INTEGER'), kind))
    committed, = [n for n in b.walk(confirm['action']) if n.get('element_id') == 2101241001000228]
    e = market.builder(confirm)
    actor = b.n(100025, 'TRIGGER_PLAYER')
    used = eca.kv(actor, FACTION_USES, 'INTEGER')
    paid = market.local('INTEGER', '招募_确认模式')
    committed['args_list'][1]['args_list'][:0] = [
        e.branch([e.integer_condition(paid, '>=', i(2)),
                  e.integer_condition(eca.kv(actor, QUOTE_FACTION, 'INTEGER'), '>', i(0)),
                  e.integer_condition(used, '>', i(0))], [
            e.setkv(actor, FACTION_USES, b.n(100002, 'MATH_OPERATION', used, b.lit(100016, '-'), i(1))),
        ]),
        e.setkv(actor, QUOTE_FACTION, i(0)),
    ]


def hook_free_first_offer(offer):
    e = market.builder(offer)
    e.serial += 1000
    draw = actions(node(offer['action'], 2101241001000111))
    native = node(draw, 2101241001000110)
    table = node(native, 2101241001000107)['args_list'][0]
    if native['action_type'] != 'FOR_INT_DO_ACTION_NEW' or '首将招募_待选武将表' not in str(table):
        raise ValueError('Native first-recruit offer destination changed')
    data, lengths, order = offer['var_data']
    remaining_name, picked_name = '首将候选剩余人数', '首将抽中候选行'
    for name in (remaining_name, picked_name):
        data['INTEGER'][name] = 0
        lengths[name] = 0
        order.append(name)
    remaining, picked = (market.local('INTEGER', name) for name in (remaining_name, picked_name))
    pool = market.local('TABLE', '招募_有效候选')
    slot = market.local('INTEGER', 'i')
    role = b.n(100025, 'GET_CUS_EVENT_PARAM', b.lit(100240, '执行玩家'))
    field = b.text('单位类型')
    picked_unit = nd_unit(pool, picked)
    scan = e.action('FOR_INT_DO_ACTION_NEW', slot, i(1), i(3), b.n(100022, 1,
        e.branch([e.integer_condition(remaining, '>', i(0))], [
            market.set_local(e, picked, b.n(100002, 'RANDOM_INT', i(1), remaining)),
            e.action('SET_TABLE_VALUE_ND', table, slot, field, picked_unit),
            eca.trace(e, eca.native.join(b.text('[首将报价] 抽中：'), b.n(100003, 'GET_UNIT_NAME_BY_TYPE', picked_unit))),
            e.action('SET_TABLE_VALUE_ND', pool, picked, field, nd_unit(pool, remaining)),
            market.set_local(e, remaining, b.n(100002, 'MATH_OPERATION', remaining, b.lit(100016, '-'), i(1))),
        ], [e.action('BREAK_LOOP')]),
    ))
    scan.update(op_arg=[None], op_arg_enable=[False])
    opening = [
        market.set_local(e, pool, exp(100011, 19, role, i(0), eca.native.flag(False))),
        market.set_local(e, remaining, count(pool)),
        scan,
    ]
    draw[draw.index(native)] = e.branch([
        e.integer_condition(player_integer(role, '首将招募_报价状态'), '==', i(1)),
    ], opening, [native])


FUNCTIONS = {19: roster_candidates, 20: purchase_allowed, 21: grant_pending, 22: quote_faction}
