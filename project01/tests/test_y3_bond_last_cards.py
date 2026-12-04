"""Regression cases for quoted extras and final damage protections."""

import unittest

from test_y3_bond_battle_open import OpeningModel
from test_y3_bond_recruitment import RecruitModel, stage


extra, bundle, guards = stage.extra_pick, stage.bundle, stage.guards
FID = stage.eca.function_id


class QuoteModel(RecruitModel):
    def __init__(self):
        super().__init__()
        self.offer = {1: {'单位类型': 101}, 2: {'单位类型': 102}, 3: {'单位类型': 103}}
        self.shown, self.granted = [], []
        self.ui = None
        self.available_capacity = 3
        self.fail = set()
        self.base = {n: {'技能类型': stage.CARDS[n], '升级机制': stage.market.PILOT_KIND,
                         '是否已抽取': n == 29, '是否解锁': True} for n in (17, 29, 38, 46)}
        self.kv[1, bundle.SNAPSHOT] = {idx: {'技能编号': n, '技能类型': stage.CARDS[n]}
                                      for idx, n in enumerate((29, 17, 38), 1)}
        self.kv[1, bundle.WAVE] = self.globals['当前进程所在波次编号']
        self.functions[FID(30)] = extra.keep_offer({})
        for n, build in bundle.FUNCTIONS.items():
            self.functions[FID(n)] = build({})

    def value(self, val):
        op, args = val['sub_type'], val['args_list']
        if op == 'GET_UI_PREFAB_CHILD_BY_PATH':
            return self.value(args[1])
        if op == 'FOR_EACH_UI_COMP':
            return self.ui
        if op in ('VARIABLE', 2) and args and isinstance(args[0], dict) and 'items' in args[0]:
            items = args[0]['items']
            if len(items) == 2:
                fields = {'首将招募_待选武将表': self.offer, '首将招募_当前弹窗': 'panel',
                          '选择框-控件': 'highlight', '军令卡牌base-表': self.base}
                if items[1] in fields:
                    return fields[items[1]]
        if op == 6 and len(args) > 1 and self.name(val) == '玩家卡牌背包格子上限':
            return 16
        if op == bundle.AT_CAP:
            return (16 - self.available_capacity) >= self.value(args[1])
        if op == 'GET_ABILITY_CONF_STR_ATTR':
            return str(self.value(args[0]))
        if op == 'STR_JOIN':
            return ''.join(map(self.value, args))
        if op == bundle.GRANT:
            actor, ability = map(self.value, args)
            key = next(n for n, row in self.base.items() if row['技能类型'] == ability)
            assert self.kv[actor, bundle.FREE_ROW] == key
            self.granted.append(key)
            if key not in self.fail:
                self.base[key]['是否已抽取'] = True
                self.available_capacity -= 1
            return
        if op in ('GET_STRING_TABLE_VAR_ND',):
            tbl, key, field = map(self.value, args)
            return tbl[key][field]
        return super().value(val)

    def test(self, expr):
        args = expr['args_list']
        if expr['condition_type'] == 'TYPE_IS_EXIST' and args[0]['arg_type'] == 1001558:
            return self.value(args[0]) == 'panel'
        if expr['condition_type'] == 'STRING_COMPARE':
            a, op, b = map(self.value, args)
            return (a == b) if op == '==' else (a != b)
        if expr['condition_type'] == 'INTEGER_COMPARE' and self.value(args[1]) == '!=':
            return self.value(args[0]) != self.value(args[2])
        return super().test(expr)

    def run(self, actions):
        for a in actions:
            op, args = a['action_type'], a['args_list']
            if op == 'SET_VARIABLE' and args[0]['arg_type'] == 100028:
                self.flags[self.name(args[0])] = self.value(args[1])
            elif op == 'ITER_UI_COMP_DO':
                for self.ui in ('row-1', 'row-2', 'row-3'):
                    self.run(args[2]['args_list'])
            elif op in ('SET_UI_COMP_ENABLE', 'SET_UI_COMP_VISIBLE', 'SET_UI_COMP_TEXT'):
                self.shown.append((op, *map(self.value, args)))
            else:
                super().run([a])
        return self.result


class GuardsModel(OpeningModel):
    def __init__(self):
        super().__init__()
        self.globals['当前游戏进程阶段'] = 2
        self.rescue_instances = []
        self.allow_buff = True
        for n, build in guards.FUNCTIONS.items():
            self.functions[FID(n)] = build({})

    def value(self, val):
        if val['arg_type'] == 100076 and val['sub_type'] == 11:
            return self.values[self.name(val)]
        if val['sub_type'] == 'ADD_MODIFIER':
            hero, key = map(self.value, val['args_list'])
            self.assert_buff(hero, key, self.value(val['op_arg'][2]))
            if self.allow_buff:
                self.rescue_instances.append(hero)
                return len(self.rescue_instances)
            return None
        return super().value(val)

    def assert_buff(self, hero, key, duration):
        assert hero in self.units and key == guards.PROTECT_BUFF and duration == 5

    def test(self, expr):
        if expr['condition_type'] == 'TYPE_IS_EXIST' and expr['args_list'][0]['arg_type'] == 100076:
            return self.value(expr['args_list'][0]) is not None
        if expr['condition_type'] in ('FLOAT_COMPARE', 'INTEGER_COMPARE') and self.value(expr['args_list'][1]) == '<':
            return self.value(expr['args_list'][0]) < self.value(expr['args_list'][2])
        return super().test(expr)

    def run(self, actions):
        for a in actions:
            if a['action_type'] == 'SET_CUR_HP':
                hero, life = map(self.value, a['args_list'])
                self.units[hero]['hp'] = life
            else:
                super().run([a])
        return self.result


class LastCardsTest(unittest.TestCase):
    def test_extra_pick_keeps_same_remaining_slots_and_only_one_free_selection(self):
        model = QuoteModel()
        model.kv[1, extra.PENDING] = 1
        self.assertFalse(model.invoke(FID(30), 1, 1, 101))
        self.assertTrue(model.invoke(FID(30), 1, 2, 101))
        self.assertEqual(model.offer, {1: {'单位类型': 0}, 2: {'单位类型': 102}, 3: {'单位类型': 103}})
        self.assertIn(('SET_UI_COMP_VISIBLE', 1, False, 'row-1'), model.shown)
        self.assertEqual(model.flags['首将招募_报价徽章'], 0)
        self.assertFalse(model.invoke(FID(30), 1, 2, 102))

    def test_full_display_allows_bundle_and_retries_only_exact_original_gift(self):
        model = QuoteModel()
        buying = lambda: model.invoke(FID(31), 1, stage.CARDS[29])
        self.assertTrue(buying())
        model.available_capacity = 0
        self.assertTrue(buying())
        self.assertTrue(model.invoke(FID(31), 1, stage.CARDS[17]))
        model.kv[1, bundle.WAVE] -= 1
        self.assertFalse(buying())
        model.kv[1, bundle.WAVE] += 1
        model.fail.add(38)
        model.invoke(FID(32), 1, True)
        self.assertEqual(model.granted, [17, 38])
        model.kv[1, bundle.SNAPSHOT] = {1: {'技能编号': 46, '技能类型': stage.CARDS[46]}}
        model.fail.clear()
        model.invoke(FID(32), 1, False)
        model.invoke(FID(32), 1, False)
        self.assertEqual(model.granted, [17, 38, 38])
        self.assertEqual(model.kv[1, bundle.FREE_ROW], 0)
        self.assertFalse(model.base[46]['是否已抽取'])
        self.assertEqual(model.currency, [])

    def test_overflow_grant_records_ownership_and_dispatches_without_creating_an_ability(self):
        model = QuoteModel()
        d = stage.build_project(stage.b.MAP)['maps/map3/' + stage.market.GRANT]
        overflow, = [a for a in stage.b.walk(d['action']) if a.get('action_type') == 'IF_THEN_ELSE'
                     and bundle.AT_CAP in str(a['args_list'][0])]
        model.values.update({'执行玩家': 1, '升级机制': stage.market.PILOT_KIND,
                             '处理技能类型': stage.CARDS[17], '新增军略技能': 0})
        model.row = 17
        model.available_capacity = 0
        model.run([overflow])
        self.assertTrue(model.base[17]['是否已抽取'])
        self.assertFalse(model.base[17]['是否格子展示'])
        self.assertTrue(model.values[bundle.OVERFLOW])
        self.assertEqual(model.currency, [])
        gate = stage.skip.node(d['action'][1], 454042342980022)
        self.assertTrue(model.test(gate['args_list'][0]['args_list'][0]))
        self.assertIn(FID(11), str(stage.skip.actions(gate)))

    def test_rescue_only_consumes_on_success_and_never_revives_an_already_down_unit(self):
        model = GuardsModel()
        model.kv[1, guards.BOUGHT[42]] = 1
        model.units['a']['hp'] = 0
        self.assertFalse(model.invoke(FID(34), 'down'))
        self.assertFalse(model.invoke(FID(34), 'soldier'))
        model.allow_buff = False
        self.assertFalse(model.invoke(FID(34), 'a'))
        model.allow_buff = True
        self.assertTrue(model.invoke(FID(34), 'a'))
        self.assertEqual(model.units['a']['hp'], 1)
        self.assertFalse(model.invoke(FID(34), 'b'))
        model.globals['当前进程所在波次编号'] += 1
        self.assertTrue(model.invoke(FID(34), 'b'))
        self.assertEqual(model.rescue_instances, ['a', 'b'])

    def test_front_guard_counters_are_per_hero_per_wave_and_survive_replacement(self):
        model = GuardsModel()
        model.kv[1, guards.BOUGHT[43]] = 1
        self.assertFalse(model.invoke(FID(35), 'b'))
        self.assertFalse(model.invoke(FID(35), 'soldier'))
        self.assertTrue(model.invoke(FID(35), 'a'))
        self.assertTrue(model.invoke(FID(35), 'a'))
        model.units['new-a'] = dict(model.units['a'])
        model.kv['new-a', '归属阵型编号'] = 1
        model.globals['玩家队伍'].append('new-a')
        self.assertTrue(model.invoke(FID(35), 'new-a'))
        self.assertFalse(model.invoke(FID(35), 'new-a'))
        model.globals['当前进程所在波次编号'] += 1
        self.assertTrue(model.invoke(FID(35), 'new-a'))
