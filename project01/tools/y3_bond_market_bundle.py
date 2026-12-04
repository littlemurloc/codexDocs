"""Bind card 29 to the original offer, without rerolling or recharging."""

from copy import deepcopy

import y3_bond_legacy_pilot as market
import y3_bond_recruitment as recruit
import y3_bond_wave_skip as anchors


eca, b, i = market.eca, market.b, market.i
CARDS = {29: '一举三得'}
NAMES = {31: '31_检查原报价和军略背包', 32: '32_记录并补发同报价军略',
         33: '33_检查原报价赠送单牌'}
SNAPSHOT = '实验羁绊_军略原报价快照'
WAVE = '实验羁绊_军略原报价波次'
GIFTS = '实验羁绊_剩余同报价赠送'
COMMITTED = '实验羁绊_三得已登记'
FREE_ROW = '实验羁绊_本次免退款牌号'
KEYS = (WAVE, COMMITTED, FREE_ROW)
ABILITY = 134286029
GRANT = '967f711e840a11f19023819965134a73'
AT_CAP = '0b75d179b5c711f1a7d63343501ca841'
OVERFLOW = '新版军略超出展示栏'


def build(template, n, params, comment):
    return eca.DraftFunction(template, n, params, comment, name=NAMES[n])


def pool(player):
    return b.n(100011, 'VARIABLE', eca.native.tp(['TABLE', '军令卡牌base-表']),
               recruit.expr(100002, recruit.INDEX, player))


def at_display_cap(player):
    limit = recruit.player_integer(player, '玩家卡牌背包格子上限')
    return recruit.expr(100001, AT_CAP, player, limit)


def table_scan(f, table, actions):
    loop = f.action('TRAVERSE_TABLE_NEW', table, b.n(100022, 1, *actions))
    loop.update(op_arg=[eca.native.flag(True)], op_arg_enable=[True])
    return loop


def is_bundle(f, ability, op='=='):
    return f.compare(ability, op, b.lit(100039, ABILITY), 'ABILITY_COMPARE')


def gift_allowed(template):
    f = build(template, 33, [('PLAYER', '执行玩家'), ('INTEGER', '赠送牌编号'), ('ABILITY_NAME', '赠送技能')],
              '核对本局未获得的新版牌，不检查价格、不扣款、不递归登记组合牌。')
    player = f.var('PLAYER', '执行玩家')
    key = f.var('INTEGER', '赠送牌编号')
    ability = f.var('ABILITY_NAME', '赠送技能')
    ok = f.var('BOOLEAN', '可赠送')
    base = pool(player)
    row_ability = eca.native.get(base, key, '技能类型', 'ABILITY_NAME')
    return f.finish([
        f.set(ok, eca.native.flag(False)),
        f.branch([f.cond('TABLE_HAS_KEY', base, key), is_bundle(f, ability, '!=')], [
            f.branch([f.compare(ability, '==', row_ability, 'ABILITY_COMPARE'),
                      f.compare(eca.native.get(base, key, '升级机制'), '==', b.text(market.PILOT_KIND),
                                'STRING_COMPARE'),
                      f.yes(eca.native.get(base, key, '是否解锁', 'BOOLEAN')),
                      f.no(eca.native.get(base, key, '是否已抽取', 'BOOLEAN')),
                      f.yes(recruit.exp(100001, 20, player, ability))], [
                f.branch([f.cond('OR', f.cond('AND',
                    *(f.compare(ability, '!=', b.lit(100039, 134286000 + n), 'ABILITY_COMPARE')
                      for n in (23, 35, 36))), f.exists(recruit.exp(100006, 15, player, eca.native.flag(False))))],
                    [f.set(ok, eca.native.flag(True))]),
            ]),
        ]),
        f.ret('BOOLEAN', ok),
    ])


def purchase_allowed(template):
    f = build(template, 31, [('PLAYER', '执行玩家'), ('ABILITY_NAME', '所选军略')],
              '背包展示格不限制持有；组合牌的两张赠牌仍须来自同一报价且均可领取。')
    player = f.var('PLAYER', '执行玩家')
    chosen = f.var('ABILITY_NAME', '所选军略')
    ok = f.var('BOOLEAN', '报价校验通过')
    seen = f.var('BOOLEAN', '候选中包含所选牌')
    n = f.var('INTEGER', '可赠送的牌数')
    gift = f.var('ABILITY_NAME', '报价技能')
    key = f.var('INTEGER', '报价编号')
    row = b.n(100002, 'ITER_TABLE_KEY_INT')
    offer = eca.kv(player, SNAPSHOT, 'TABLE')
    scan = table_scan(f, offer, [
        f.set(gift, eca.native.get(offer, row, '技能类型', 'ABILITY_NAME')),
        f.set(key, eca.table_int(offer, row, '技能编号')),
        f.branch([f.compare(gift, '==', chosen, 'ABILITY_COMPARE')], [f.set(seen, eca.native.flag(True))], [
            f.branch([f.yes(recruit.exp(100001, 33, player, key, gift))],
                     [f.set(n, b.n(100002, 'INT_PLUS_ONE', n))]),
        ]),
    ])
    return f.finish([
        f.set(ok, eca.native.flag(False)), f.set(seen, eca.native.flag(False)), f.set(n, i(0)),
        f.branch([*eca.market_open(f), f.cond('HAS_KV_ANY', player, b.text(SNAPSHOT)),
                  f.integer_condition(eca.kv(player, WAVE, 'INTEGER'), '==', eca.wave_number())], [
            f.branch([is_bundle(f, chosen)], [
                f.branch([f.integer_condition(recruit.count(offer), '==', i(3))], [
                    scan,
                    f.branch([f.yes(seen), f.integer_condition(n, '==', i(2))], [f.set(ok, eca.native.flag(True))]),
                ]),
            ], [
                table_scan(f, offer, [
                    f.branch([f.compare(eca.native.get(offer, row, '技能类型', 'ABILITY_NAME'),
                                        '==', chosen, 'ABILITY_COMPARE')], [
                        f.set(ok, eca.native.flag(True)),
                    ]),
                ]),
            ]),
        ]),
        f.ret('BOOLEAN', ok),
    ])


def grant_bundle(template):
    f = build(template, 32, [('PLAYER', '执行玩家'), ('BOOLEAN', '从购买完成登记')],
              '在原购买成功后保存快照中的两张赠牌；按原授卡入口免费发放，暂不能领取的保留。')
    player = f.var('PLAYER', '执行玩家')
    from_purchase = f.var('BOOLEAN', '从购买完成登记')
    base = pool(player)
    offer = eca.kv(player, SNAPSHOT, 'TABLE')
    pending = f.var('TABLE', '待赠送快照')
    row = b.n(100002, 'ITER_TABLE_KEY_INT')
    gift = f.var('ABILITY_NAME', '当前赠送技能')
    key = f.var('INTEGER', '当前赠送编号')
    prioritize = f.var('INTEGER', '发牌轮次')
    claimed = eca.native.get(base, key, '是否已抽取', 'BOOLEAN')
    here = eca.kv(player, COMMITTED, 'INTEGER')
    key_29 = i(29)
    capture = [
        f.setkv(player, GIFTS, b.n(100011, 'GET_COPY_OF_TABLE', offer)),
        f.setkv(player, COMMITTED, i(1)),
    ]
    pending_row = eca.table_int(pending, row, '技能编号')
    remove = f.action('SET_TABLE_VALUE_ND', pending, row, b.text('技能编号'), i(0))
    grant = f.branch([f.yes(claimed)], [deepcopy(remove)], [
        f.branch([f.yes(recruit.exp(100001, 33, player, key, gift))], [
            f.setkv(player, FREE_ROW, key),
            eca.call(f, GRANT, player, gift),
            f.setkv(player, FREE_ROW, i(0)),
            f.branch([f.yes(claimed)], [remove]),
        ]),
    ])
    # Faction-specific direct recruit gifts precede the unrestricted two-hero gift.
    order = f.cond('OR',
        f.cond('AND', f.integer_condition(prioritize, '==', i(1)), f.integer_condition(key, '!=', i(30))),
        f.cond('AND', f.integer_condition(prioritize, '==', i(2)), f.integer_condition(key, '==', i(30))))
    rounds = f.action('FOR_INT_DO_ACTION_NEW', prioritize, i(1), i(2), b.n(100022, 1,
        table_scan(f, pending, [
            f.set(key, pending_row),
            f.branch([f.integer_condition(key, '>', i(0)), f.integer_condition(key, '!=', key_29),
                      f.cond('TABLE_HAS_KEY', base, key), order], [
                f.set(gift, eca.native.get(pending, row, '技能类型', 'ABILITY_NAME')),
                grant,
            ]),
        ]),
    ))
    rounds.update(op_arg=[None], op_arg_enable=[False])
    # The same removal action is present in success and already-owned paths.
    for child in b.walk(grant):
        if child is not remove and child.get('element_id') == remove['element_id']:
            child['element_id'] = f.id()
    return f.finish([
        f.branch(eca.market_open(f), [
            f.branch([f.yes(from_purchase), f.integer_condition(here, '==', i(0)),
                      f.cond('HAS_KV_ANY', player, b.text(SNAPSHOT)),
                      f.integer_condition(eca.kv(player, WAVE, 'INTEGER'), '==', eca.wave_number()),
                      f.cond('TABLE_HAS_KEY', base, key_29)], [
                f.branch([f.yes(eca.native.get(base, key_29, '是否已抽取', 'BOOLEAN'))], capture),
            ]),
            f.branch([f.cond('HAS_KV_ANY', player, b.text(GIFTS))], [
                f.set(pending, eca.kv(player, GIFTS, 'TABLE')), rounds,
            ]),
        ]),
    ])


def hook_market(payload):
    universe = payload[eca.UNIVERSE]
    listing = universe['sub_trigger']['1029231331']
    editor = market.builder(listing)
    draw = anchors.node(listing['action'], 1029231331000059)
    player = b.n(100025, 'GET_CUS_EVENT_PARAM', b.lit(100240, '执行玩家'))
    at = listing['action'].index(draw)
    listing['action'].insert(at, eca.call(editor, eca.function_id(32), player, eca.native.flag(False)))
    offer = market.local('TABLE', '过滤后的军略表')
    listing['action'][at + 2:at + 2] = [
        editor.setkv(player, SNAPSHOT, b.n(100011, 'GET_COPY_OF_TABLE', offer)),
        editor.setkv(player, WAVE, eca.wave_number()),
    ]
    buy = universe['sub_trigger']['520528613']
    paid = anchors.node(buy['action'], 520528613000017)
    path = anchors.actions(anchors.node(buy['action'], 520528613000051), passed=False)
    actor, selected = paid['args_list'][0]['args_list']
    ed = market.builder(buy)
    path.insert(path.index(paid) + 1, ed.branch([is_bundle(ed, selected)], [
        eca.call(ed, eca.function_id(32), actor, eca.native.flag(True)),
    ]))
    switch = anchors.node(buy['action'], 520528613000051)
    paid_body = anchors.actions(buy['action'][0])
    if switch['action_type'] != 'IF_THEN_ELSE' or not any(a is switch for a in paid_body):
        raise ValueError('Native purchase capacity branch changed')
    index = paid_body.index(switch)
    paid_body[index:index + 1] = path

    check = payload[market.PURCHASE_CHECK]
    ed = market.builder(check)
    ed.serial += 3600
    compare = anchors.node(check['action'], 2138960617000014)['args_list'][1]['args_list'][0]['args_list'][0]
    ability = market.local('ABILITY_NAME', '指定军略卡牌')
    who = market.local('PLAYER', '指定玩家')
    compare['args_list'].append(ed.yes(recruit.exp(100001, 31, who, ability)))

    grant = payload[market.GRANT]
    ed = market.builder(grant)
    ed.serial += 3600
    who = market.local('PLAYER', '执行玩家')
    for parent in b.walk(grant['action']):
        if parent.get('arg_type') != 100022:
            continue
        refund = next((a for a in parent['args_list'] if a.get('action_type') == 'CALL_TRIGGER_FUNC'
                       and a['args_list'][0]['sub_type'] == eca.MONEY_FID), None)
        if refund:
            index = parent['args_list'].index(refund)
            parent['args_list'][index] = ed.branch([
                ed.integer_condition(eca.kv(who, FREE_ROW, 'INTEGER'), '!=', b.n(100002, 'ITER_TABLE_KEY_INT'))
            ], [refund])
            break
    else:
        raise ValueError('Native failed-grant refund not found')


def hook_overflow_grant(grant):
    e = market.builder(grant)
    e.serial += 4600
    data, lengths, order = grant['var_data']
    data['BOOLEAN'][OVERFLOW] = False
    lengths[OVERFLOW] = 0
    order.append(OVERFLOW)
    overflow = market.local('BOOLEAN', OVERFLOW)
    who = market.local('PLAYER', '执行玩家')
    kind = market.local('STRING', '升级机制')
    locating = grant['action'][0]['args_list'][1]['args_list']
    locating.insert(0, market.set_local(e, overflow, eca.native.flag(False)))
    show = anchors.node(locating, 454042342999583)
    owned = anchors.node(locating, 454042342000640)
    ordinary, = [n['args_list'] for n in b.walk(locating) if n.get('arg_type') == 100022
                 and any(child is show for child in n['args_list'])]
    show_false = e.action('SET_TABLE_VALUE_ND', *show['args_list'][:3], eca.native.flag(False))
    hold = e.action('SET_TABLE_VALUE_ND', *owned['args_list'])
    ability = market.local('ABILITY_NAME', '处理技能类型')
    name = b.n(100003, 'GET_ABILITY_CONF_STR_ATTR', ability, b.text('name'))
    ordinary[:] = [e.branch([
        e.compare(kind, '==', b.text(market.PILOT_KIND), 'STRING_COMPARE'),
        e.yes(at_display_cap(who)),
    ], [hold, show_false, market.set_local(e, overflow, eca.native.flag(True)),
        eca.trace(e, eca.native.join(b.text('[实验羁绊] 已获卡，未占展示格：'), name))], list(ordinary))]
    success = anchors.node(grant['action'][1], 454042342980022)
    exists, = success['args_list'][0]['args_list']
    success['args_list'][0]['args_list'] = [e.cond('OR', exists, e.yes(overflow))]


FUNCTIONS = {31: purchase_allowed, 32: grant_bundle, 33: gift_allowed}
