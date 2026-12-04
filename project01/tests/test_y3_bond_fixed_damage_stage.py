"""Offline model of the generated damage helper and its native integration."""

from pathlib import Path
import sys
import unittest


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import y3_bond_fixed_damage_stage as fixed
from test_y3_bond_experiment_eca import Model


class DamageModel(Model):
    def __init__(self):
        super().__init__({'伤害来源单位': 101})
        self.owner = {101: 1, 102: 1, 201: 2}
        self.tags = {}
        self.units = {101, 102, 201}
        self.kv = {(1, fixed.READY): True}
        self.pools = {1: {}, 2: {}}
        self.actions = fixed.bonus_function({})['action']

    def value(self, expr):
        t, a = expr['sub_type'], expr['args_list']
        if t == 11 and expr['arg_type'] == 100006:
            return self.values[self.name(expr)]
        if t == 'OWNER_PLAYER':
            return self.owner.get(self.value(a[0]))
        if t == 'VARIABLE' and a[0].get('items') == ['TABLE', '军令卡牌base-表']:
            return self.pools[self.value(a[1])]
        if t == '9384d061198e11ef967be8c829c05699':
            return self.value(a[0]) or 0
        if t in ('GET_BOOLEAN_KV', 'GET_UNIT_ENTITY_KV'):
            return self.kv.get(tuple(map(self.value, a)), False)
        return super().value(expr)

    def test(self, expr):
        t, a = expr['condition_type'], expr['args_list']
        if t == 'UNIT_HAS_TAG':
            unit, tag = map(self.value, a)
            return tag in self.tags.get(unit, set())
        if t == 'ROLE_IN_GROUP':
            self.assert_player_group_arg(a[1])
            return self.value(a[0]) in self.pools
        if t == 'TYPE_IS_EXIST':
            value = self.value(a[0])
            return value in (self.units if a[0]['arg_type'] == 100006 else self.pools)
        return super().test(expr)

    @staticmethod
    def assert_player_group_arg(node):
        assert node['args_list'][0]['items'] == ['PLAYER_GROUP', 'playerList']

    def held(self, *cards):
        self.pools[1] = {card: {'是否已抽取': True} for card in cards}

    def hit(self, who=101):
        self.values['伤害来源单位'] = who
        return self.run(self.actions)


class DamageTest(unittest.TestCase):
    def test_four_factions_match_only_own_hero_and_held_card(self):
        for card, faction in enumerate(fixed.FACTIONS, 1):
            m = DamageModel()
            m.tags[101] = {'仆从伙伴', faction}
            for candidate in range(1, 5):
                m.held(candidate)
                self.assertEqual(m.hit(), 10 if candidate == card else 0)
            m.held(card)
            m.tags[101].remove('仆从伙伴')
            self.assertEqual(m.hit(), 0)

    def test_rank_boundaries_and_additive_overlap_without_repeated_changes(self):
        m = DamageModel()
        m.tags[101] = {'仆从伙伴', '蜀国'}
        m.held(1, 5, 6, 7, 8)
        for rank in range(1, 10):
            m.kv[101, '归属阵型编号'] = rank
            m.held(1, 5 + (rank - 1) // 3)
            for _ in range(3):
                self.assertEqual(m.hit(), 30)
            m.held(1, 5 + ((rank - 1) // 3 + 1) % 3)
            self.assertEqual(m.hit(), 10)
        del m.kv[101, '归属阵型编号']
        m.held(1, 5, 6, 7)
        self.assertEqual(m.hit(), 10)
        for rank in (0, 10):
            m.kv[101, '归属阵型编号'] = rank
            self.assertEqual(m.hit(), 10)

    def test_actual_soldier_mappings_no_hero_or_double_footman(self):
        for tags, expected_card in (
            ({'盾兵'}, 8), ({'骑兵'}, 9), ({'弓兵'}, 10),
            ({'刀兵'}, 11), ({'枪兵'}, 11), ({'刀兵', '枪兵'}, 11),
        ):
            m = DamageModel()
            m.tags[102] = tags | {'蜀国'}
            m.kv[102, '所属英雄'] = 101
            m.kv[102, '归属阵型编号'] = 1
            for card in range(8, 12):
                m.held(1, 5, card)
                self.assertEqual(m.hit(102), 20 if card == expected_card else 0)
            del m.kv[102, '所属英雄']
            self.assertEqual(m.hit(102), 0)

    def test_owner_not_ready_or_unknown_returns_zero_without_touching_other_player(self):
        m = DamageModel()
        m.tags[201] = {'仆从伙伴', '蜀国'}
        m.tags[101] = m.tags[201]
        m.held(1)
        self.assertEqual(m.hit(201), 0)
        self.assertEqual(m.hit(999), 0)
        m.kv[1, fixed.READY] = False
        self.assertEqual(m.hit(), 0)
        m.kv[1, fixed.READY] = True
        m.pools[1][1]['是否已抽取'] = False
        self.assertEqual(m.hit(), 0)


@unittest.skipUnless((fixed.b.MAP / fixed.DAMAGE_TRIGGER).is_file(), 'local Y3 source map not installed')
class NativeStageTest(unittest.TestCase):
    def test_only_new_damage_expression_is_different(self):
        original = fixed.market.read(fixed.b.MAP / fixed.DAMAGE_TRIGGER)
        after = fixed.hook_damage(original)
        calls = [n for n in fixed.b.walk(after) if n.get('sub_type') == fixed.BONUS_FID]
        self.assertEqual(len(calls), 1)
        n, = [n for n in fixed.b.walk(after) if n.get('element_id') == 1404961588000053]
        n['args_list'][1] = n['args_list'][1]['args_list'][0]
        self.assertEqual(after, original)

    def test_project_has_only_implemented_cards_and_current_market_stays_intact(self):
        payload = fixed.build_project(fixed.b.MAP)
        table = payload['maps/map3/' + fixed.eca.PILOT_TABLE]
        rows = table['table_data']['data'][2:]
        self.assertEqual([int(row[0]) for row in rows], [*range(1, 12), 19, 20])
        self.assertEqual(table, payload['maps/EntryMap/' + fixed.eca.PILOT_TABLE])
        base = fixed.market.build_payload(fixed.b.MAP)
        for key in (fixed.market.PURCHASE_CHECK, fixed.eca.CHEAT):
            self.assertEqual(payload['maps/map3/' + key], base[key])
        new_market = payload['maps/map3/' + fixed.eca.UNIVERSE]
        self.assertEqual(new_market['sub_trigger'], base[fixed.eca.UNIVERSE]['sub_trigger'])
        for card, ability in fixed.ABILITY_IDS.items():
            for level in fixed.market.PILOT_LEVELS:
                desc = payload[f'maps/{level}/{fixed.market.DESCRIPTION}']['table_data']['data']
                self.assertTrue(any(row[1] == ability for row in desc[2:]))


if __name__ == '__main__':
    unittest.main()
