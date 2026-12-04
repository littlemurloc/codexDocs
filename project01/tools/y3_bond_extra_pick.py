"""Keep the original paid recruitment offer for one additional free choice."""

import y3_bond_legacy_pilot as market
import y3_bond_recruitment as recruit
import y3_bond_wave_skip as anchors


eca, b, i = market.eca, market.b, market.i
CARDS = {24: '礼贤再邀'}
NAME = '30_保留原招募报价供免费加选'
PENDING = '实验羁绊_待额外招募一次'
ACTIVE = '实验羁绊_额外招募报价生效'
KEYS = (PENDING, ACTIVE)


def indexed(kind, field, player, lhs=False):
    typ, sub = {'TABLE': (100011, 'VARIABLE'), 'FLOAT': (100000, 2), 'UNIT_NAME': (100116, 2),
                'UI_COMP': (100070, 'VARIABLE'), 'UI_PREFAB_INSTANCE': (1001558, 'VARIABLE')}[kind]
    return b.n(100028 if lhs else typ, 1 if lhs else sub,
               eca.native.tp([kind, field]), recruit.expr(100002, recruit.INDEX, player))


def keep_offer(template):
    f = eca.DraftFunction(template, 30, [('PLAYER', '执行玩家'), ('INTEGER', '报价模式'),
                                        ('UNIT_NAME', '已选武将')],
                          '只有原付费报价成功后才调用。保留原候选及槽号，剩余合法候选可以加选一次。',
                          name=NAME)
    player = f.var('PLAYER', '执行玩家')
    mode = f.var('INTEGER', '报价模式')
    chosen = f.var('UNIT_NAME', '已选武将')
    kept = f.var('BOOLEAN', '保留加选界面')
    slot = f.var('INTEGER', '原报价槽号')
    ui_slot = f.var('INTEGER', '面板候选槽号')
    table = indexed('TABLE', '首将招募_待选武将表', player)
    panel = indexed('UI_PREFAB_INSTANCE', '首将招募_当前弹窗', player)
    none = b.n(100116, 'NONE_UNIT_KEY')
    listed = recruit.nd_unit(table, slot)
    current = b.n(100070, 'FOR_EACH_UI_COMP')
    free = recruit.expr(100002, 'a59bedc194a011f1aa6ec596ba0dbd93', recruit.team(player))
    can_fit = f.cond('OR', f.integer_condition(mode, '==', i(3)),
                     f.integer_condition(free, '>', i(0)))
    belongs = recruit.expr(100001, recruit.IS_IN_TEAM, player, listed)
    eligible = f.cond('OR',
        f.cond('AND', f.integer_condition(mode, '==', i(2)), f.no(belongs)),
        f.cond('AND', f.integer_condition(mode, '==', i(3)), f.yes(belongs)))
    prune = f.action('FOR_INT_DO_ACTION_NEW', slot, i(1), recruit.count(table), b.n(100022, 1,
        f.branch([f.compare(listed, '!=', none, 'UNIT_CLASS_COMPARE')], [
            f.branch([f.compare(listed, '!=', chosen, 'UNIT_CLASS_COMPARE'), eligible],
                     [f.set(kept, eca.native.flag(True))], [
                         f.action('SET_TABLE_VALUE_ND', table, slot, b.text('单位类型'), none),
                     ]),
        ]),
    ))
    prune.update(op_arg=[None], op_arg_enable=[False])

    def child(path):
        return b.n(100070, 'GET_UI_PREFAB_CHILD_BY_PATH', panel, b.text(path))

    hide_removed = f.action('ITER_UI_COMP_DO', player, child('伙伴选择面板.人物选择'), b.n(100022, 1,
        f.set(ui_slot, b.n(100002, 'INT_PLUS_ONE', ui_slot)),
        f.branch([f.integer_condition(ui_slot, '<=', recruit.count(table))], [
            f.branch([f.compare(recruit.nd_unit(table, ui_slot), '==', none, 'UNIT_CLASS_COMPARE')],
                     [f.action('SET_UI_COMP_VISIBLE', player, eca.native.flag(False), current)]),
        ]),
    ))
    return f.finish([
        f.set(kept, eca.native.flag(False)),
        f.branch([f.integer_condition(mode, '>=', i(2)),
                  f.integer_condition(eca.kv(player, PENDING, 'INTEGER'), '==', i(1)),
                  f.integer_condition(eca.kv(player, ACTIVE, 'INTEGER'), '==', i(0)),
                  f.exists(panel), can_fit], [
            prune,
            f.branch([f.yes(kept)], [
                f.setkv(player, ACTIVE, i(1)), f.setkv(player, PENDING, i(0)),
                f.action('SET_VARIABLE', indexed('FLOAT', '首将招募_报价徽章', player, True), b.f(0)),
                f.action('SET_VARIABLE', indexed('UNIT_NAME', '局内-3选1仆从召唤选择', player, True), none),
                f.set(ui_slot, i(0)), hide_removed,
                f.action('SET_UI_COMP_VISIBLE', player, eca.native.flag(False), child('伙伴选择面板.刷新bt')),
                f.action('SET_UI_COMP_VISIBLE', player, eca.native.flag(False), indexed('UI_COMP', '选择框-控件', player)),
                f.action('SET_UI_COMP_ENABLE', player, child('伙伴选择面板.确定bt'), eca.native.flag(False)),
                f.action('SET_UI_COMP_TEXT', player, child('伙伴选择面板.标题'), b.text('羁绊额外选择 · 免费')),
            ]),
        ]),
        f.ret('BOOLEAN', kept),
    ])


def hook_recruitment(doc):
    confirm = doc['sub_trigger']['1124561669']
    e = market.builder(confirm)
    e.serial += 3000
    player = b.n(100025, 'TRIGGER_PLAYER')
    active = eca.kv(player, ACTIVE, 'INTEGER')
    mode = market.local('INTEGER', '招募_确认模式')
    chosen = market.local('UNIT_NAME', '招募_所选武将')
    bonus_test = e.integer_condition(active, '==', i(0))
    saved_pick = indexed('UNIT_NAME', '局内-3选1仆从召唤选择', player)
    is_pick = lambda builder, unit: builder.compare(
        unit, '!=', b.n(100116, 'NONE_UNIT_KEY'), 'UNIT_CLASS_COMPARE')
    confirm['condition'].append(e.cond('OR', e.integer_condition(active, '==', i(0)), is_pick(e, saved_pick)))
    success = anchors.actions(anchors.node(confirm['action'], 2101241001000228))
    xp = anchors.actions(anchors.node(success, 2101241001000218), passed=False)
    if [n['element_id'] for n in xp] != [2101241001000216, 2101241001000217]:
        raise ValueError('Native paid recruitment XP changed')
    xp[:] = [e.branch([bonus_test], list(xp))]
    first = success.index(anchors.node(success, 2101241001000219))
    last = success.index(anchors.node(success, 2101241001000222))
    cleanup = success[first:last + 1]
    success[first:last + 1] = [
        e.branch([e.no(recruit.exp(100001, 30, player, mode, chosen))],
                 [*cleanup, e.setkv(player, ACTIVE, i(0))]),
    ]
    invalid = anchors.actions(anchors.node(confirm['action'], 2101241001000263), passed=False)
    invalid.insert(0, e.setkv(player, ACTIVE, i(0)))
    refresh = doc['sub_trigger']['128942859']
    er = market.builder(refresh)
    refresh['condition'].append(er.integer_condition(active, '==', i(0)))
    abort = doc['sub_trigger']['889680646']
    ea = market.builder(abort)
    close = anchors.actions(anchors.node(abort['action'], 2101241001000275))
    close.append(ea.setkv(player, ACTIVE, i(0)))
    select = doc['sub_trigger']['1258779396']
    es = market.builder(select)
    valid = anchors.actions(anchors.node(select['action'], 2101241001000194))
    btn = b.n(100070, 'GET_UI_PREFAB_CHILD_BY_PATH',
              indexed('UI_PREFAB_INSTANCE', '首将招募_当前弹窗', player), b.text('伙伴选择面板.确定bt'))
    valid.append(es.branch([es.integer_condition(active, '==', i(1)), is_pick(es, saved_pick)], [
        es.action('SET_UI_COMP_ENABLE', player, btn, eca.native.flag(True)),
    ]))
