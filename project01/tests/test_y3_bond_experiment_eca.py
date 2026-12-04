"""Run the staged action trees against a bounded model, not the Y3 engine."""

from collections import Counter
from copy import deepcopy
from itertools import product
import json
import operator
from pathlib import Path
import sys
import unittest


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import y3_bond_experiment_eca as eca


class Model:
    def __init__(self, values, rolls=(), catalog=None):
        self.values = values
        self.rolls = iter(rolls)
        self.bounds = []
        self.currency = []
        self.balances = {}
        self.kv = {}
        self.catalog = catalog
        self.globals = {'当前游戏进程阶段': 1, '镜像挑战模式': False, '当前进程所在波次编号': 1}
        self.functions = {eca.function_id(n): build({}) for n, build in enumerate(eca.FUNCTIONS, 1)}
        self.row = None
        self.result = None

    def invoke(self, fid, *params):
        doc = self.functions[fid]
        previous = self.values, self.row, self.result
        self.values = dict(zip((p['items'][0] for p in doc['func_param_list']), params, strict=True))
        self.row, self.result = None, None
        try:
            return self.run(doc['action'])
        finally:
            self.values, self.row, self.result = previous

    @staticmethod
    def name(expr):
        return expr['args_list'][0]['items'][1]

    def value(self, expr):
        t, args = expr['sub_type'], expr['args_list']
        if t == 1:
            if expr['arg_type'] == 100011 and args[0] == eca.PILOT_TID:
                return self.catalog
            return args[0]
        if t in (2, 6, 'VARIABLE'):
            if len(args[0]['items']) == 2:
                return self.globals[self.name(expr)]
            return self.values[self.name(expr)]
        if t == 'GET_NEW_TABLE':
            return {}
        if t == 'ITER_TABLE_KEY_INT':
            return self.row
        args = [self.value(a) for a in args]
        if t in self.functions:
            return self.invoke(t, *args)
        if t == eca.MONEY_FID:
            assert expr['op_arg_enable'] == [False]
            player, resource, amount = args
            self.currency.append(args)
            self.balances[player, resource] = self.balances.get((player, resource), 0) + amount
            return
        if t == 'GET_ROLE_RES':
            return self.balances.get(tuple(args), 0)
        if t == 'GET_INTEGER_KV':
            return self.kv.get(tuple(args), 0)
        if t == 'GET_TABLE_KV':
            return self.kv[tuple(args)]
        if t == 'GET_COPY_OF_TABLE':
            return deepcopy(args[0])
        if t == 'GET_TABLE_LENGTH':
            return len(args[0])
        if t == 'INT_PLUS_ONE':
            return args[0] + 1
        if t == 'I2F':
            return float(args[0])
        if t in ('MATH_OPERATION', 'ARITHMETIC_OPERATION'):
            return {'-': operator.sub, '*': operator.mul, '+': operator.add}[args[1]](args[0], args[2])
        if t == 'GET_INTEGER_TABLE_VAR_1D':
            return args[0][args[1]]
        if t in ('GET_BOOLEAN_TABLE_VAR_ND', 'GET_ABILITY_NAME_TABLE_VAR_ND', 'GET_INTEGER_TABLE_VAR_ND'):
            return args[0][args[1]][args[2]]
        if t == 'RANDOM_INT':
            lo, hi = args
            self.bounds.append((lo, hi))
            value = next(self.rolls)
            assert lo <= value <= hi
            return value
        raise AssertionError(f'Unhandled expression: {t}')

    def test(self, expr):
        t = expr['condition_type']
        if t == 'OR':
            return any(self.test(a) for a in expr['args_list'][0]['args_list'])
        if t in ('HAS_KV_ANY', 'TABLE_HAS_KEY'):
            target, key = (self.value(a) for a in expr['args_list'])
            return (target, key) in self.kv if t == 'HAS_KV_ANY' else key in target
        assert t in ('INTEGER_COMPARE', 'BOOL_COMPARE', 'FLOAT_COMPARE')
        lhs, op, rhs = (self.value(a) for a in expr['args_list'])
        return {'==': operator.eq, '>': operator.gt, '>=': operator.ge, '<=': operator.le}[op](lhs, rhs)

    def run(self, actions):
        for a in actions:
            t, p = a['action_type'], a['args_list']
            if t == 'SET_VARIABLE':
                self.values[self.name(p[0])] = self.value(p[1])
            elif t == 'IF_THEN_ELSE':
                passed = all(self.test(c) for c in p[0]['args_list'])
                self.run(p[1 if passed else 2]['args_list'])
            elif t == 'TRAVERSE_TABLE_NEW':
                for self.row in self.value(p[0]):
                    self.run(p[1]['args_list'])
            elif t == 'FOR_INT_DO_ACTION_NEW':
                for j in range(self.value(p[1]), self.value(p[2]) + 1):
                    self.values[self.name(p[0])] = j
                    self.run(p[3]['args_list'])
            elif t == 'SET_TABLE_VALUE_1D':
                table, key, value = map(self.value, p)
                table[key] = value
            elif t == 'SET_TABLE_VALUE_ND':
                table, row, key, value = map(self.value, p)
                table.setdefault(row, {})[key] = value
            elif t == 'CALL_TRIGGER_FUNC':
                self.value(p[0])
            elif t == 'SET_ENTITY_KV':
                target, key, value = map(self.value, p)
                self.kv[target, key] = value
            elif t == 400342:
                self.result = self.value(p[0])
            else:
                raise AssertionError(f'Unhandled action: {t}')
        return self.result


def card(ability, enabled=True, obtained=False):
    return {'技能类型': ability, '是否解锁': enabled, '是否已抽取': obtained}


class DraftTest(unittest.TestCase):
    def test_sample_excludes_locked_and_owned_with_sparse_ids(self):
        table = {2: card(102), 19: card(119, obtained=True), 40: card(140, enabled=False),
                 46: card(146)}
        model = Model({'新版玩家军略配置': table}, (1, 1))
        self.assertEqual(model.run(eca.build_sampler({})['action']),
                         {1: {'技能编号': 2, '技能类型': 102},
                          2: {'技能编号': 46, '技能类型': 146}})
        self.assertEqual(model.bounds, [(1, 2), (1, 1)])
        self.assertFalse(table[2]['是否已抽取'])

    def test_sample_empty_or_exhausted_rolls_zero_times(self):
        for table in ({}, {1: card(101, obtained=True)}):
            model = Model({'新版玩家军略配置': table})
            self.assertEqual(model.run(eca.build_sampler({})['action']), {})
            self.assertEqual(model.bounds, [])

    def test_sample_is_uniform_and_bounded_without_replacement(self):
        table = {k: card(100 + k) for k in (1, 9, 11, 46)}
        freq = Counter()
        actions = eca.build_sampler({})['action']
        for rolls in product(range(1, 5), range(1, 4), range(1, 3)):
            model = Model({'新版玩家军略配置': table}, rolls)
            draw = model.run(actions)
            freq[tuple(r['技能编号'] for r in draw.values())] += 1
        self.assertEqual(len(freq), 24)
        self.assertEqual(set(freq.values()), {1})
        self.assertTrue(all(len(set(sequence)) == 3 for sequence in freq))

    def test_immediate_currency_targets_buyer_and_never_touches_other_cards(self):
        actions = eca.build_immediate_currency({})['action']
        for card_id, expected in ((20, 'OGgJIytDEfC5bJeSrLCpxb'), (19, 'QhneWCtDEfCIrpeSrLCpxa')):
            for amount in (30, 300):
                with self.subTest(card_id=card_id, amount=amount):
                    m = Model({'获卡玩家': 2, '新版卡牌编号': card_id}, (amount,))
                    m.run(actions)
                    self.assertEqual(m.currency, [[2, expected, float(amount)]])
                    self.assertEqual(m.bounds, [(30, 300)])
        m = Model({'获卡玩家': 2, '新版卡牌编号': 21})
        m.run(actions)
        self.assertEqual(m.currency, [])

    def test_draft_trigger_and_element_ids_do_not_alias(self):
        docs = [build({}) for build in eca.FUNCTIONS]
        self.assertEqual(len({d['func_id'] for d in docs}), len(docs))
        self.assertEqual(len({d['trigger_id'] for d in docs}), len(docs))
        ids = [n['element_id'] for doc in docs for n in eca.b.walk(doc) if 'element_id' in n]
        self.assertEqual(len(ids), len(set(ids)))

    def test_wave_damage_floor_start_retry_and_wave_11(self):
        actions = eca.build_wave_damage({})['action']
        for wave, start, delayed, expected in (
            (1, 0, False, 0), (8, 9, True, 0), (9, 9, False, 0.2),
            (10, 9, True, 0.4), (11, 9, True, 0.9), (11, 0, True, 0.3),
        ):
            for _ in range(2):
                m = Model({'当前波次': wave, '逐波增伤起始波': start, '持有十波后增伤': delayed})
                self.assertAlmostEqual(m.run(actions), expected)

    def test_wave_reward_factors_only_boost_fast_bonus_and_suppress_wood(self):
        actions = eca.build_reward_factor({})['action']
        keys = ('本波为最高档', '本波有快档加成', '本波有倍额奖励', '本项是木头', '本波停发木头')
        for highest, tier_bonus, doubled, wood, suppressed in product((False, True), repeat=5):
            values = (highest, tier_bonus, doubled, wood, suppressed)
            model = Model(dict(zip(keys, values)))
            expected = (1.5 if highest and tier_bonus else 1.0) * (2 if doubled else 1)
            self.assertEqual(model.run(actions), 0 if wood and suppressed else expected)


class PurchaseTest(unittest.TestCase):
    def market(self, rolls):
        catalog = {k: dict(card(a), 价格=10) for k, a in eca.PILOT_ABILITIES.items()}
        m = Model({}, rolls, catalog)
        m.invoke(eca.function_id(5), 1)
        m.balances[1, eca.GOLD] = 10
        return m

    def test_exact_quote_debit_award_stock_and_replay(self):
        m = self.market((1, 1, 30, 1, 300))
        quote = m.invoke(eca.function_id(6), 1)
        self.assertEqual([q['技能编号'] for q in quote.values()], [19, 20])
        self.assertEqual([q['价格'] for q in quote.values()], [10, 10])
        quote[1]['价格'] = 0  # The UI receives a copy, not ownership of the server quote.
        buy = eca.function_id(7)
        self.assertEqual(m.invoke(buy, 1, quote[1]['报价编号'], 1), 1)
        self.assertEqual(m.invoke(buy, 1, quote[1]['报价编号'], 2), 0)
        self.assertEqual(m.currency, [[1, eca.GOLD, -10.0], [1, eca.RESOURCES[19], 30.0]])
        m.balances[1, eca.GOLD] = 10
        next_quote = m.invoke(eca.function_id(6), 1)
        self.assertEqual(next_quote, {1: {'技能编号': 20, '技能类型': eca.PILOT_ABILITIES[20],
                                         '报价编号': 2, '价格': 10}})
        self.assertEqual(m.invoke(buy, 1, 2, 1), 1)
        self.assertEqual(m.balances[1, eca.GOLD], 300)
        self.assertEqual(m.invoke(eca.function_id(6), 1), {})

    def test_refresh_rejects_stale_click_and_stale_close(self):
        m = self.market((1, 1, 2, 1, 80))
        new_quote = eca.function_id(6)
        first = m.invoke(new_quote, 1)
        second = m.invoke(new_quote, 1)
        self.assertNotEqual(first[1]['技能编号'], second[1]['技能编号'])
        self.assertEqual(m.invoke(eca.function_id(7), 1, 1, 1), 0)
        m.invoke(eca.function_id(8), 1, 1)
        self.assertEqual(m.kv[1, eca.ACTIVE], 2)
        self.assertEqual(m.invoke(eca.function_id(7), 1, 2, 1), 1)
        self.assertEqual(m.balances[1, eca.GOLD], 80)

    def test_balance_rejection_preserves_quote_and_card(self):
        m = self.market((1, 1, 50))
        m.balances[1, eca.GOLD] = 9
        m.invoke(eca.function_id(6), 1)
        self.assertEqual(m.invoke(eca.function_id(7), 1, 1, 1), -1)
        self.assertEqual(m.kv[1, eca.ACTIVE], 1)
        self.assertFalse(m.kv[1, eca.CONFIG][19]['是否已抽取'])
        self.assertEqual(m.currency, [])
        m.balances[1, eca.GOLD] = 10
        self.assertEqual(m.invoke(eca.function_id(7), 1, 1, 1), 1)

    def test_scope_guards_phase_wave_player_cancel_and_new_run(self):
        m = self.market((1, 1, 2, 1))
        m.invoke(eca.function_id(6), 1)
        buy = eca.function_id(7)
        self.assertEqual(m.invoke(buy, 2, 1, 1), 0)
        self.assertEqual(m.invoke(buy, 1, 1, 3), 0)
        m.globals['当前游戏进程阶段'] = 2
        self.assertEqual(m.invoke(buy, 1, 1, 1), 0)
        m.globals['当前游戏进程阶段'] = 1
        m.globals['当前进程所在波次编号'] = 2
        self.assertEqual(m.invoke(buy, 1, 1, 1), 0)
        m.invoke(eca.function_id(8), 1, 1)
        m.invoke(eca.function_id(5), 1)
        m.invoke(eca.function_id(6), 1)
        self.assertEqual(m.kv[1, eca.ACTIVE], 2)
        self.assertEqual(m.invoke(buy, 1, 1, 1), 0)
        m.globals['镜像挑战模式'] = True
        self.assertEqual(m.invoke(buy, 1, 2, 1), 0)
        self.assertEqual(m.currency, [])

    def test_card_stock_is_per_player(self):
        m = self.market((1, 1, 30, 1, 1))
        m.invoke(eca.function_id(5), 2)
        m.invoke(eca.function_id(6), 1)
        self.assertEqual(m.invoke(eca.function_id(7), 1, 1, 1), 1)
        self.assertIn(19, [q['技能编号'] for q in m.invoke(eca.function_id(6), 2).values()])
        self.assertFalse(m.kv[2, eca.CONFIG][19]['是否已抽取'])
        self.assertFalse(m.catalog[19]['是否已抽取'])

    def test_first_valid_open_can_initialize_missing_player_config(self):
        catalog = {k: dict(card(a), 价格=10) for k, a in eca.PILOT_ABILITIES.items()}
        m = Model({}, (1, 1), catalog)
        quote = m.invoke(eca.function_id(6), 2)
        self.assertEqual([q['技能编号'] for q in quote.values()], [19, 20])
        self.assertEqual(m.kv[2, eca.SERIAL], 1)
        self.assertNotIn((1, eca.CONFIG), m.kv)


@unittest.skipUnless((eca.b.MAP / eca.UNIVERSE).is_file(), 'local Y3 source map not installed')
class PilotWiringTest(unittest.TestCase):
    def test_renderer_publishes_price_token_slot_and_click_only_uses_new_checkout(self):
        source = json.loads((eca.b.MAP / eca.UNIVERSE).read_bytes())
        unchanged = deepcopy(source)
        draft, ui_function = eca.build_pilot_ui(source, {})
        subs = draft['sub_trigger']
        renderer = subs['1029231331']
        choose = subs['520528613']
        self.assertEqual(renderer['action'][0]['args_list'][0]['sub_type'], eca.function_id(9))
        self.assertFalse(any(a.get('sub_type') == 'GET_CUS_EVENT_PARAM' for a in eca.b.walk(ui_function)))
        event, = (a for a in eca.b.walk(ui_function['action']) if a.get('action_type') == 'CREATE_UI_COMP_EVENT_EX_EX')
        self.assertEqual(event['args_list'][2]['args_list'], [eca.PILOT_CLICK])
        self.assertEqual(event['op_arg_enable'], [True, False])
        self.assertEqual(choose['event'][0]['args_list'][0]['args_list'][0]['args_list'], [eca.PILOT_CLICK])
        action = choose['action'][1]
        self.assertEqual(action['args_list'][0]['sub_type'], eca.function_id(7))
        self.assertEqual(action['call_rt_arg_idxes'], [0])
        self.assertEqual(action['args_list'][1]['arg_type'], 100002)
        for obsolete in ('799056695', '1005163318'):
            self.assertFalse(subs[obsolete]['enabled'])
            self.assertNotIn(int(obsolete), draft['action'][1]['args_list'][1]['args_list'])
        self.assertEqual(source, unchanged)

    def test_pilot_assets_resolve_both_card_rows_and_register_new_function_folder(self):
        assets = eca.build_pilot_assets(eca.b.MAP)
        table = assets[eca.PILOT_TABLE]
        self.assertEqual(table['tid'], eca.PILOT_TID)
        fields, _, *rows = table['table_data']['data']
        self.assertEqual([int(row[0]) for row in rows], [19, 20])
        for row in rows:
            asset = assets[f'editor_table/abilityall/{row[1]}.json']
            self.assertEqual(asset['key'], row[1])
            self.assertEqual(asset['kv'], {})
            self.assertIn(str(asset['description']), assets['zhlanguage.json'])
            self.assertEqual(row[fields.index('价格')], '10')
        self.assertIn('实验羁绊军略.folder', assets['global_trigger/function/new/index.txt'])
        d = assets[eca.PILOT_SHORTCUT]
        self.assertTrue(d['enabled'])
        self.assertEqual(d['event'][0]['event_type'], 'KEYBOARD_KEY_DOWN_EVENT')
        self.assertEqual(d['event'][0]['args_list'][0]['args_list'], [32])
        self.assertEqual(d['action'][1]['args_list'][0]['sub_type'], eca.function_id(9))
        self.assertNotIn(411075303, assets[eca.CHEAT]['action'])
        self.assertIn(Path(eca.PILOT_SHORTCUT).name, assets['global_trigger/trigger/UI/index.txt'])


if __name__ == '__main__':
    unittest.main()
