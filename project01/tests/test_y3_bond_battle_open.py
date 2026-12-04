"""Verify the experimental opening window, without an editor or engine."""

import unittest

from test_y3_bond_combined_stage import UnitModel, stage


opening = stage.battle_open
buffs = stage.opening_buffs
FID = stage.eca.function_id


class OpeningModel(UnitModel):
    def __init__(self, card=46):
        super().__init__(card)
        self.globals['装备战斗场次序号'] = 10
        self.handles = {}
        self.kills = []
        self.buffs = set()
        self.buff_applications = []
        self.globals['玩家队伍'] = ['a', 'b', 'down']
        self.globals['敌人队伍'] = ['npc', 'future']
        self.units.update({
            'npc': dict(tags={'AI单位'}, alive=True, owner=31),
            'future': dict(tags={'AI单位'}, alive=True, owner=31),
            'dead_troop': dict(tags=set(), alive=False, hp=0, ratio=0),
        })
        self.units['soldier'].update(hp=30, ratio=0)
        self.units['down'].update(hp=1, ratio=0)
        self.kv['a', '带领小队'] = ['soldier', 'dead_troop']
        self.kv['npc', '敌人单位信息表编号'] = 1
        self.kv['future', '敌人单位信息表编号'] = 2
        self.globals['敌人单位信息-表'] = {
            1: {'归属波次': 5, '单位': 'npc'}, 2: {'归属波次': 6, '单位': 'future'},
        }
        for n, build in opening.FUNCTIONS.items():
            self.functions[FID(n)] = build({})
        self.functions[FID(29)] = buffs.team_buffs({})

    def value(self, expr):
        op, args = expr['sub_type'], expr['args_list']
        if op == 'GET_NEW_TIMER_KV':
            return self.kv[tuple(map(self.value, args))]
        if op == 'GET_TIMER_REMAINING_TIME':
            return self.handles[self.value(args[0])]
        if op == stage.recruit.INDEX:
            return 1
        if op == 14 and expr['arg_type'] == 100026:
            return self.globals[self.name(expr)]
        if op == 'GET_UNIT_GROUP_KV':
            return self.kv[tuple(map(self.value, args))]
        return super().value(expr)

    def test(self, expr):
        if expr['condition_type'] == 'IS_TIMER_VALID':
            return self.value(expr['args_list'][0]) in self.handles
        if expr['condition_type'] == 'TYPE_IS_EXIST' and expr['args_list'][0]['arg_type'] == 100026:
            return isinstance(self.value(expr['args_list'][0]), list)
        if expr['condition_type'] in ('ROLE_IN_GROUP', 'UNIT_IN_GROUP'):
            member, group = map(self.value, expr['args_list'])
            return member in group
        return super().test(expr)

    def run(self, actions):
        for a in actions:
            if a['action_type'] == 'RUN_ONCE_TIMER':
                ref, duration, callback = a['args_list']
                assert a['local_var']['items'] == [{}, {}]
                assert 'CURRENT_EXPIRED_TIMER' in str(callback)
                handle = len(self.handles) + 1
                self.handles[handle] = self.value(duration)
                self.values[self.name(ref)] = handle
            elif a['action_type'] == 'KILL_UNIT':
                killed, killer = map(self.value, a['args_list'])
                self.units[killed]['alive'] = False
                self.kills.append((killed, killer))
                self.invoke(FID(27), killer, killed)
            elif a['action_type'] == 'ADD_MODIFIER':
                target, key = map(self.value, a['args_list'])
                duration = self.value(a['op_arg'][2])
                self.buffs.add((target, key))
                self.buff_applications.append((target, key, duration))
            elif a['action_type'] == 'REMOVE_BUFF_TYPE':
                self.buffs.discard(tuple(map(self.value, a['args_list'])))
            else:
                super().run([a])
        return self.result


class OpeningRulesTest(unittest.TestCase):
    def test_shield_and_attack_speed_are_team_scoped_and_clear_only_own_buffs(self):
        model = OpeningModel()
        for n in (41, 45):
            model.values['新版卡牌编号'] = n
            model.run(stage.award_function({})['action'])
        old_shield = ('a', 134274812)
        model.buffs.add(old_shield)
        model.invoke(FID(29), True)
        self.assertEqual(model.buffs, {old_shield})
        model.globals['当前游戏进程阶段'] = 2
        model.invoke(FID(29), True)
        expected = {(unit, v[1], 5.0) for unit in ('a', 'b', 'soldier') for v in buffs.BUFFS.values()}
        self.assertEqual(set(model.buff_applications), expected)
        model.invoke(FID(29), False)
        self.assertEqual(model.buffs, {old_shield})
        model.invoke(FID(29), True)
        self.assertEqual(len(model.buff_applications), 6)
        model.globals['当前进程所在波次编号'] += 1
        model.invoke(FID(29), True)
        self.assertEqual(len(model.buff_applications), 12)

    def test_timer_band_is_only_current_combat_and_only_once_per_wave(self):
        model = OpeningModel()
        model.run(stage.award_function({})['action'])
        bonus = lambda: model.invoke(FID(26), 1)
        start = lambda: model.invoke(FID(25))
        model.kv[1, opening.WAVE] = 0
        start()
        self.assertEqual(model.handles, {})
        self.assertEqual(bonus(), 0)
        model.globals['当前游戏进程阶段'] = 2
        start()
        start()
        self.assertEqual(model.handles, {1: 5})
        self.assertEqual(bonus(), 20)
        model.globals['当前游戏进程阶段'] = 1
        self.assertEqual(bonus(), 0)
        model.globals['装备战斗场次序号'] += 1
        model.globals['当前游戏进程阶段'] = 2
        start()
        self.assertEqual(model.handles, {1: 5})
        self.assertEqual(bonus(), 0)
        model.globals['当前进程所在波次编号'] += 1
        model.globals['装备战斗场次序号'] += 1
        start()
        self.assertEqual(model.handles, {1: 5, 2: 5})
        self.assertEqual(bonus(), 20)
        self.assertEqual(model.invoke(FID(26), 2), 0)
        model.handles[2] = 0.0
        self.assertEqual(bonus(), 0)
        del model.handles[2]
        self.assertEqual(bonus(), 0)

    def test_first_enemy_leader_kill_heals_living_team_once_per_wave(self):
        model = OpeningModel(44)
        model.run(stage.award_function({})['action'])
        model.globals['当前游戏进程阶段'] = 2
        model.invoke(FID(27), 'a', 'soldier')
        self.assertEqual(model.units['a']['hp'], 60)
        model.invoke(FID(27), 'soldier', 'npc')
        model.invoke(FID(27), 'a', 'npc')
        self.assertEqual(model.kv[1, opening.HEAL_WAVE], 5)
        self.assertEqual(model.units['a']['hp'], 85)
        self.assertEqual(model.units['down']['hp'], 1)
        self.assertEqual(model.units['soldier']['hp'], 50)
        self.assertEqual(model.units['dead_troop']['hp'], 0)
        model.globals['当前进程所在波次编号'] = 6
        model.invoke(FID(27), 'a', 'future')
        self.assertEqual(model.units['a']['hp'], 110)

    def test_opening_kill_uses_10_percent_roll_and_filters_to_live_current_leaders(self):
        model = OpeningModel(40)
        model.rolls = iter((1, 1, 2))
        model.run(stage.award_function({})['action'])
        model.kv[1, opening.HEAL_BOUGHT] = 1
        model.globals['当前游戏进程阶段'] = 2
        model.invoke(FID(28))
        model.invoke(FID(28))
        self.assertEqual(model.kills, [('npc', 'b')])
        self.assertEqual(model.bounds, [(1, 10), (1, 1)])
        self.assertTrue(model.units['future']['alive'])
        self.assertEqual(model.units['a']['hp'], 85)
        model.globals['当前进程所在波次编号'] = 6
        model.invoke(FID(28))
        model.invoke(FID(28))
        self.assertEqual(model.bounds, [(1, 10), (1, 1), (1, 10)])
        self.assertEqual(len(model.kills), 1)


if __name__ == '__main__':
    unittest.main()
