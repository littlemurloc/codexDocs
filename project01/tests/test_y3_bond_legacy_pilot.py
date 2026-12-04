"""Check the native market reuse against the installed donor map."""

from copy import deepcopy
from pathlib import Path
import sys
import unittest


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import y3_bond_legacy_pilot as pilot
from test_y3_bond_experiment_eca import Model


class BreakLoop(Exception):
    pass


class LegacyModel(Model):
    def __init__(self, rows, ability, coins, debit=True):
        super().__init__({'指定军略卡牌': ability, '指定玩家': 1, '是否直接扣款': debit,
                          '军令卡牌base-表': rows, 'result': 0})
        self.balances[1, pilot.eca.GOLD] = coins

    def value(self, expr):
        t, a = expr['sub_type'], expr['args_list']
        if t == 'VARIABLE' and a[0].get('items', [''])[0] == 'TABLE':
            return self.values[self.name(expr)]
        if t == 'GET_STRING_TABLE_VAR_ND':
            table, row, field = map(self.value, a)
            return table[row][field]
        return super().value(expr)

    def test(self, expr):
        name, args = expr['condition_type'], expr['args_list']
        if name == 'AND':
            return all(self.test(a) for a in args[0]['args_list'])
        if name == 'ABILITY_COMPARE':
            return self.value(args[0]) == self.value(args[2])
        if name == 'STRING_COMPARE':
            lhs, op, rhs = map(self.value, args)
            return lhs != rhs if op == '!=' else lhs == rhs
        return super().test(expr)

    def run(self, actions):
        for a in actions:
            kind, args = a['action_type'], a['args_list']
            if kind == 'TRAVERSE_TABLE_NEW':
                try:
                    for self.row in self.value(args[0]):
                        self.run(args[1]['args_list'])
                except BreakLoop:
                    pass
            elif kind == 'BREAK_LOOP':
                raise BreakLoop
            elif kind != 'DISPLAY_INFO_TO_PLAYER':
                super().run([a])
        return self.result


@unittest.skipUnless((pilot.b.MAP / pilot.eca.UNIVERSE).is_file(), 'local Y3 source map not installed')
class LegacyPilotTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = pilot.b.MAP
        cls.payload = pilot.build_payload(cls.source)

    def test_native_d_key_renderer_sampler_and_purchase_remain_registered(self):
        baseline = pilot.read(self.source / pilot.eca.UNIVERSE)
        doc = self.payload[pilot.eca.UNIVERSE]
        self.assertEqual(doc['sub_trigger']['520528613'], baseline['sub_trigger']['520528613'])
        self.assertEqual(doc['sub_trigger']['991163128'], baseline['sub_trigger']['991163128'])
        original = baseline['sub_trigger']['1029231331']['action'][1]
        self.assertEqual(doc['sub_trigger']['1029231331']['action'][1], original)
        root = self.payload[pilot.eca.CHEAT]
        self.assertIn(411075303, root['action'])
        self.assertEqual(root, pilot.read(self.source / pilot.eca.CHEAT))
        self.assertEqual(self.payload[pilot.UI_INDEX], pilot.read(self.source / pilot.UI_INDEX))
        registry = doc['action'][1]['args_list'][1]['args_list']
        self.assertEqual(registry, [1029231331, 520528613, 991163128])
        self.assertNotIn(pilot.eca.PILOT_SHORTCUT, self.payload)

    def test_base_table_changes_only_to_valid_pilot_rows(self):
        doc = self.payload[pilot.eca.UNIVERSE]
        tbl = doc['action'][0]['args_list'][1]['args_list'][0]['args_list'][1]['args_list'][0]
        self.assertEqual(tbl['args_list'], [self.payload[pilot.eca.PILOT_TABLE]['tid']])
        for r in self.payload[pilot.eca.PILOT_TABLE]['table_data']['data'][2:]:
            self.assertEqual(r[2], pilot.PILOT_KIND)
            self.assertEqual(r[6], '独立')
            self.assertEqual(r[7:9], ['true', 'false'])
            self.assertEqual(r[11], '10')
            self.assertIn(f'editor_table/abilityall/{r[1]}.json', self.payload)

    def test_native_debit_checks_whether_new_card_is_available(self):
        ability = pilot.eca.PILOT_ABILITIES[19]
        row = {'技能类型': ability, '是否解锁': True, '是否已抽取': False, '价格': 10,
               '升级机制': pilot.PILOT_KIND}
        checks = self.payload[pilot.PURCHASE_CHECK]['action']
        for flags, coins, chosen, debit, expected, charge in (
            ({}, 10, ability, True, True, 10),
            ({}, 10, ability, False, True, 0),
            ({}, 9, ability, True, False, 0),
            ({'是否已抽取': True}, 100, ability, True, False, 0),
            ({'是否解锁': False}, 100, ability, True, False, 0),
            ({}, 100, 0, True, False, 0),
        ):
            model = LegacyModel({19: dict(row, **flags)}, chosen, coins, debit)
            self.assertEqual(model.run(checks), expected)
            self.assertEqual(model.balances[1, pilot.eca.GOLD], coins - charge)

    def test_new_award_exits_before_old_set_progression(self):
        original = pilot.read(self.source / pilot.GRANT)
        patched = self.payload[pilot.GRANT]
        decision = patched['action'][1]
        self.assertEqual(decision['args_list'][2]['args_list'], original['action'][1:])
        self.assertIn(pilot.PILOT_KIND, str(decision['args_list'][0]))
        success, = decision['args_list'][1]['args_list']
        self.assertEqual(success['args_list'][0]['args_list'][0]['condition_type'], 'TYPE_IS_EXIST')
        award, = success['args_list'][1]['args_list']
        self.assertEqual(award['args_list'][0]['sub_type'], pilot.eca.function_id(2))
        for doc in (patched, self.payload[pilot.PURCHASE_CHECK]):
            ids = [n['element_id'] for n in pilot.b.walk(doc) if 'element_id' in n]
            baseline = original if doc is patched else pilot.read(self.source / pilot.PURCHASE_CHECK)
            legacy_ids = [n['element_id'] for n in pilot.b.walk(baseline) if 'element_id' in n]
            self.assertLessEqual(len(ids) - len(set(ids)), len(legacy_ids) - len(set(legacy_ids)))

    def test_retired_parallel_market_is_not_in_payload(self):
        self.assertEqual(self.payload[pilot.NEW_INDEX], {Path(pilot.DISPATCH).name: 0})
        self.assertTrue(set(pilot.RETIRED).isdisjoint(self.payload))
        self.assertEqual(pilot.build_universe(deepcopy(pilot.read(self.source / pilot.eca.UNIVERSE))),
                         self.payload[pilot.eca.UNIVERSE])

    def test_cross_map_table_resources_follow_runtime_tid_without_changing_original_tables(self):
        market = self.payload[pilot.eca.UNIVERSE]
        resources = pilot.build_table_resources(self.source, market)
        formal = self.source.parents[1]
        for level in pilot.PILOT_LEVELS:
            base = f'maps/{level}/'
            groups = resources[base + pilot.TABLE_GROUPS]
            self.assertEqual(pilot.pilot_registrations(groups), [Path(pilot.eca.PILOT_TABLE).stem])
            self.assertNotIn(base + 'tables/军令卡牌技能表.json', resources)
            before = pilot.read(formal / base / pilot.TABLE_GROUPS)
            if level == 'map3':
                group = next(g for g in groups if g.get('name') == 'new')
                group['group'].pop()
            else:
                groups.pop()
            self.assertEqual(groups, before)
        entry_desc = resources['maps/EntryMap/' + pilot.DESCRIPTION]['table_data']['data']
        original = pilot.read(formal / 'maps/EntryMap' / pilot.DESCRIPTION)['table_data']['data']
        self.assertEqual(entry_desc[:-2], original)
        self.assertEqual({r[1] for r in entry_desc[-2:]}, set(pilot.eca.PILOT_ABILITIES.values()))

    def test_offline_gate_rejects_bad_table_delivery_states(self):
        market = self.payload[pilot.eca.UNIVERSE]
        tid = pilot.market_table_id(market)
        good = pilot.build_table_resources(self.source, market)
        key = 'maps/EntryMap/' + pilot.eca.PILOT_TABLE
        missing_table = dict(good)
        missing_table.pop(key)
        missing_registration = dict(good, **{'maps/map3/' + pilot.TABLE_GROUPS: []})
        wrong_id = deepcopy(good)
        wrong_id[key]['tid'] = pilot.LEGACY_BASE_TID
        wrong_rows = deepcopy(good)
        wrong_rows[key]['table_data']['data'][2][11] = '20'
        for files, message in ((missing_table, 'missing pilot table'), (missing_registration, 'registration'),
                               (wrong_id, 'table ID differs'), (wrong_rows, 'data differs')):
            with self.subTest(reason=message), self.assertRaisesRegex(ValueError, message):
                pilot.validate_tables(files, tid)
        with self.assertRaisesRegex(ValueError, 'Market source references'):
            pilot.validate_tables(good, pilot.LEGACY_BASE_TID)


if __name__ == '__main__':
    unittest.main()
