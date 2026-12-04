"""Stage native ECA for the experimental market, without activating it."""

import argparse
from copy import deepcopy
import hashlib
from html import escape
import json
from pathlib import Path
import shutil
import uuid

import refactor_y3_wu_cards as native


b = native.b
i = native.i
STAGE = Path(__file__).resolve().parents[1] / 'tmp/bond-experiment-v1/staged'
PROBE = STAGE.parent / 'CodexBondMarketProbe'
FOLDER = 'global_trigger/function/new/实验羁绊军略'
TEMPLATE = 'global_trigger/function/业务逻辑/功能执行/单位移除技能.json'
GROUP_ID = 'bond_experiment_v1'
MONEY_FID = '36487c1f2b4f11f0b8029792acb0a9c5'
RESOURCES = {19: 'QhneWCtDEfCIrpeSrLCpxa', 20: 'OGgJIytDEfC5bJeSrLCpxb'}
GOLD = RESOURCES[20]
PILOT_TABLE = 'tables/实验羁绊卡牌_货币试验.json'
PILOT_TID = str(uuid.uuid5(uuid.NAMESPACE_URL, 'project01/y3/bond-v1/currency-pilot'))
PILOT_ABILITIES = {19: 134286019, 20: 134286020}
PILOT_NAMES = {19: '军略试验·征材', 20: '军略试验·征金'}
PILOT_LANGUAGE_KEYS = {19: (1918790019, 1918790119), 20: (1918790020, 1918790120)}
PILOT_CURRENCY_NAMES = {19: '木头', 20: '金币'}
UNIVERSE = 'global_trigger/trigger/关卡初始化内容/universe03.json'
PILOT_CLICK = 'choose实验羁绊牌'
CHEAT = 'global_trigger/trigger/游戏业务/作弊.json'
PILOT_SHORTCUT = 'global_trigger/trigger/UI/实验羁绊_D键打开.json'
SHORTCUT_TEMPLATE = 'global_trigger/trigger/UI/装备补给_F键打开.json'
PILOT_TRACE = '[羁绊试验/v1] '
CONFIG = '实验羁绊_本局卡表'
OFFER = '实验羁绊_当前报价表'
ACTIVE = '实验羁绊_有效报价编号'
SERIAL = '实验羁绊_报价序号'
OFFER_WAVE = '实验羁绊_报价波次'
NAMES = {1: '01_从新版配置等权抽取三张', 2: '02_发放即时货币',
         3: '03_计算波次增伤比例', 4: '04_计算波次货币倍率',
         5: '05_初始化货币试验市场', 6: '06_生成新版市场报价',
         7: '07_确认购买新版军略', 8: '08_撤销新版市场报价',
         9: '09_刷新新版军略界面'}
TYPES = {**native.TYPES, 'PLAYER': (100025, 'VARIABLE', 0),
         'TABLE': (100011, 'VARIABLE', None), 'UNIT_NAME': (100116, 2, 0),
         'NEW_TIMER': (100181, 'VARIABLE', -1)}


def function_id(index):
    return uuid.uuid5(uuid.NAMESPACE_URL, f'project01/y3/bond-v1/{index}').hex


def kv(player, key, kind):
    type_id, opcode = {'INTEGER': (100002, 'GET_INTEGER_KV'),
                       'TABLE': (100011, 'GET_TABLE_KV')}[kind]
    return b.n(type_id, opcode, player, b.text(key))


def table_int(table, row, field):
    return b.n(100002, 'GET_INTEGER_TABLE_VAR_ND', table, row, b.text(field))


def wave_number():
    return b.n(100002, 6, native.tp(['INTEGER', '当前进程所在波次编号']))


def market_open(f):
    phase = b.n(100002, 6, native.tp(['INTEGER', '当前游戏进程阶段']))
    mirror = b.n(100001, 'VARIABLE', native.tp(['BOOLEAN', '镜像挑战模式']))
    return [f.integer_condition(phase, '==', i(1)), f.no(mirror)]


def call(f, fid, *args, optional=0):
    a = f.action('CALL_TRIGGER_FUNC', b.n(100177, fid, *args, op_arg=[None] * optional,
                                         op_arg_enable=[False] * optional))
    a['call_rt_arg_idxes'] = []
    return a


def trace(f, text):
    return f.action('PRINT_MESSAGE_ACTION_TO_DIALOG', b.lit(100175, 3), text)


class DraftFunction(native.Function):
    def __init__(self, template, index, params, comment, *, name=None):
        name = name or NAMES[index]
        self.oid = 2098676100 + index
        self.serial = self.oid * 1000000
        self.obj = dict(template, action=[], condition=[], event=[], trigger_id=self.oid,
                        func_id=function_id(index),
                        func_name=name, trigger_name=name, group_id=GROUP_ID, func_comment=comment,
                        func_des=name + '：' + '，'.join(f'{p}{{{p}}}' for _, p in params),
                        func_param_list=[native.tp([p, True]) for _, p in params],
                        var_data=[{}, {}, []])
        for key in ('func_return', 'func_rtv_name_list'):
            self.obj.pop(key, None)
        for kind, param in params:
            self.var(kind, param)

    def var(self, kind, name):
        arg_type, subtype, default = TYPES[kind]
        values, lengths, order = self.obj['var_data']
        values.setdefault(kind, {})[name] = default
        if name not in lengths:
            lengths[name] = 0
            order.append(name)
        return b.n(arg_type, subtype, native.tp([kind, name, 'local']))

    def integer_condition(self, left, op, right):
        return self.cond('INTEGER_COMPARE', left, b.lit(100015, op), right)


def build_sampler(template):
    f = DraftFunction(template, 1, [('TABLE', '新版玩家军略配置')],
                      '仅从未领取且启用的新版行抽取。每次随机移出一行，最多抽三次，不改持有状态。')
    config = f.var('TABLE', '新版玩家军略配置')
    pool = f.var('TABLE', '待抽行号')
    output = f.var('TABLE', '本轮报价')
    count = f.var('INTEGER', '待抽数量')
    slot = f.var('INTEGER', '报价位置')
    index = f.var('INTEGER', '抽中的位置')
    selected = f.var('INTEGER', '抽中的配置行')
    row = b.n(100002, 'ITER_TABLE_KEY_INT')

    def get_candidate(at):
        return b.n(100002, 'GET_INTEGER_TABLE_VAR_1D', pool, at)

    def set_candidate(at, value):
        return f.action('SET_TABLE_VALUE_1D', pool, at, value)

    def set_offer(key, value):
        return f.action('SET_TABLE_VALUE_ND', output, slot, b.text(key), value)

    fill = f.branch([f.yes(native.get(config, row, '是否解锁', 'BOOLEAN')),
                     f.no(native.get(config, row, '是否已抽取', 'BOOLEAN'))],
                    [f.set(count, b.n(100002, 'INT_PLUS_ONE', count)), set_candidate(count, row)])
    traverse = f.action('TRAVERSE_TABLE_NEW', config, b.n(100022, 1, fill))
    traverse.update(op_arg=[native.flag(True)], op_arg_enable=[False])
    draw = f.branch([f.integer_condition(count, '>', i(0))], [
        f.set(index, b.n(100002, 'RANDOM_INT', i(1), count)),
        f.set(selected, get_candidate(index)),
        set_offer('技能编号', selected),
        set_offer('技能类型', native.get(config, selected, '技能类型', 'ABILITY_NAME')),
        set_candidate(index, get_candidate(count)),
        f.set(count, b.n(100002, 'MATH_OPERATION', count, b.lit(100016, '-'), i(1))),
    ])
    draw_three = f.action('FOR_INT_DO_ACTION_NEW', slot, i(1), i(3), b.n(100022, 1, draw))
    draw_three.update(op_arg=[None], op_arg_enable=[False])
    return f.finish([f.set(pool, b.n(100011, 'GET_NEW_TABLE')),
                     f.set(output, b.n(100011, 'GET_NEW_TABLE')),
                     f.set(count, i(0)), traverse, draw_three, f.ret('TABLE', output)])


def build_immediate_currency(template):
    f = DraftFunction(template, 2, [('PLAYER', '获卡玩家'), ('INTEGER', '新版卡牌编号')],
                      '只在新版市场成功提交且已登记为领取后调用。发放第19张木头、第20张金币。')
    player = f.var('PLAYER', '获卡玩家')
    card = f.var('INTEGER', '新版卡牌编号')
    actions = []
    for key, currency in RESOURCES.items():
        amount = b.n(100000, 'I2F', b.n(100002, 'RANDOM_INT', i(30), i(300)))
        award = call(f, MONEY_FID, player, b.lit(100037, currency), amount, optional=1)
        actions.append(f.branch([f.integer_condition(card, '==', i(key))], [award]))
    return f.finish(actions)


def build_wave_damage(template):
    f = DraftFunction(template, 3, [('INTEGER', '当前波次'), ('INTEGER', '逐波增伤起始波'),
                                   ('BOOLEAN', '持有十波后增伤')],
                      '按波号差计算第12张收益，同波重试不累加。第13张从第11波生效。返回比例，不直接改属性。')
    wave = f.var('INTEGER', '当前波次')
    start = f.var('INTEGER', '逐波增伤起始波')
    after_ten = f.var('BOOLEAN', '持有十波后增伤')
    bonus = f.var('FLOAT', '波次增伤比例')
    elapsed = b.n(100002, 'MATH_OPERATION', wave, b.lit(100016, '-'), start)
    elapsed_inclusive = b.n(100002, 'INT_PLUS_ONE', elapsed)
    return f.finish([
        f.set(bonus, b.f(0)),
        f.branch([f.integer_condition(start, '>', i(0)), f.integer_condition(wave, '>=', start)],
                 [f.set(bonus, b.math(b.n(100000, 'I2F', elapsed_inclusive), '*', b.f(0.2)))]),
        f.branch([f.yes(after_ten), f.integer_condition(wave, '>', i(10))],
                 [f.set(bonus, b.math(bonus, '+', b.f(0.3)))]),
        f.ret('FLOAT', bonus),
    ])


def build_reward_factor(template):
    f = DraftFunction(template, 4, [('BOOLEAN', '本波为最高档'), ('BOOLEAN', '本波有快档加成'),
                                   ('BOOLEAN', '本波有倍额奖励'), ('BOOLEAN', '本项是木头'),
                                   ('BOOLEAN', '本波停发木头')],
                      '仅算第14、16、22张对一项波次货币的倍率。调用者负责确定档位、有效波次和只结算一次。')
    highest = f.var('BOOLEAN', '本波为最高档')
    tier_bonus = f.var('BOOLEAN', '本波有快档加成')
    doubled = f.var('BOOLEAN', '本波有倍额奖励')
    wood = f.var('BOOLEAN', '本项是木头')
    suppressed = f.var('BOOLEAN', '本波停发木头')
    result = f.var('FLOAT', '奖励倍率')
    return f.finish([
        f.set(result, b.f(1)),
        f.branch([f.yes(highest), f.yes(tier_bonus)], [f.set(result, b.f(1.5))]),
        f.branch([f.yes(doubled)], [f.set(result, b.math(result, '*', b.f(2)))]),
        f.branch([f.yes(wood), f.yes(suppressed)], [f.set(result, b.f(0))]),
        f.ret('FLOAT', result),
    ])


def build_init_market(template):
    f = DraftFunction(template, 5, [('PLAYER', '执行玩家')],
                      '仅在开启新局时执行。从新版两张试验牌复制个人配置，不清空报价流水号。')
    player = f.var('PLAYER', '执行玩家')
    return f.finish([
        f.branch([f.cond('HAS_KV_ANY', player, b.text(SERIAL))], [],
                 [f.setkv(player, SERIAL, i(0))]),
        f.setkv(player, ACTIVE, i(0)),
        f.setkv(player, OFFER, b.n(100011, 'GET_NEW_TABLE')),
        f.setkv(player, CONFIG, b.n(100011, 'GET_COPY_OF_TABLE', b.lit(100011, PILOT_TID))),
    ])


def build_quote(template):
    f = DraftFunction(template, 6, [('PLAYER', '执行玩家')],
                      '保存带价格快照的玩家报价。旧报价失效；返回副本供卡片显示，不可改服务器报价。')
    player = f.var('PLAYER', '执行玩家')
    config = f.var('TABLE', '个人军略配置')
    offer = f.var('TABLE', '新版报价')
    serial = f.var('INTEGER', '本次报价编号')
    slot = b.n(100002, 'ITER_TABLE_KEY_INT')
    sample = b.n(100011, function_id(1), config, call_rt_index=0, op_arg=[], op_arg_enable=[])
    price = table_int(config, table_int(offer, slot, '技能编号'), '价格')
    stamp = [
        f.action('SET_TABLE_VALUE_ND', offer, slot, b.text('报价编号'), serial),
        f.action('SET_TABLE_VALUE_ND', offer, slot, b.text('价格'), price),
    ]
    stamp_slots = f.action('TRAVERSE_TABLE_NEW', offer, b.n(100022, 1, *stamp))
    stamp_slots.update(op_arg=[native.flag(True)], op_arg_enable=[False])
    return f.finish([
        f.setkv(player, ACTIVE, i(0)),
        f.set(offer, b.n(100011, 'GET_NEW_TABLE')),
        f.branch(market_open(f), [
            f.branch([f.cond('HAS_KV_ANY', player, b.text(CONFIG))], [],
                     [call(f, function_id(5), player)]),
            f.set(config, kv(player, CONFIG, 'TABLE')),
            f.set(offer, sample),
            f.branch([f.integer_condition(b.n(100002, 'GET_TABLE_LENGTH', offer), '>', i(0))], [
                f.set(serial, b.n(100002, 'INT_PLUS_ONE', kv(player, SERIAL, 'INTEGER'))),
                stamp_slots,
                f.setkv(player, SERIAL, serial),
                f.setkv(player, OFFER, offer),
                f.setkv(player, OFFER_WAVE, wave_number()),
                f.setkv(player, ACTIVE, serial),
            ]),
        ]),
        f.ret('TABLE', b.n(100011, 'GET_COPY_OF_TABLE', offer)),
    ])


def build_checkout(template):
    f = DraftFunction(template, 7, [('PLAYER', '执行玩家'), ('INTEGER', '报价编号'),
                                   ('INTEGER', '确认卡位')],
                      '1成功，0报价失效或卡位无效，-1金币不足。先消费报价并持有登记，再扣款和发奖励。')
    player = f.var('PLAYER', '执行玩家')
    token = f.var('INTEGER', '报价编号')
    slot = f.var('INTEGER', '确认卡位')
    result = f.var('INTEGER', '购买结果')
    config = f.var('TABLE', '个人军略配置')
    offer = f.var('TABLE', '确认时的报价')
    row = f.var('INTEGER', '选中的配置行')
    price = f.var('INTEGER', '报价金币')
    resource = b.lit(100037, GOLD)
    balance = b.n(100000, 'GET_ROLE_RES', player, resource)
    cost = b.n(100000, 'I2F', price)
    debit = call(f, MONEY_FID, player, resource, b.math(b.f(0), '-', cost), optional=1)
    award = call(f, function_id(2), player, row)
    valid_quote = [
        *market_open(f),
        f.integer_condition(token, '>', i(0)),
        f.integer_condition(token, '==', kv(player, ACTIVE, 'INTEGER')),
        f.integer_condition(wave_number(), '==', kv(player, OFFER_WAVE, 'INTEGER')),
        f.integer_condition(slot, '>=', i(1)), f.integer_condition(slot, '<=', i(3)),
    ]
    valid_card = [
        f.cond('OR', f.integer_condition(row, '==', i(19)), f.integer_condition(row, '==', i(20))),
        f.cond('TABLE_HAS_KEY', config, row),
    ]
    return f.finish([
        f.set(result, i(0)),
        f.branch(valid_quote, [
            f.set(offer, kv(player, OFFER, 'TABLE')),
            f.set(config, kv(player, CONFIG, 'TABLE')),
            f.branch([f.cond('TABLE_HAS_KEY', offer, slot)], [
                f.set(row, table_int(offer, slot, '技能编号')),
                f.set(price, table_int(offer, slot, '价格')),
                f.branch(valid_card, [
                    f.branch([f.yes(native.get(config, row, '是否解锁', 'BOOLEAN')),
                              f.no(native.get(config, row, '是否已抽取', 'BOOLEAN')),
                              f.integer_condition(price, '>=', i(0))], [
                        f.branch([f.compare(balance, '>=', cost)], [
                            f.setkv(player, ACTIVE, i(0)),
                            f.action('SET_TABLE_VALUE_ND', config, row, b.text('是否已抽取'), native.flag(True)),
                            f.branch([f.integer_condition(price, '>', i(0))], [debit]),
                            award,
                            f.set(result, i(1)),
                        ], [f.set(result, i(-1))]),
                    ]),
                ]),
            ]),
        ]),
        f.ret('INTEGER', result),
    ])


def build_cancel(template):
    f = DraftFunction(template, 8, [('PLAYER', '执行玩家'), ('INTEGER', '报价编号')],
                      '只撤销对应报价。旧弹窗关闭不能撤销更新的报价。')
    player = f.var('PLAYER', '执行玩家')
    token = f.var('INTEGER', '报价编号')
    return f.finish([f.branch([f.integer_condition(token, '>', i(0)),
                              f.integer_condition(token, '==', kv(player, ACTIVE, 'INTEGER'))],
                             [f.setkv(player, ACTIVE, i(0))])])


FUNCTIONS = (build_sampler, build_immediate_currency, build_wave_damage, build_reward_factor,
             build_init_market, build_quote, build_checkout, build_cancel)


def build_candidates(map_path):
    template = json.loads((map_path / TEMPLATE).read_bytes())
    return {f'{FOLDER}/{NAMES[index]}.json': build(template)
            for index, build in enumerate(FUNCTIONS, start=1)}


def build_pilot_ui(source, function_template):
    doc = deepcopy(source)
    subs = doc['sub_trigger']
    render = subs['1029231331']
    select = subs['520528613']
    replace = subs['799056695']
    original = render['action']
    cards = original[2]['args_list'][1]['args_list']
    if ([a.get('action_type') for a in original] !=
            ['ITER_UI_COMP_DO', 'CALL_TRIGGER_FUNC', 'TRAVERSE_TABLE_NEW', 'SET_UI_COMP_VISIBLE']
            or cards[12]['args_list'][2]['args_list'] != ['choose军略牌']
            or doc['action'][0]['action_type'] != 'PICK_PLAYER_DO_ACTION'):
        raise ValueError('Live universe03 no longer matches the reviewed market template')

    used_ids = {n['element_id'] for n in b.walk(doc) if 'element_id' in n}
    e = DraftFunction(function_template, 9, [('PLAYER', '显示玩家')],
                      '直接刷新实验羁绊报价与弹窗。D键和备战事件共用，不依赖旧作弊入口。')
    e.serial = 2098676190 * 1000000

    def new_id():
        uid = e.id()
        if uid in used_ids:
            raise ValueError(f'Pilot UI element ID collision: {uid}')
        return uid

    parent = doc['action'][0]['args_list'][1]['args_list']
    parent.append(call(e, function_id(5), b.n(100025, 'PICKED_PLAYER')))
    old_fetch = original[1]
    display_player = original[3]['args_list'][0]
    offer_table = old_fetch['args_list'][1]
    old_fetch['args_list'][0] = b.n(100177, function_id(6), display_player, op_arg=[], op_arg_enable=[])
    slot = b.n(100002, 'ITER_TABLE_KEY_INT')
    price = table_int(offer_table, slot, '价格')
    price_text = deepcopy(cards[7])
    price_text['args_list'][-1]['args_list'][0] = price
    event = cards[12]
    to_str = lambda n: b.n(100003, 'INT_TO_STR', n, op_arg=[i(0)], op_arg_enable=[False])
    event['args_list'][2] = b.text(PILOT_CLICK)
    event['op_arg'][0] = native.join(native.join(to_str(table_int(offer_table, slot, '报价编号')),
                                               b.text('-')), to_str(slot))

    funds_hint = cards[10]
    funds_hint['args_list'][0]['args_list'] = [e.compare(
        b.n(100000, 'GET_ROLE_RES', display_player, b.lit(100037, GOLD)), '<',
        b.n(100000, 'I2F', price))]
    layout = original[2]['args_list'][1]
    layout['args_list'] = [cards[0], cards[1], cards[2], cards[4], price_text, cards[8],
                           cards[9]['args_list'][1]['args_list'][0], funds_hint, event]
    original[3]['args_list'][1] = b.n(
        100001, 'BOOL_NOT', b.n(100001, 'IS_TABLE_EMPTY', offer_table))
    for kind, values in render['var_data'][0].items():
        e.obj['var_data'][0].setdefault(kind, {}).update(values)
    e.obj['var_data'][1].update(render['var_data'][1])
    e.obj['var_data'][2].extend(render['var_data'][2])
    ui_player = e.var('PLAYER', '显示玩家')
    render_actions = deepcopy(original)
    for n in b.walk(render_actions):
        if n.get('arg_type') == 100025 and n.get('sub_type') == 'GET_CUS_EVENT_PARAM' and n == display_player:
            n.clear()
            n.update(ui_player)
    render_actions.insert(2, trace(e, native.join(
        b.text(PILOT_TRACE + '可选牌数='), to_str(b.n(100002, 'GET_TABLE_LENGTH', offer_table)))))
    ui_function = e.finish([e.branch(market_open(e), render_actions)])
    e.serial = 2098676190 * 1000000
    render['action'] = [call(e, function_id(9), display_player)]
    render['var_data'] = [{}, {}, []]

    picker = select['action'][0]
    old_pick_actions = picker['args_list'][1]['args_list'][1]['args_list'][2]['args_list']
    close, refresh = old_pick_actions[2:4]
    insufficient = picker['args_list'][2]['args_list'][0]
    select['event'][0]['args_list'][0]['args_list'][0] = b.text(PILOT_CLICK)
    split = deepcopy(replace['action'][1])
    select['var_data'] = [{'INTEGER': {'购买结果': 0}, 'STRING': {'index信息': ''}},
                          {'购买结果': 0, 'index信息': 10}, ['index信息', '购买结果']]
    result = b.n(100002, 6, native.tp(['INTEGER', '购买结果', 'local']))

    def click_field(index):
        return b.n(100002, 'STR_TO_INT',
                   b.n(100003, 2, native.tp(['STRING', 'index信息', 'local']), i(index)))

    purchase = call(e, function_id(7), b.n(100025, 'TRIGGER_PLAYER'), click_field(0), click_field(1))
    purchase['call_rt_arg_idxes'] = [0]
    purchase['args_list'].append(result)
    select['action'] = [
        split, purchase,
        e.branch([e.integer_condition(result, '==', i(1))], [close, refresh],
                 [e.branch([e.integer_condition(result, '==', i(-1))], [insufficient])]),
    ]
    for obsolete in ('1005163318', '799056695'):
        subs[obsolete]['enabled'] = False
        subs[obsolete]['call_enabled'] = False
    registrations = doc['action'][1]['args_list'][1]['args_list']
    registrations[:] = [x for x in registrations if not isinstance(x, int) or x not in (1005163318, 799056695)]
    # IDs in the untouched parts of the native trigger stay intact.
    for n in b.walk([render['action'], select['action'], parent[-1]]):
        if 'element_id' in n:
            n['element_id'] = new_id()
    return doc, ui_function


def build_pilot_shortcut(shortcut_template, cheat_source, index_source):
    doc = deepcopy(shortcut_template)
    cheat = deepcopy(cheat_source)
    index = dict(index_source)
    old_key = cheat['sub_trigger']['411075303']
    if old_key['event'][0]['args_list'][0]['args_list'] != [32] or 411075303 not in cheat['action']:
        raise ValueError('Original D shortcut no longer matches reviewed template')
    cheat['action'].remove(411075303)
    e = DraftFunction({}, 8, [], '')
    trigger_id = 2098676191
    e.serial = trigger_id * 1000000
    doc.update(trigger_name='实验羁绊_D键打开', trigger_id=trigger_id, var_data=[{}, {}, []],
               action=[trace(e, b.text(PILOT_TRACE + 'D键进入新版市场')),
                       call(e, function_id(9), b.n(100025, 'TRIGGER_PLAYER'))])
    doc['event'][0]['args_list'][0]['args_list'] = [32]
    doc['event'][0]['element_id'] = e.id()
    basename = Path(PILOT_SHORTCUT).name
    if basename in index:
        raise ValueError('Standalone pilot shortcut already registered in donor')
    index[basename] = max(index.values(), default=-1) + 1
    return doc, cheat, index


def build_pilot_card_assets(map_path):
    def read(relative):
        return json.loads((map_path / relative).read_bytes())

    table = read('tables/军令卡牌技能表.json')
    rows = table['table_data']['data']
    header = rows[0]
    display_template = read('editor_table/abilityall/134250143.json')
    language = read('zhlanguage.json')
    payload = {}
    pilot_rows = []
    for card_id, ability_id in PILOT_ABILITIES.items():
        ability_path = f'editor_table/abilityall/{ability_id}.json'
        embedded_path = f'ability/{ability_id}.json'
        if any((map_path / rel).exists() for rel in (ability_path, embedded_path)):
            raise ValueError(f'Pilot ability ID occupied: {ability_id}')
        name_key, description_key = PILOT_LANGUAGE_KEYS[card_id]
        if str(name_key) in language or str(description_key) in language:
            raise ValueError(f'Pilot language keys occupied: {card_id}')
        language[str(name_key)] = PILOT_NAMES[card_id]
        effect = f'随机获得 30 至 300 {PILOT_CURRENCY_NAMES[card_id]}。每局只能获得一次。'
        language[str(description_key)] = f'<html><body><p>{escape(effect)}</p></body></html>'
        payload[ability_path] = dict(display_template, _ref_=ability_id, key=ability_id,
                                     uid=str(ability_id), name=name_key, desc=description_key,
                                     description=description_key, ability_max_level=1,
                                     suffix='实验羁绊', kv={})
        # Display-only ability types: the confirmed purchase, not obtain ECA, pays the reward.
        values = {'key': str(card_id), '技能类型': ability_id, '升级机制': '实验羁绊',
                  '子归类': '即时货币', '特写背景图': rows[2][header.index('特写背景图')],
                  '是否合成': 'false', '所属set': '独立', '是否解锁': 'true',
                  '是否已抽取': 'false', '解锁set': '', '是否格子展示': 'false', '价格': '10'}
        pilot_rows.append([values[key] if key else '' for key in header])
    table['tid'] = PILOT_TID
    table['table_data']['data'] = [*rows[:2], *pilot_rows]
    payload[PILOT_TABLE] = table
    payload['zhlanguage.json'] = language
    return payload


def build_pilot_assets(map_path):
    def read(relative):
        return json.loads((map_path / relative).read_bytes())

    payload = build_pilot_card_assets(map_path)
    payload[UNIVERSE], payload[f'{FOLDER}/{NAMES[9]}.json'] = build_pilot_ui(read(UNIVERSE), read(TEMPLATE))
    shortcut_index = 'global_trigger/trigger/UI/index.txt'
    payload[PILOT_SHORTCUT], payload[CHEAT], payload[shortcut_index] = build_pilot_shortcut(
        read(SHORTCUT_TEMPLATE), read(CHEAT), read(shortcut_index))
    parent_index = 'global_trigger/function/new/index.txt'
    folder_key = '实验羁绊军略.folder'
    folders = read(parent_index)
    if folder_key in folders:
        raise ValueError('Pilot function folder already present in source map')
    folders[folder_key] = max(folders.values(), default=-1) + 1
    payload[parent_index] = folders
    payload[f'{FOLDER}/index.txt'] = {f'{name}.json': i for i, name in enumerate(NAMES.values())}
    return payload


def write_payload(root, payload):
    for name, doc in payload.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def prepare_probe(map_path, payload):
    map_path = map_path.resolve()
    source = map_path.parents[1]
    destination = PROBE.resolve()
    if (destination.exists() or not destination.is_relative_to(STAGE.parent.resolve())
            or destination.is_relative_to(source) or source.is_relative_to(destination)):
        raise ValueError(f'Unsafe or already existing probe path: {destination}')
    header = json.loads((source / 'header.project').read_bytes())
    if header['project_name'] != 'ProjectMonster02' or header['entry_map']['name'] != map_path.name or map_path.name != 'map3':
        raise ValueError('Probe must use the formal map3 entry project as the read-only source')
    baseline = {rel: hashlib.sha256((map_path / rel).read_bytes()).hexdigest()
                for rel in payload if (map_path / rel).is_file()}
    shutil.copytree(source, destination, ignore=shutil.ignore_patterns('.git', 'header.lock'))
    isolated_map = destination / 'maps' / 'map3'
    if any(hashlib.sha256((isolated_map / rel).read_bytes()).hexdigest() != sha
           for rel, sha in baseline.items()):
        raise ValueError('Source changed during copy; probe not activated')
    header['project_name'] = destination.name
    header['project_id'] = uuid.uuid4().int
    write_payload(isolated_map, payload)
    write_payload(destination, {'header.project': header})
    return destination / 'header.project'


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--map', type=Path, default=b.MAP, help='read-only source map')
    cli.add_argument('--prepare-probe', action='store_true', help='copy to a new isolated workspace project')
    args = cli.parse_args()
    if args.prepare_probe:
        cli.error('The independent-market prototype is retired; use y3_bond_legacy_pilot.py')
    payload = build_candidates(args.map) | build_pilot_assets(args.map)
    write_payload(STAGE, payload)
    print(f'Staged {len(payload)} files in {STAGE}')


if __name__ == '__main__':
    main()
