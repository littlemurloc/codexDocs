"""Cover normal and skipped victory using the actual generated action trees."""

from copy import deepcopy
import unittest

from test_y3_bond_combined_stage import AwardModel, UnitModel, stage


skip = stage.skip
FID = stage.eca.function_id


class SkipModel(UnitModel):
    def __init__(self, source, wave, mirror=False):
        super().__init__()
        self.globals.update({'当前进程所在波次编号': wave, '镜像挑战模式': mirror, '局内招募_正式关卡': True,
                             '敌人单位信息-表': {1: {'归属波次': wave, '单位': 'a', '是否击杀': False},
                                               2: {'归属波次': wave + 1, '单位': 'b', '是否击杀': False}}})
        self.functions[FID(23)] = skip.victory_function({}, source)
        self.functions[FID(24)] = skip.attempt_skip({}, stage.KEYS[17])
        self.kv[1, skip.ARMED] = wave
        self.kv[1, stage.KEYS[17]] = 1
        self.events = []
        self.rewards = []
        self.pvp_progress = []
        self.removed = []

    def value(self, expr):
        op = expr['sub_type']
        if op == skip.REWARD:
            self.rewards.append((self.globals['当前进程所在波次编号'], self.value(expr['args_list'][0])))
            return None
        if op == 'a06f2aed9ba411f1960abbedd4def87d':
            self.pvp_progress.append(tuple(map(self.value, expr['args_list'])))
            return None
        if op == 'GET_CLIENT_ROLE':
            return 1
        return super().value(expr)

    def run(self, actions):
        for a in actions:
            op, p = a['action_type'], a['args_list']
            if op == 'SEND_CUSTOM_EVENT':
                self.events.append(tuple(map(self.value, p)))
            elif op == 'DELETE_UNIT':
                unit = self.value(p[0])
                self.removed.append(unit)
                self.units.pop(unit)
            elif op == 'SET_VARIABLE' and p[0]['args_list'][0]['items'] == ['INTEGER', '当前进程所在波次编号']:
                self.globals['当前进程所在波次编号'] = self.value(p[1])
            else:
                super().run([a])
        return self.result


class SkipTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = stage.market.read(stage.b.MAP / stage.PHASE_PATH)

    def test_card_arms_only_following_wave(self):
        model = AwardModel(18)
        model.run(stage.award_function({})['action'])
        self.assertEqual(model.kv[1, skip.ARMED], 6)

    def test_skip_consumes_once_completes_native_victory_and_keeps_future_enemies(self):
        for wave, expected_phase in ((3, 1), (4, 3)):
            with self.subTest(wave=wave):
                model = SkipModel(self.source, wave)
                self.assertTrue(model.invoke(FID(24), 4))
                self.assertEqual(model.kv[1, skip.ARMED], 0)
                self.assertEqual(model.kv[1, stage.KEYS[17]], 0)
                self.assertFalse(model.invoke(FID(24), 4))
                self.assertEqual(model.rewards, [(wave, 0), (wave, skip.SKIP_REWARD_OP)])
                self.assertEqual(model.pvp_progress, [(False, wave / 4, 1)])
                self.assertEqual(model.removed, ['a'])
                self.assertEqual(model.events, [(1646669129, expected_phase)])
                self.assertIn('b', model.units)
                self.assertEqual(model.globals['当前进程所在波次编号'], wave + 1)
                self.assertEqual(model.globals['当前游戏进程阶段'], 1)

    def test_mirror_and_incorrect_wave_do_not_consume_skip(self):
        model = SkipModel(self.source, 2, mirror=True)
        self.assertFalse(model.invoke(FID(24), 4))
        self.assertEqual(model.kv[1, skip.ARMED], 2)
        model.globals['镜像挑战模式'] = False
        model.globals['当前进程所在波次编号'] = 1
        self.assertFalse(model.invoke(FID(24), 4))
        self.assertEqual(model.removed, [])
        self.assertEqual(model.rewards, [])

    def test_normal_victory_preserves_native_action_shapes(self):
        built = skip.victory_function({}, self.source)['action']
        old = skip.actions(skip.node(self.source['sub_trigger'][skip.VICTORY], skip.VICTORY_IF))
        natural = deepcopy(skip.actions(built[0], passed=False) + built[1:])
        expected = deepcopy(old)
        for items in (natural, expected):
            for n in stage.b.walk(items):
                n.pop('element_id', None)
        self.assertEqual(natural, expected)
        model = SkipModel(self.source, 3)
        model.invoke(FID(23), 4, False)
        self.assertEqual(model.rewards, [(3, 1)])
        self.assertEqual(model.events, [(1646669129, 1)])
        self.assertEqual(model.kv[1, skip.ARMED], 3)


if __name__ == '__main__':
    unittest.main()
