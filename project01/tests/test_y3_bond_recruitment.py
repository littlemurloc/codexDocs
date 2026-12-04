"""Exercise recruitment drafts through modeled native roster operations."""

from copy import deepcopy
import unittest

from test_y3_bond_combined_stage import AwardModel, stage


r = stage.recruit
FID = r.eca.function_id


class BreakRecruitLoop(Exception):
    pass


class RecruitModel(AwardModel):
    def __init__(self, card=0, rolls=()):
        super().__init__(card)
        self.rolls = iter(rolls)
        self.globals['局内招募_正式关卡'] = True
        self.flags = {'首将招募_已入队': True, '首将招募_提交中': False}
        self.roster = {
            1: {'单位类型': 101, '是否解锁': True},
            2: {'单位类型': 102, '是否解锁': False},
            3: {'单位类型': 103, '是否解锁': True},
            4: {'单位类型': 103, '是否解锁': True},
            5: {'单位类型': 104, '是否解锁': False},
            6: {'单位类型': 105, '是否解锁': True},
            7: {'单位类型': 106, '是否解锁': True},
        }
        self.tags = {101: {'蜀国'}, 102: {'蜀国'}, 103: {'魏国'}, 104: {'吴国'}, 105: {'吴国'}, 106: {'群雄'}}
        self.unlocked = {102}
        self.team = {}
        self.picked = None
        self.failed_creation = set()
        self.attempts = []
        self.refreshes = 0
        self.logs = []
        for n, factory in r.FUNCTIONS.items():
            self.functions[FID(n)] = factory({})
        self.add_hero(101, 1)

    def add_hero(self, kind, rank):
        unit = f'hero-{kind}'
        self.team[unit] = kind
        self.kv[unit, '归属阵型编号'] = rank

    def free_slot(self):
        occupied = {self.kv[unit, '归属阵型编号'] for unit in self.team}
        return next((slot for slot in range(1, 10) if slot not in occupied), 0)

    def value(self, expr):
        op, args = expr['sub_type'], expr['args_list']
        if op == 1 and expr['arg_type'] == 100011 and args == [r.ROSTER]:
            return self.roster
        if op in ('NONE_UNIT_KEY', 'FOR_EACH_SELECTED_UNIT', 'TRIGGER_PLAYER', 'GET_CUS_EVENT_PARAM'):
            return {'NONE_UNIT_KEY': 0, 'FOR_EACH_SELECTED_UNIT': self.picked,
                    'TRIGGER_PLAYER': 1, 'GET_CUS_EVENT_PARAM': 1}[op]
        if op == 14 and expr['arg_type'] == 100026:
            assert self.name(expr) == '玩家队伍'
            return list(self.team)
        if op in ('VARIABLE', 2) and args and 'items' in args[0] and self.name(expr) in self.flags:
            return self.flags[self.name(expr)]
        if op == 'GET_UNIT_NAME_TABLE_VAR_ND':
            table, row, key = map(self.value, args)
            return table[row][key]
        if op == r.INDEX:
            return 1
        if op == r.IS_UNLOCKED:
            return self.value(args[1]) in self.unlocked
        if op == r.IS_IN_TEAM:
            return self.value(args[1]) in self.team.values()
        if op == 'a59bedc194a011f1aa6ec596ba0dbd93':
            return self.free_slot()
        if op == r.CREATE_HERO:
            kind, player = map(self.value, args)
            assert player == 1
            self.attempts.append(kind)
            if kind not in self.failed_creation and self.free_slot() > 0:
                self.add_hero(kind, self.free_slot())
            return None
        if op == r.REFRESH_FORMATION:
            self.refreshes += 1
            return None
        if op == r.LOCK_TEAM:
            return None
        return super().value(expr)

    def test(self, expr):
        op, args = expr['condition_type'], expr['args_list']
        if op == 'AND':
            return all(self.test(a) for a in args[0]['args_list'])
        if op == 'TYPE_IS_EXIST':
            return self.value(args[0]) in self.team
        if op == 'UNIT_HAS_TAG':
            kind, tag = map(self.value, args)
            if kind in self.team:
                return tag == '仆从伙伴' or tag in self.tags.get(self.team[kind], ())
            return tag in self.tags.get(kind, ())
        if op in ('UNIT_CLASS_COMPARE', 'ABILITY_COMPARE'):
            lhs, sign, rhs = map(self.value, args)
            return (lhs == rhs) if sign == '==' else (lhs != rhs)
        return super().test(expr)

    def run(self, actions):
        for a in actions:
            op, args = a['action_type'], a['args_list']
            if op == 'TRAVERSE_TABLE_NEW':
                previous = self.row
                for self.row in list(self.value(args[0])):
                    self.run(args[1]['args_list'])
                self.row = previous
            elif op == 'PICK_UNIT_DO_ACTION':
                for self.picked in self.value(args[0]):
                    self.run(args[1]['args_list'])
                self.picked = None
            elif op == 'FOR_INT_DO_ACTION_NEW':
                try:
                    super().run([a])
                except BreakRecruitLoop:
                    pass
            elif op == 'BREAK_LOOP':
                raise BreakRecruitLoop
            elif op == 'PRINT_MESSAGE_ACTION_TO_DIALOG':
                self.logs.append(self.value(args[1]))
            else:
                super().run([a])
        return self.result


class RecruitmentRulesTest(unittest.TestCase):
    def test_preflight_filters_unlocks_duplicate_types_factions_and_capacity_without_rng(self):
        model = RecruitModel()
        pool = model.invoke(FID(19), 1, 0, False)
        self.assertEqual([row['单位类型'] for row in pool.values()], [102, 103, 105, 106])
        for card, expected in [(31, 102), (32, 103), (33, 105), (34, 106)]:
            self.assertEqual(model.invoke(FID(19), 1, card, False), {1: {'单位类型': expected}})
        allow = lambda card: model.invoke(FID(20), 1, stage.CARDS[card])
        self.assertTrue(allow(30))
        for rank in range(2, 9):
            model.add_hero(200 + rank, rank)
        self.assertFalse(allow(30))
        self.assertTrue(allow(31))
        model.add_hero(209, 9)
        self.assertFalse(allow(31))
        self.assertTrue(allow(26))
        self.assertEqual(model.bounds, [])

    def test_free_opening_draw_uses_full_eligible_roster_without_replacement(self):
        class OfferModel(RecruitModel):
            def value(self, expr):
                t, a = expr['sub_type'], expr['args_list']
                if t == 'GET_UNIT_NAME_BY_TYPE':
                    return str(self.value(a[0]))
                if t == 'STR_JOIN':
                    return ''.join(map(self.value, a))
                return super().value(expr)

        doc = stage.hook_recruit(stage.market.read(stage.b.MAP / stage.RECRUIT_PATH))
        draw = stage.skip.actions(stage.skip.node(doc['sub_trigger']['1124561667'], 2101241001000111))
        offer, = [a for a in draw if FID(19) in str(a)]
        original, = stage.skip.actions(offer, passed=False)
        self.assertEqual(original['element_id'], 2101241001000110)
        results = []
        for rolls in ((1, 1, 1), (2, 2, 2)):
            model = OfferModel(rolls=rolls)
            model.team.clear()
            model.globals['首将招募_待选武将表'] = {}
            model.globals['首将招募_报价状态'] = 1
            model.run([offer])
            units = [r['单位类型'] for r in model.globals['首将招募_待选武将表'].values()]
            self.assertEqual(len(set(units)), 3)
            self.assertEqual(model.bounds, [(1, 5), (1, 4), (1, 3)])
            self.assertNotIn(104, units)
            self.assertEqual(len(model.logs), 3)
            results.append(units)
        self.assertNotEqual(results[0], results[1])

    def test_grants_two_unique_and_only_spends_entitlement_after_native_success(self):
        model = RecruitModel(30, (1, 1, 1))
        model.failed_creation.add(103)
        model.run(stage.award_function({})['action'])
        self.assertEqual(model.attempts, [102, 103])
        self.assertEqual(model.kv[1, r.PENDING_COUNT], 1)
        self.assertEqual(model.refreshes, 1)
        self.assertEqual(len(model.logs), 1)
        model.failed_creation.clear()
        model.invoke(FID(21), 1)
        model.invoke(FID(21), 1)
        self.assertEqual(model.attempts, [102, 103, 103])
        self.assertEqual(model.kv[1, r.PENDING_COUNT], 0)
        self.assertEqual(set(model.team.values()), {101, 102, 103})
        self.assertEqual(model.refreshes, 2)

    def test_faction_limit_is_only_on_paid_quotes_with_eligible_candidates(self):
        model = RecruitModel(27)
        model.run(stage.award_function({})['action'])
        self.assertEqual(model.kv[1, r.FACTION_USES], 3)
        self.assertEqual(model.invoke(FID(22), 1, 1), 0)
        self.assertEqual(model.invoke(FID(22), 1, 2), 31)
        model.add_hero(102, 2)
        model.add_hero(103, 3)
        self.assertEqual(model.invoke(FID(22), 1, 2), 0)
        self.assertEqual(model.invoke(FID(22), 1, 3), 31)
        self.assertEqual(model.kv[1, r.FACTION_USES], 3)

    def test_success_branch_consumes_at_most_one_faction_use(self):
        source = stage.market.read(stage.b.MAP / stage.RECRUIT_PATH)
        hooked = stage.hook_recruit(source)
        success, = [n for n in stage.b.walk(hooked) if n.get('element_id') == 2101241001000228]
        actions = success['args_list'][1]['args_list'][:2]
        model = RecruitModel()
        model.values['招募_确认模式'] = 2
        model.kv[1, r.FACTION_USES] = 3
        model.kv[1, r.QUOTE_FACTION] = 31
        model.run(actions)
        model.run(actions)
        self.assertEqual(model.kv[1, r.FACTION_USES], 2)
        self.assertEqual(model.kv[1, r.QUOTE_FACTION], 0)

    def test_repeated_prep_locks_only_enroll_unlocked_units(self):
        source = stage.market.read(stage.b.MAP / r.LOCK_PATH)
        candidate = r.prevent_duplicate_prep_locks(source)
        model = RecruitModel()
        layers = {}

        def opcode_value(expr):
            op, args = expr['sub_type'], expr['args_list']
            if op == 'GET_BOOLEAN_KV':
                return model.kv.get(tuple(map(model.value, args)), False)
            if op == 'HAS_BUFF_STATUS':
                unit, status = map(model.value, args)
                return layers.get((unit, status), 0) > 0
            return RecruitModel.value(model, expr)

        def run(actions):
            for action in actions:
                op = action['action_type']
                if op == 'ADD_STATE':
                    key = tuple(map(model.value, action['args_list']))
                    layers[key] = layers.get(key, 0) + 1
                else:
                    RecruitModel.run(model, [action])

        model.value = opcode_value
        model.run = run
        friendly = stage.skip.actions(stage.skip.node(candidate, 1632015069000030))
        enemy = stage.skip.actions(stage.skip.node(candidate, 1632015069000049))
        for _ in range(6):
            model.picked = 'existing'
            model.run(friendly)
            model.picked = 'opponent'
            model.run(enemy)
        model.picked = 'new'
        model.run(friendly)
        self.assertEqual(layers, {('existing', 8): 1, ('opponent', 8): 1, ('new', 8): 1})
        layers['existing', 8] = 0
        model.picked = 'existing'
        model.run(friendly)
        self.assertEqual(layers['existing', 8], 1)

        # Removing just the markers and the guard must recover the original ECA.
        restored = deepcopy(candidate)
        for lock, release in ((1632015069000030, 1632015069000069), (1632015069000049, 1632015069000088)):
            body = stage.skip.actions(stage.skip.node(restored, lock))
            body[:] = stage.skip.actions(body[0])[:1]
            marker = stage.skip.actions(stage.skip.node(restored, release)).pop()
            self.assertIn(r.PREP_LOCK, str(marker))
            model.run([marker])
        self.assertIs(model.kv['existing', r.PREP_LOCK], False)
        self.assertEqual(restored, source)


if __name__ == '__main__':
    unittest.main()
