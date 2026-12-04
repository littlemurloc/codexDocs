"""Assemble a working draft; refuse delivery until every sheet card is connected."""

from copy import deepcopy
from pathlib import Path

import y3_bond_fixed_damage_stage as fixed
import y3_bond_battle_open as battle_open
import y3_bond_extra_pick as extra_pick
import y3_bond_market_bundle as bundle
import y3_bond_opening_buffs as opening_buffs
import y3_bond_damage_guards as guards
import y3_bond_feedback as feedback
import y3_bond_feedback_ui as feedback_ui
import y3_bond_combat_trace as combat_trace
import y3_bond_runtime_polish as polish
import y3_bond_layout_polish as layout
import y3_bond_recruitment as recruit
import y3_bond_wave_skip as skip


market, eca, b, i = fixed.market, fixed.eca, fixed.b, fixed.i
STAGE = market.STAGE.parent / 'combined-market-stage'
EXTRA_CARDS = {
    12: '逐波砺锋', 13: '十阵扬威', 14: '快胜有赏', 15: '挫敌锐气', 16: '险中求赏',
    17: '阵前折让', 21: '木材对赌', 22: '预支木材', 23: '临阵受教', 25: '议价', 26: '招贤有道',
    28: '作者之力', 35: '铁骨', 36: '独胆锐锋', 37: '背水一战', 38: '锋运',
    **recruit.CARDS,
    **skip.CARD,
    **battle_open.CARDS,
    **extra_pick.CARDS,
    **bundle.CARDS,
    **opening_buffs.CARDS,
    **guards.CARDS,
}
CARDS = fixed.ABILITY_IDS | eca.PILOT_ABILITIES | {key: 134286000 + key for key in EXTRA_CARDS}
REWARD_PATH = 'global_trigger/function/new/功能执行/处理波次货币奖励.json'
RECRUIT_PATH = 'global_trigger/trigger/关卡初始化内容/universe04.json'
PHASE_PATH = 'global_trigger/trigger/关卡初始化内容/universe01.json'
HERO_SETUP_PATH = 'global_trigger/function/new/功能执行/单位赋值和技能.json'
KEYS = {12: '实验羁绊_逐波增伤起始', 14: '实验羁绊_快胜目标波', 15: '实验羁绊_敌方减血波',
        16: '实验羁绊_敌方增血波', 17: '实验羁绊_备战半价', 22: '实验羁绊_木材预支波',
        25: '实验羁绊_羁绊折扣', 26: '实验羁绊_招募折扣', 38: '实验羁绊_锋运数值'}
HERO_FOCUS = '实验羁绊_独胆英雄单位类型'
HERO_HEALTH = '实验羁绊_铁骨英雄单位类型'
HERO_HEALTH_APPLIED = '实验羁绊_铁骨加成已应用'
HP_WAVE = '实验羁绊_生命修正波次'
HP_DELTA = '实验羁绊_生命修正贡献'
AWARD_NAME = '11_记录羁绊效果与即时结算'
FACTOR_NAME = '12_返回英雄伤害乘数'
PRICE_NAME = '13_返回羁绊牌实际金币价格'
RECRUIT_PRICE_NAME = '14_返回英雄招募折后徽章'
SELECT_HERO_NAME = '15_返回可选上阵英雄'
ENEMY_HP_NAME = '16_应用本波敌方生命倍率'
HERO_HP_NAME = '17_恢复铁骨英雄生命加成'
PREPARE_HP_NAME = '18_开战时应用敌方生命牌'
PLAYER_INDEX = '9384d061198e11ef967be8c829c05699'
TYPE_ID = '547bb2c286b311efb75257af31f12607'
HERO_TARGET_CARDS = (23, 35, 36)


def all_sheet_ids():
    return {int(r[0]) for r in market.read(fixed.CATALOG)['table_data']['data'][2:]}


def require_complete():
    missing = all_sheet_ids() - CARDS.keys()
    extra = CARDS.keys() - all_sheet_ids()
    if missing or extra:
        raise ValueError(f'Full-pack delivery denied; unconnected IDs {sorted(missing)}; unknown IDs {sorted(extra)}')


def fnpath(name):
    return f'{eca.FOLDER}/{name}.json'


def expr(arg, fn, *args):
    return b.n(arg, eca.function_id(fn), *args, call_rt_index=0, op_arg=[], op_arg_enable=[])


def player_int(player, key):
    return b.n(100002, 'GET_INTEGER_KV', player, b.text(key))


def hero_type_id(unit):
    key = b.n(100116, 'GET_UNIT_KEY_OF_UNIT', unit)
    return b.n(100002, TYPE_ID, call_rt_index=0,
               op_arg=[key, *([None] * 7)], op_arg_enable=[True, *([False] * 7)])


def matches_hero(f, unit, owner, key):
    return f.integer_condition(hero_type_id(unit), '==', player_int(owner, key))


def held(f, pool, card, yes, no=()):
    row = i(card)
    return f.branch([f.cond('TABLE_HAS_KEY', pool, row)], [
        f.branch([f.yes(eca.native.get(pool, row, '是否已抽取', 'BOOLEAN'))], yes, no)
    ], no)


def award_function(template):
    f = eca.DraftFunction(template, 11, [('PLAYER', '获卡玩家'), ('INTEGER', '新版卡牌编号')],
                          '只在授卡成功后调用；用当前波号记录条件型效果，单次货币效果不随重试重放。', name=AWARD_NAME)
    player = f.var('PLAYER', '获卡玩家')
    card = f.var('INTEGER', '新版卡牌编号')
    hero = f.var('UNIT_ENTITY', '羁绊英雄目标')
    wave = eca.wave_number()
    wood = b.lit(100037, eca.RESOURCES[19])

    def key_set(key, value):
        return f.setkv(player, KEYS[key], value)

    def roll():
        return b.n(100002, 'RANDOM_INT', i(1), i(2))

    def equal(key):
        return f.integer_condition(card, '==', i(key))

    gain = lambda amount: eca.call(f, eca.MONEY_FID, player, wood, amount, optional=1)
    clear = gain(b.f(0))
    clear['args_list'][0].update(op_arg=[eca.native.flag(True)], op_arg_enable=[True])
    return f.finish([
        f.branch([equal(12)], [key_set(12, wave)]),
        f.branch([equal(14)], [key_set(14, b.n(100002, 'INT_PLUS_ONE', wave))]),
        *(f.branch([equal(key)], [key_set(key, b.n(100002, 'INT_PLUS_ONE', wave))]) for key in (15, 16)),
        f.branch([equal(17)], [key_set(17, i(1))]),
        f.branch([equal(18)], [f.setkv(player, skip.ARMED, b.n(100002, 'INT_PLUS_ONE', wave))]),
        f.branch([equal(21)], [
            f.branch([f.integer_condition(roll(), '==', i(1))],
                     [gain(b.n(100000, 'GET_ROLE_RES', player, wood))], [clear])
        ]),
        f.branch([equal(22)], [key_set(22, wave), gain(b.f(500))]),
        f.branch([equal(25)], [key_set(25, i(1))]),
        f.branch([equal(26)], [key_set(26, i(1))]),
        f.branch([equal(24)], [f.setkv(player, extra_pick.PENDING, i(1))]),
        f.branch([equal(27)], [f.setkv(player, recruit.FACTION_USES, i(3))]),
        f.branch([equal(40)], [f.setkv(player, battle_open.KILL_BOUGHT, i(1))]),
        *(f.branch([equal(n)], [f.setkv(player, key, i(1))]) for n, key in opening_buffs.PURCHASED.items()),
        *(f.branch([equal(n)], [f.setkv(player, key, i(1))]) for n, key in guards.BOUGHT.items()),
        f.branch([equal(44)], [f.setkv(player, battle_open.HEAL_BOUGHT, i(1))]),
        f.branch([equal(46)], [f.setkv(player, battle_open.BOUGHT, i(1))]),
        f.branch([f.integer_condition(card, '>=', i(30)), f.integer_condition(card, '<=', i(34))], [
            f.setkv(player, recruit.PENDING_CARD, card),
            f.setkv(player, recruit.PENDING_COUNT, i(1)),
            f.branch([equal(30)], [f.setkv(player, recruit.PENDING_COUNT, i(2))]),
            eca.call(f, eca.function_id(21), player),
        ]),
        f.branch([f.cond('OR', *(equal(n) for n in HERO_TARGET_CARDS))], [
            f.set(hero, expr(100006, 15, player, eca.native.flag(True))),
            f.branch([f.exists(hero)], [
                f.branch([equal(23)], [f.action('ADD_UNIT_LEVEL', hero, i(1))]),
                f.branch([equal(35)], [f.setkv(player, HERO_HEALTH, hero_type_id(hero)),
                                       eca.call(f, eca.function_id(17), hero)]),
                f.branch([equal(36)], [f.setkv(player, HERO_FOCUS, hero_type_id(hero))]),
            ]),
        ]),
        f.branch([equal(38)], [
            f.branch([f.integer_condition(roll(), '==', i(1))], [key_set(38, i(10))], [key_set(38, i(-5))])
        ]),
    ])


def on_damage(f, source, player, pool, amount):
    ten = f.var('BOOLEAN', '持有第11波起增伤')
    wave_bonus = expr(100000, 3, eca.wave_number(), player_int(player, KEYS[12]), ten)
    random = b.n(100000, 'I2F', player_int(player, KEYS[38]))

    def add(value):
        return f.set(amount, b.math(amount, '+', value))

    return [
        f.set(ten, eca.native.flag(False)),
        held(f, pool, 13, [f.set(ten, eca.native.flag(True))]),
        add(b.math(wave_bonus, '*', b.f(100))),
        add(random),
        held(f, pool, 46, [
            f.branch([f.cond('UNIT_HAS_TAG', source, b.text('仆从伙伴'))],
                [add(expr(100000, 26, player))], [
                    f.branch([f.cond('HAS_KV_ANY', source, b.text('所属英雄'))], [
                        f.branch([f.exists(b.ukv(source, '所属英雄'))], [add(expr(100000, 26, player))]),
                    ]),
                ]),
        ]),
        f.branch([f.cond('UNIT_HAS_TAG', source, b.text('仆从伙伴'))], [
            held(f, pool, 37, [add(b.f(10))]),
            held(f, pool, 36, [f.branch([f.cond('HAS_KV_ANY', player, b.text(HERO_FOCUS))], [
                f.branch([matches_hero(f, source, player, HERO_FOCUS)], [add(b.f(20))])
            ])])
        ]),
    ]


def hero_multiplier(template):
    f = eca.DraftFunction(template, 12, [('UNIT_ENTITY', '结算单位'), ('BOOLEAN', '按受伤结算')],
                          '只影响我方英雄：输出卡28、承伤卡37。返回乘数，非适用单位为1。', name=FACTOR_NAME)
    u = f.var('UNIT_ENTITY', '结算单位')
    received = f.var('BOOLEAN', '按受伤结算')
    who = f.var('PLAYER', '所属玩家')
    index = f.var('INTEGER', '队伍索引')
    pool = f.var('TABLE', '玩家军略表')
    result = f.var('FLOAT', '英雄伤害乘数')
    players = b.n(100027, 14, eca.native.tp(['PLAYER_GROUP', 'playerList']))
    active = b.n(100001, 'GET_BOOLEAN_KV', who, b.text(fixed.READY))
    group_pool = b.n(100011, 'VARIABLE', eca.native.tp(['TABLE', '军令卡牌base-表']), index)
    return f.finish([
        f.set(result, b.f(1)),
        f.branch([f.exists(u)], [
            f.branch([f.cond('UNIT_HAS_TAG', u, b.text('仆从伙伴'))], [
                f.set(who, b.player(u)),
                f.branch([f.cond('ROLE_IN_GROUP', who, players)], [
                    f.branch([f.cond('HAS_KV_ANY', who, b.text(fixed.READY)), f.yes(active)], [
                        f.set(index, b.n(100002, PLAYER_INDEX, who, call_rt_index=0, op_arg=[], op_arg_enable=[])),
                        f.branch([f.integer_condition(index, '>', i(0))], [
                            f.set(pool, group_pool),
                            f.branch([f.yes(received)], [held(f, pool, 37, [f.set(result, b.f(1.2))])],
                                     [held(f, pool, 28, [f.set(result, b.f(2))])])
                        ])
                    ])
                ])
            ])
        ]),
        f.ret('FLOAT', result),
    ])


def extend_damage(source):
    d = fixed.hook_damage(source)
    t = d['sub_trigger'][fixed.DAMAGE_CHILD]
    bonus, = [v for v in b.walk(t['action']) if v.get('sub_type') == fixed.BONUS_FID]
    src, = bonus['args_list']
    target = b.n(100006, 'DAMAGE_TARGET_UNIT')
    node, = [v for v in b.walk(t['action']) if v.get('element_id') == 1404961588000056]
    if '处理暴击爆伤前-伤害' not in str(node['args_list'][0]):
        raise ValueError('Expected the unique native pre-critical damage calculation')
    current = node['args_list'][1]
    outgoing = expr(100000, 12, src, eca.native.flag(False))
    incoming = expr(100000, 12, target, eca.native.flag(True))
    node['args_list'][1] = b.math(b.math(current, '*', outgoing), '*', incoming)
    return guards.hook_damage(d, fixed.DAMAGE_CHILD)


def extend_grants(payload):
    universe = payload[eca.UNIVERSE]
    e = market.builder(universe)
    e.serial += 2000
    player = b.n(100025, 'PICKED_PLAYER')
    init = universe['action'][0]['args_list'][1]['args_list']
    init.extend(e.setkv(player, key, i(0)) for key in KEYS.values())
    init.extend(e.setkv(player, key, i(0))
                for key in (HERO_FOCUS, HERO_HEALTH, skip.ARMED, *recruit.PLAYER_KEYS, *battle_open.PLAYER_KEYS,
                            *extra_pick.KEYS,
                            *bundle.KEYS,
                            *guards.BOUGHT.values(), *guards.WAVE.values(),
                            *opening_buffs.PURCHASED.values(), *opening_buffs.APPLIED.values()))
    grant = payload[market.GRANT]
    e = market.builder(grant)
    e.serial += 2000
    award = grant['action'][1]['args_list'][1]['args_list'][0]['args_list'][1]['args_list']
    row = market.local('INTEGER', 'index')
    who = market.local('PLAYER', '执行玩家')
    award.append(eca.call(e, eca.function_id(11), who, row))
    award.append(e.branch([
        e.cond('OR', *(e.integer_condition(row, '==', i(n)) for n in (12, 13, 28, 36, 37, 38, 46)))
    ], [e.setkv(who, fixed.READY, eca.native.flag(True))]))


def card_price(template):
    f = eca.DraftFunction(template, 13, [('PLAYER', '执行玩家'), ('INTEGER', '基础金币'),
                                        ('STRING', '卡牌分类')],
                          '仅实验羁绊叠乘折扣，最后统一取整；报价、确认和退款共用。', name=PRICE_NAME)
    player = f.var('PLAYER', '执行玩家')
    raw = f.var('INTEGER', '基础金币')
    kind = f.var('STRING', '卡牌分类')
    cost = f.var('FLOAT', '实际金币')

    def multiply(key, factor):
        return f.branch([f.integer_condition(player_int(player, KEYS[key]), '==', i(1))],
                        [f.set(cost, b.math(cost, '*', b.f(factor)))])

    return f.finish([
        f.set(cost, b.n(100000, 'I2F', raw)),
        f.branch([f.compare(kind, '==', b.text(market.PILOT_KIND), 'STRING_COMPARE')],
                 [multiply(17, 0.5), multiply(25, 0.9)]),
        f.ret('FLOAT', b.n(100000, 'ROUND_DEC', cost, i(0))),
    ])


def recruit_price(template):
    f = eca.DraftFunction(template, 14, [('PLAYER', '执行玩家'), ('FLOAT', '原招募报价')],
                          '只折减收费招募报价；保留免费与无报价哨兵。', name=RECRUIT_PRICE_NAME)
    player = f.var('PLAYER', '执行玩家')
    base = f.var('FLOAT', '原招募报价')
    return f.finish([
        f.branch([f.compare(base, '>', b.f(0)),
                  f.integer_condition(player_int(player, KEYS[26]), '==', i(1))],
                 [f.set(base, b.n(100000, 'ROUND_DEC', b.math(base, '*', b.f(0.9)), i(2)))]),
        f.ret('FLOAT', base),
    ])


def hook_recruit(source):
    d = deepcopy(source)
    offer = d['sub_trigger']['1124561667']
    node, = [n for n in b.walk(offer['action']) if n.get('element_id') == 2101241001000085]
    dest, original = node['args_list']
    if node['action_type'] != 'SET_VARIABLE' or dest['args_list'][0]['items'] != ['FLOAT', '需求额度', 'local']:
        raise ValueError('Paid hero quote changed')
    n = d['sub_trigger']['1124561669']
    saved, = [a for a in b.walk(n['action']) if a.get('element_id') == 2101241001000201]
    if '首将招募_报价徽章' not in str(saved['args_list'][1]):
        raise ValueError('Recruitment confirmation no longer uses the stored offer')
    role = b.n(100025, 'GET_CUS_EVENT_PARAM', b.lit(100240, '执行玩家'))
    node['args_list'][1] = expr(100000, 14, role, original)
    recruit.hook_faction_quote(offer, n)
    recruit.hook_free_first_offer(offer)
    extra_pick.hook_recruitment(d)
    return d


def select_hero(template):
    f = eca.DraftFunction(template, 15, [('PLAYER', '执行玩家'), ('BOOLEAN', '随机选择')],
                          '筛选上阵且存活的我方英雄；仅授卡时作等概率选择。', name=SELECT_HERO_NAME)
    player = f.var('PLAYER', '执行玩家')
    pick_random = f.var('BOOLEAN', '随机选择')
    target = f.var('UNIT_ENTITY', '抽中的英雄')
    count = f.var('INTEGER', '符合条件的英雄数')
    selected = b.unit('FOR_EACH_SELECTED_UNIT')
    rank = b.n(100002, 'GET_INTEGER_KV', selected, b.text('归属阵型编号'))
    group = b.n(100026, '6570be50be1a11f1916d7b0e2885c54e', player,
                eca.native.flag(False), b.text('所有队长'), call_rt_index=0, op_arg=[], op_arg_enable=[])
    chosen = f.branch([f.cond('UNIT_HAS_TAG', selected, b.text('仆从伙伴')), f.alive(selected),
                        f.no(b.n(100001, 'UNIT_HAS_TAG', selected, b.text('已死亡'))),
                        f.cond('HAS_KV_ANY', selected, b.text('归属阵型编号'))], [
        f.branch([f.integer_condition(rank, '>=', i(1)), f.integer_condition(rank, '<=', i(9))], [
            f.set(count, b.n(100002, 'INT_PLUS_ONE', count)),
            f.branch([f.yes(pick_random)], [
                f.branch([f.integer_condition(b.n(100002, 'RANDOM_INT', i(1), count), '==', i(1))],
                         [f.set(target, selected)])
            ], [f.set(target, selected)])
        ])
    ])
    return f.finish([
        f.set(target, b.n(100006, 'NONE_UNIT')), f.set(count, i(0)),
        f.pick(group, [f.branch([f.exists(selected)], [chosen])]),
        f.ret('UNIT_ENTITY', target),
    ])


def apply_enemy_hp(template):
    f = eca.DraftFunction(template, 16, [('UNIT_ENTITY', '本波敌人'), ('INTEGER', '生效波次'),
                                        ('FLOAT', '本波生命倍率')],
                          '同一单位同波只写一次生命贡献；复用到下一波时先撤去旧贡献。', name=ENEMY_HP_NAME)
    unit = f.var('UNIT_ENTITY', '本波敌人')
    wave = f.var('INTEGER', '生效波次')
    factor = f.var('FLOAT', '本波生命倍率')
    portion = f.var('FLOAT', '原生命占比')
    delta = f.var('FLOAT', '本波额外生命比例点')
    hp_key = b.lit(100042, 'hp_max')
    attr_ratio = b.lit(100300, 'ATTR_ALL_RATIO')
    current_hp = b.n(100000, 'GET_HP_CUR', unit)
    max_hp = b.attr(unit, 'hp_max')
    all_ratio = b.n(100000, 'GET_UNIT_ATTR', unit, b.lit(100301, 'ATTR_ALL_RATIO'), hp_key)
    old_delta = b.n(100000, 'GET_FLOAT_KV', unit, b.text(HP_DELTA))
    return f.finish([
        f.branch([f.exists(unit)], [
            f.branch([f.alive(unit), f.compare(max_hp, '>', b.f(0)),
                      f.integer_condition(player_int(unit, HP_WAVE), '!=', wave)], [
                f.set(portion, b.math(current_hp, '/', max_hp)),
                f.branch([f.cond('HAS_KV_ANY', unit, b.text(HP_DELTA))], [
                    f.action('ADD_ATTR', unit, attr_ratio, hp_key, b.math(b.f(0), '-', old_delta))]),
                f.set(delta, b.math(b.math(b.f(100), '+', all_ratio), '*', b.math(factor, '-', b.f(1)))),
                f.branch([f.compare(delta, '!=', b.f(0))],
                         [f.action('ADD_ATTR', unit, attr_ratio, hp_key, delta)]),
                f.setkv(unit, HP_DELTA, delta),
                f.setkv(unit, HP_WAVE, wave),
                f.action('ADD_CUR_HP', unit, b.math(b.math(max_hp, '*', portion), '-', current_hp)),
            ])
        ]),
    ])


def apply_hero_hp(template):
    f = eca.DraftFunction(template, 17, [('UNIT_ENTITY', '候选英雄')],
                          '只恢复原抽中的英雄，每个单位实例只应用一次。', name=HERO_HP_NAME)
    unit = f.var('UNIT_ENTITY', '候选英雄')
    owner = f.var('PLAYER', '所属玩家')
    portion = f.var('FLOAT', '原生命占比')
    hp_key = b.lit(100042, 'hp_max')
    ratio_mode = b.lit(100300, 'ATTR_ALL_RATIO')
    life = b.n(100000, 'GET_HP_CUR', unit)
    maximum = b.attr(unit, 'hp_max')
    ratio = b.n(100000, 'GET_UNIT_ATTR', unit, b.lit(100301, 'ATTR_ALL_RATIO'), hp_key)
    applied = b.n(100001, 'GET_BOOLEAN_KV', unit, b.text(HERO_HEALTH_APPLIED))
    return f.finish([
        f.branch([f.exists(unit)], [
            f.branch([f.alive(unit), f.cond('UNIT_HAS_TAG', unit, b.text('仆从伙伴')),
                      f.no(b.n(100001, 'UNIT_HAS_TAG', unit, b.text('已死亡'))),
                      f.no(applied), f.compare(maximum, '>', b.f(0))], [
                f.set(owner, b.player(unit)),
                f.branch([f.cond('HAS_KV_ANY', owner, b.text(HERO_HEALTH))], [
                    f.branch([matches_hero(f, unit, owner, HERO_HEALTH)], [
                        f.set(portion, b.math(life, '/', maximum)),
                        f.action('ADD_ATTR', unit, ratio_mode, hp_key,
                                 b.math(b.math(b.f(100), '+', ratio), '*', b.f(0.3))),
                        f.setkv(unit, HERO_HEALTH_APPLIED, eca.native.flag(True)),
                        f.action('ADD_CUR_HP', unit, b.math(b.math(maximum, '*', portion), '-', life)),
                    ]),
                ]),
            ]),
        ]),
    ])


def hook_hero_setup(source):
    d = deepcopy(source)
    if d['func_id'] != '316cb28f153211ef91e7e8c829c05699' or d['action'][-1]['element_id'] != 221950011739664:
        raise ValueError('Native hero setup has changed')
    e = market.builder(d)
    d['action'].append(eca.call(e, eca.function_id(17), market.local('UNIT_ENTITY', '被赋值的单位')))
    return d


def guard_hero_selection(payload):
    d = payload[market.PURCHASE_CHECK]
    e = market.builder(d)
    e.serial += 2200
    traverse, = [a for a in d['action'] if a['action_type'] == 'TRAVERSE_TABLE_NEW']
    compare = traverse['args_list'][1]['args_list'][0]['args_list'][0]['args_list']
    ability = market.local('ABILITY_NAME', '指定军略卡牌')
    player = market.local('PLAYER', '指定玩家')
    compare.append(e.cond('OR',
                          e.cond('AND', *(e.compare(ability, '!=', b.lit(100039, CARDS[n]), 'ABILITY_COMPARE')
                                          for n in HERO_TARGET_CARDS)),
                          e.exists(expr(100006, 15, player, eca.native.flag(False)))))
    compare.append(e.yes(expr(100001, 20, player, ability)))


def extend_prices(payload):
    def priced(player, base):
        table, row, field = base['args_list']
        if base['sub_type'] != 'GET_INTEGER_TABLE_VAR_ND' or field['args_list'] != ['价格']:
            raise ValueError('Expected original base price table expression')
        return expr(100000, 13, player, base, eca.native.get(table, row, '升级机制'))

    universe = payload[eca.UNIVERSE]
    render = universe['sub_trigger']['1029231331']['action'][2]['args_list'][1]['args_list']
    cost, = [n for n in b.walk(render) if n.get('action_type') == 'SET_UI_COMP_TEXT' and n.get('enable')
             and n['args_list'][1].get('args_list', [])[-1].get('args_list') == ['军略卡牌.cost.cost']]
    player, _, text = cost['args_list']
    base, = text['args_list']
    cost['args_list'][2] = b.n(100003, 'ANY_VAR_TO_STR', b.n(100002, 'F2I', priced(player, base)))

    affordable = payload[market.PURCHASE_CHECK]
    player = market.local('PLAYER', '指定玩家')
    values = affordable['var_data'][0]
    values['INTEGER'].pop('result')
    values.setdefault('FLOAT', {})['result'] = 0.0
    result = market.local('FLOAT', 'result')
    for n in b.walk(affordable['action']):
        if n.get('arg_type') == 100002 and n.get('sub_type') == 6 and n['args_list'][0].get('items') == ['INTEGER', 'result', 'local']:
            n.update(deepcopy(result))
        if (n.get('action_type') == 'SET_VARIABLE'
                and n['args_list'][0]['args_list'][0].get('items') == ['INTEGER', 'result', 'local']):
            n['args_list'][0]['args_list'][0]['items'][0] = 'FLOAT'
            n['args_list'][1] = priced(player, n['args_list'][1])

    grant = payload[market.GRANT]
    refund, = [n for n in b.walk(grant['action']) if n.get('sub_type') == eca.MONEY_FID]
    amount = refund['args_list'][2]
    if amount['sub_type'] != 'I2F':
        raise ValueError('Expected native failed-grant refund')
    refund['args_list'][2] = priced(refund['args_list'][0], amount['args_list'][0])


def extend_reward(source):
    d = deepcopy(source)
    e = market.builder(d)
    settle, = [n for n in b.walk(d['action'])
               if n.get('action_type') == 'PICK_PLAYER_DO_ACTION'
               and any(a.get('action_type') == 'ROLE_CHANGE_RES' for a in n['args_list'][1]['args_list'])]
    actions = settle['args_list'][1]['args_list']
    player = b.n(100025, 'PICKED_PLAYER')
    tier = market.local('STRING', '奖励档位')
    wave = eca.wave_number()
    # The same player-specific local is used by both the native grant and display nodes.
    fields = ('金币奖励', '木头奖励', '徽章奖励')
    flags = ('羁绊快档有效', '羁绊快档加成', '羁绊禁发木材', '羁绊双倍奖励')
    values, lengths, order = d['var_data']
    for flag in flags:
        values.setdefault('BOOLEAN', {})[flag] = False
        lengths[flag] = 0
        order.append(flag)
    fast, plus, suppressed, doubled = (market.local('BOOLEAN', flag) for flag in flags)
    credit_wave = player_int(player, KEYS[22])
    hook = [
        *(market.set_local(e, flag, eca.native.flag(False)) for flag in (fast, plus, suppressed, doubled)),
        e.branch([e.compare(tier, '==', b.text('快档'), 'STRING_COMPARE')],
                 [market.set_local(e, fast, eca.native.flag(True))]),
        e.branch([e.integer_condition(player_int(player, KEYS[14]), '==', wave)],
                 [market.set_local(e, plus, eca.native.flag(True))]),
        e.branch([e.integer_condition(player_int(player, KEYS[16]), '==', wave)],
                 [market.set_local(e, doubled, eca.native.flag(True))]),
        e.branch([e.integer_condition(credit_wave, '>', i(0)),
                  e.integer_condition(wave, '>', credit_wave),
                  e.integer_condition(wave, '<=', b.n(100002, 'MATH_OPERATION', credit_wave, b.lit(100016, '+'), i(5)))],
                 [market.set_local(e, suppressed, eca.native.flag(True))]),
    ]
    for field in fields:
        original = market.local('FLOAT', field)
        renamed = '羁绊结算_' + field
        values['FLOAT'][renamed] = 0.0
        lengths[renamed] = 0
        order.append(renamed)
        new = market.local('FLOAT', renamed)
        for n in b.walk(actions):
            if n == original:
                n.update(deepcopy(new))
        factor = expr(100000, 4, fast, plus, doubled,
                      eca.native.flag(field == '木头奖励'), suppressed)
        hook.append(market.set_local(e, new, b.math(original, '*', factor)))
    actions[:0] = hook
    skip.hook_reward(d, e, market.local('INTEGER', '操作'))
    return d


def prepare_enemy_hp(template):
    f = eca.DraftFunction(template, 18, [],
                          '实际开战时结束备战折扣，遍历当前波敌人，不依赖波次奖励配置。', name=PREPARE_HP_NAME)
    low = f.var('BOOLEAN', '本波敌人减血')
    high = f.var('BOOLEAN', '本波敌人增血')
    factor = f.var('FLOAT', '本波敌人生命倍率')
    enemy = f.var('UNIT_ENTITY', '本波敌人')
    group = b.n(100027, 14, eca.native.tp(['PLAYER_GROUP', 'playerList']))
    player = b.n(100025, 'PICKED_PLAYER')
    wave = eca.wave_number()
    enemies = b.n(100011, 'VARIABLE', eca.native.tp(['TABLE', '敌人单位信息-表']))
    row = b.n(100002, 'ITER_TABLE_KEY_INT')
    of_wave = b.n(100002, 'GET_INTEGER_TABLE_VAR_ND', enemies, row, b.text('归属波次'))
    unit = b.n(100006, 'GET_UNIT_ENTITY_TABLE_VAR_ND', enemies, row, b.text('单位'))
    scan = [
        f.setkv(player, KEYS[17], i(0)),
        *(f.branch([f.integer_condition(player_int(player, KEYS[k]), '==', wave)],
                   [f.set(flag, eca.native.flag(True))]) for k, flag in ((15, low), (16, high))),
    ]
    apply = f.action('TRAVERSE_TABLE_NEW', enemies, b.n(100022, 1,
        f.branch([f.integer_condition(of_wave, '==', wave)], [
            f.set(enemy, unit),
            f.branch([f.exists(enemy)], [
                f.branch([f.cond('OR', f.yes(low), f.yes(high), f.cond('HAS_KV_ANY', enemy, b.text(HP_DELTA)))],
                         [eca.call(f, eca.function_id(16), enemy, wave, factor)]),
            ]),
        ]),
    ))
    apply.update(op_arg=[eca.native.flag(True)], op_arg_enable=[True])
    return f.finish([
        f.set(low, eca.native.flag(False)),
        f.set(high, eca.native.flag(False)),
        f.set(factor, b.f(1)),
        f.action('PICK_PLAYER_DO_ACTION', group, b.n(100022, 1, *scan)),
        f.branch([f.no(b.n(100001, 'VARIABLE', eca.native.tp(['BOOLEAN', '镜像挑战模式'])))], [
            f.branch([f.yes(low)], [f.set(factor, b.f(0.5))]),
            f.branch([f.yes(high)], [f.set(factor, b.math(factor, '*', b.f(2)))]),
            apply,
        ]),
    ])


def batch_enemy_formation_refresh(phases, e):
    spawn = skip.actions(skip.node(phases['action'], 1252758182987865))
    create = skip.actions(skip.node(spawn, 1252758182990410))
    refresh = skip.node(create, 1252758182990409)
    if ([n['element_id'] for n in spawn] != [1252758182987871]
            or create[-1] is not refresh or refresh['action_type'] != 'CALL_TRIGGER_FUNC'
            or not refresh['enable'] or refresh['args_list'][0]['sub_type'] != '75c7f80e5ee511f190188baaa41133a1'
            or [a['args_list'] for a in refresh['args_list'][0]['args_list']] != [[31], ['刷新占位']]):
        raise ValueError('Native enemy formation refresh changed')

    key = '本波已刷出敌方队伍'
    values, lengths, order = phases['var_data']
    if key in lengths:
        raise ValueError('Enemy formation refresh local already declared')
    values.setdefault('BOOLEAN', {})[key] = False
    lengths[key] = 0
    order.append(key)
    spawned = market.local('BOOLEAN', key)
    create[-1] = market.set_local(e, spawned, eca.native.flag(True))
    spawn.insert(0, market.set_local(e, spawned, eca.native.flag(False)))
    spawn.append(e.branch([e.yes(spawned)], [refresh]))


def hook_phase(source):
    d = deepcopy(source)
    phases = d['sub_trigger']['1252758182']
    battle, = [n for n in b.walk(phases['action']) if n.get('element_id') == 1252758182001087]
    actions = battle['args_list'][1]['args_list']
    init, = [a for a in actions if a['element_id'] == 2102819001000001]
    if init['action_type'] != 'CALL_TRIGGER_FUNC' or init['args_list'][0]['args_list'] != [i(0)]:
        raise ValueError('Native start-of-battle reward timer hook changed')
    e = market.builder(phases)
    opening = eca.call(e, eca.function_id(18))
    actions.insert(actions.index(init), opening)
    skip.hook_phase(d, actions, opening)
    active, = [n for n in b.walk(actions) if n.get('element_id') == init['element_id']]
    branch = skip.actions(actions[-1])
    branch.insert(branch.index(active) + 1, eca.call(e, eca.function_id(25)))
    branch.insert(branch.index(active) + 2, eca.call(e, eca.function_id(29), eca.native.flag(True)))
    branch.append(eca.call(e, eca.function_id(28)))
    death = d['sub_trigger'][skip.VICTORY]
    enemy = skip.actions(skip.node(death['action'], 1459212972986867))
    mark, = [action for action in enemy if action['element_id'] == 711856397986252]
    death_builder = market.builder(death)
    death_builder.serial += 2400
    enemy.insert(enemy.index(mark), eca.call(death_builder, eca.function_id(27),
                                            b.unit('KILLER_UNIT'), b.unit('KILLED_UNIT')))
    ready, = [n for n in b.walk(phases['action']) if n.get('element_id') == 1252758182000771]
    end = skip.node(phases['action'], 1252758182001136)
    for leaving in (ready, end):
        skip.actions(leaving).insert(0, eca.call(e, eca.function_id(29), eca.native.flag(False)))
    group = b.n(100027, 14, eca.native.tp(['PLAYER_GROUP', 'playerList']))
    player = b.n(100025, 'PICKED_PLAYER')
    ready['args_list'][1]['args_list'].append(e.action('PICK_PLAYER_DO_ACTION', group, b.n(100022, 1,
        e.branch([e.cond('HAS_KV_ANY', player, b.text(recruit.PENDING_COUNT))], [
            eca.call(e, eca.function_id(21), player),
        ]),
    )))
    batch_enemy_formation_refresh(phases, e)
    return d


def build_project(formal_map, *, probe_diagnostics=True):
    combined = fixed.build_project(formal_map)
    prefix = 'maps/map3/'
    payload = {name[len(prefix):]: value for name, value in combined.items() if name.startswith(prefix)}
    template = market.read(formal_map / eca.TEMPLATE)
    phase = market.read(formal_map / PHASE_PATH)
    descriptions = fixed.extend_assets(payload, formal_map, EXTRA_CARDS, '随波与即时效果')
    opening_buffs.assets(formal_map, payload)
    extend_grants(payload)
    extend_prices(payload)
    guard_hero_selection(payload)
    bundle.hook_market(payload)
    bundle.hook_overflow_grant(payload[market.GRANT])
    feedback.hook_grant(payload[market.GRANT])
    payload[feedback.BAG_PATH] = feedback.hold_bag_refresh(market.read(formal_map / feedback.BAG_PATH))
    currency_path = fnpath(eca.NAMES[2])
    feedback.hook_currency(payload[currency_path])
    hud = market.read(formal_map / 'ui/GameHUD.json')
    payload[feedback_ui.BOARD] = feedback_ui.build(market.read(formal_map / feedback_ui.BOARD), hud,
                                                   market.read(formal_map / feedback_ui.CARD_PREFAB))
    layout.constrain_roster(payload[feedback_ui.BOARD])
    payload[layout.HERO_OFFER] = layout.hero_badges(market.read(formal_map / layout.HERO_OFFER))
    payload[layout.TEAM_ROW] = layout.compact_roster(market.read(formal_map / layout.TEAM_ROW))
    payload[layout.REWARD_ROW] = layout.no_preview_reward_icon(market.read(formal_map / layout.REWARD_ROW))
    payload[feedback_ui.BAG_PREFAB] = feedback_ui.bag_prefab(market.read(formal_map / feedback_ui.BAG_PREFAB))
    functions = {
        fixed.BONUS_PATH: fixed.bonus_function(template, extend=on_damage),
        fnpath(eca.NAMES[3]): eca.build_wave_damage(template),
        fnpath(eca.NAMES[4]): eca.build_reward_factor(template),
        fnpath(AWARD_NAME): award_function(template),
        fnpath(FACTOR_NAME): hero_multiplier(template),
        fnpath(PRICE_NAME): card_price(template),
        fnpath(RECRUIT_PRICE_NAME): recruit_price(template),
        fnpath(SELECT_HERO_NAME): select_hero(template),
        fnpath(ENEMY_HP_NAME): apply_enemy_hp(template),
        fnpath(HERO_HP_NAME): apply_hero_hp(template),
        fnpath(PREPARE_HP_NAME): prepare_enemy_hp(template),
        **{fnpath(recruit.NAMES[n]): build(template) for n, build in recruit.FUNCTIONS.items()},
        fnpath(skip.NAMES[23]): skip.victory_function(template, phase),
        fnpath(skip.NAMES[24]): skip.attempt_skip(template, KEYS[17]),
        **{fnpath(battle_open.NAMES[n]): build(template) for n, build in battle_open.FUNCTIONS.items()},
        fnpath(opening_buffs.NAMES[29]): opening_buffs.team_buffs(template),
        fnpath(extra_pick.NAME): extra_pick.keep_offer(template),
        **{fnpath(bundle.NAMES[n]): build(template) for n, build in bundle.FUNCTIONS.items()},
        **{fnpath(guards.NAMES[n]): build(template) for n, build in guards.FUNCTIONS.items()},
    }
    payload.update(functions)
    index = payload[market.NEW_INDEX]
    for path in functions:
        key = Path(path).name
        if key not in index:
            index[key] = max(index.values()) + 1
    payload[fixed.DAMAGE_TRIGGER] = extend_damage(market.read(formal_map / fixed.DAMAGE_TRIGGER))
    payload[REWARD_PATH] = extend_reward(market.read(formal_map / REWARD_PATH))
    feedback.hook_skip_reward(payload[REWARD_PATH])
    feedback.hook_rescue(payload[fnpath(guards.NAMES[34])], market.read(formal_map / 'modifier/134265433.json'))
    payload[RECRUIT_PATH] = hook_recruit(market.read(formal_map / RECRUIT_PATH))
    payload[recruit.LOCK_PATH] = recruit.prevent_duplicate_prep_locks(market.read(formal_map / recruit.LOCK_PATH))
    payload[PHASE_PATH] = hook_phase(phase)
    if probe_diagnostics:
        combat_trace.hook_movement(payload[PHASE_PATH])
        payload[combat_trace.STAGE_UI] = combat_trace.stage_banner(market.read(formal_map / combat_trace.STAGE_UI))
    polish.hide_debug_win(payload[PHASE_PATH], hud)
    payload[polish.HUANG] = polish.huang(market.read(formal_map / polish.HUANG))
    payload[polish.LV] = polish.lv(market.read(formal_map / polish.LV))
    payload[polish.WIND] = polish.wind(market.read(formal_map / polish.WIND))
    payload[polish.LUMENG] = polish.lumeng(market.read(formal_map / polish.LUMENG))
    for path, is_aoe in ((polish.HENGJIANG, True), (polish.MANWANG, False)):
        payload[path] = polish.end_cast_guard(market.read(formal_map / path), aoe=is_aoe)
    payload[polish.LIUBEI_REGEN] = polish.liubei_regen(market.read(formal_map / polish.LIUBEI_REGEN))
    payload[polish.REGEN_BUFF] = polish.guard_heal_action(market.read(formal_map / polish.REGEN_BUFF),
                                                         1625518081, 1625518081810125, timed=True)
    payload[polish.SELF_HEAL] = polish.guard_heal_action(market.read(formal_map / polish.SELF_HEAL),
                                                        1984061441, 1984061441000157)
    payload[polish.WHITE_AMBUSH] = polish.guard_finished_cast(market.read(formal_map / polish.WHITE_AMBUSH),
                                                             ambush=True)
    payload[polish.DANGYANG] = polish.guard_finished_cast(market.read(formal_map / polish.DANGYANG),
                                                         ambush=False)
    payload[polish.SETTLEMENT] = polish.settlement(market.read(formal_map / polish.SETTLEMENT),
                                                   payload[feedback_ui.BOARD])
    payload[HERO_SETUP_PATH] = hook_hero_setup(market.read(formal_map / HERO_SETUP_PATH))
    payload[guards.DEATH_PATH] = guards.hook_death(market.read(formal_map / guards.DEATH_PATH))
    payload[polish.REWARD_EVENT] = polish.replace_legacy_reward_display(payload[polish.REWARD_EVENT])
    extras = {k: CARDS[k] for k in EXTRA_CARDS}
    fixed.extend_descriptions(payload[market.DESCRIPTION], descriptions, extras)
    fixed.extend_descriptions(combined['maps/EntryMap/' + market.DESCRIPTION], descriptions, extras)
    combined.update({prefix + key: value for key, value in payload.items()})
    combined['maps/EntryMap/' + eca.PILOT_TABLE] = deepcopy(payload[eca.PILOT_TABLE])
    market.validate_tables(combined, market.market_table_id(payload[eca.UNIVERSE]), CARDS)
    return combined


if __name__ == '__main__':
    payload = build_project(b.MAP)
    eca.write_payload(STAGE, payload)
    missing = sorted(all_sheet_ids() - CARDS.keys())
    print(f'{len(CARDS)} connected draft rows; {len(missing)} not connected: {missing}')
    print(f'Staged {len(payload)} files at {STAGE}; no project written.')
