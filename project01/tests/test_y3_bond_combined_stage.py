"""Verify the cumulative candidate without touching the verified trial copy."""

from collections import Counter
from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import y3_bond_combined_stage as stage
from test_y3_bond_experiment_eca import Model


class AwardModel(Model):
    def __init__(self, card, roll=None):
        super().__init__({'获卡玩家': 1, '新版卡牌编号': card}, () if roll is None else (roll,))
        self.globals['当前进程所在波次编号'] = 5
        self.balances[1, stage.eca.RESOURCES[19]] = 25

    def value(self, expr):
        if expr.get('sub_type') == stage.eca.MONEY_FID and expr.get('op_arg_enable') == [True]:
            player, resource, amount = (self.value(a) for a in expr['args_list'])
            self.balances[player, resource] = amount
            return
        return super().value(expr)


class UnitModel(AwardModel):
    def __init__(self, card=0, rolls=()):
        super().__init__(card)
        self.rolls = iter(rolls)
        self.units = {
            'a': dict(tags={'仆从伙伴'}, ratio=25, hp=60, alive=True, key=101),
            'b': dict(tags={'仆从伙伴'}, ratio=0, hp=100, alive=True, key=102),
            'reserve': dict(tags={'仆从伙伴'}, alive=True),
            'down': dict(tags={'仆从伙伴', '已死亡'}, alive=True),
            'soldier': dict(tags=set(), alive=True),
        }
        for unit, rank in (('a', 1), ('b', 4), ('reserve', 0), ('down', 3), ('soldier', 2)):
            self.kv[unit, '归属阵型编号'] = rank
        self.picked = None
        self.picked_player = None
        self.globals['playerList'] = (1, 2)
        self.globals['敌人单位信息-表'] = {}
        for key, build in ((14, stage.recruit_price), (15, stage.select_hero),
                           (16, stage.apply_enemy_hp), (17, stage.apply_hero_hp),
                           (18, stage.prepare_enemy_hp)):
            self.functions[stage.eca.function_id(key)] = build({})

    def value(self, expr):
        opcode, args = expr['sub_type'], expr['args_list']
        if opcode == 11 and expr['arg_type'] == 100006:
            return self.values[self.name(expr)]
        if opcode == 'NONE_UNIT':
            return None
        if opcode == 'FOR_EACH_SELECTED_UNIT':
            return self.picked
        if opcode == 'PICKED_PLAYER':
            return self.picked_player
        if opcode == 14 and expr['arg_type'] == 100027:
            return self.globals[self.name(expr)]
        if opcode == '6570be50be1a11f1916d7b0e2885c54e':
            self.assert_player_selection(args)
            return self.units
        if opcode in ('GET_UNIT_ATTR', 'GET_HP_CUR', 'GET_UNIT_KEY_OF_UNIT', 'UNIT_HAS_TAG'):
            unit = self.units[self.value(args[0])]
            if opcode == 'GET_UNIT_ATTR':
                return unit['ratio'] + (100 if self.value(args[1]) == 'ATTR_RESULT' else 0)
            if opcode == 'UNIT_HAS_TAG':
                return self.value(args[1]) in unit['tags']
            return unit['hp' if opcode == 'GET_HP_CUR' else 'key']
        if opcode == 'GET_FLOAT_KV':
            return self.kv[tuple(map(self.value, args))]
        if opcode == 'GET_BOOLEAN_KV':
            return self.kv.get(tuple(map(self.value, args)), False)
        if opcode == stage.TYPE_ID:
            assert expr['op_arg_enable'] == [True] + [False] * 7
            return self.value(expr['op_arg'][0])
        if opcode == 'OWNER_PLAYER':
            return self.units[self.value(args[0])].get('owner', 1)
        if opcode == 'GET_UNIT_ENTITY_TABLE_VAR_ND':
            table, row, field = map(self.value, args)
            return table[row][field]
        if opcode == 'ROUND_DEC':
            return round(*map(self.value, args))
        if opcode == 'ARITHMETIC_OPERATION' and self.value(args[1]) == '/':
            return self.value(args[0]) / self.value(args[2])
        return super().value(expr)

    def assert_player_selection(self, args):
        assert tuple(map(self.value, args)) == (1, False, '所有队长')

    def test(self, expr):
        opcode, args = expr['condition_type'], expr['args_list']
        if opcode in ('TYPE_IS_EXIST', 'IS_UNIT_ALIVE', 'UNIT_HAS_TAG'):
            unit = self.units.get(self.value(args[0]))
            if opcode == 'TYPE_IS_EXIST':
                return unit is not None
            if opcode == 'IS_UNIT_ALIVE':
                return unit['alive']
            return self.value(args[1]) in unit['tags']
        if opcode in ('FLOAT_COMPARE', 'INTEGER_COMPARE') and self.value(args[1]) == '!=':
            return self.value(args[0]) != self.value(args[2])
        return super().test(expr)

    def run(self, actions):
        for action in actions:
            opcode, args = action['action_type'], action['args_list']
            if opcode == 'PICK_UNIT_DO_ACTION':
                for self.picked in self.value(args[0]):
                    self.run(args[1]['args_list'])
                self.picked = None
            elif opcode == 'PICK_PLAYER_DO_ACTION':
                for self.picked_player in self.value(args[0]):
                    self.run(args[1]['args_list'])
                self.picked_player = None
            elif opcode in ('ADD_ATTR', 'ADD_CUR_HP'):
                unit = self.units[self.value(args[0])]
                if opcode == 'ADD_ATTR':
                    unit['ratio'] += self.value(args[-1])
                else:
                    unit['hp'] += self.value(args[-1])
                unit['hp'] = min(unit['hp'], unit['ratio'] + 100)
            elif opcode == 'ADD_UNIT_LEVEL':
                unit = self.units[self.value(args[0])]
                unit['level'] = unit.get('level', 1) + self.value(args[1])
            else:
                super().run([action])
        return self.result


class CombinedRulesTest(unittest.TestCase):
    def test_timing_and_one_roll_per_effect_grant(self):
        template = stage.award_function({})['action']
        for card, roll, key_value in ((12, None, 5), (14, None, 6), (38, 1, 10), (38, 2, -5)):
            with self.subTest(card=card, roll=roll):
                m = AwardModel(card, roll)
                m.run(template)
                self.assertEqual(m.kv[1, stage.KEYS[card]], key_value)
                self.assertEqual(m.bounds, [] if roll is None else [(1, 2)])

    def test_native_wood_set_and_increment_actions_are_distinguished(self):
        template = stage.award_function({})['action']
        wood = stage.eca.RESOURCES[19]
        for card, roll, balance in ((21, 1, 50), (21, 2, 0), (22, None, 525)):
            m = AwardModel(card, roll)
            m.run(template)
            self.assertEqual(m.balances[1, wood], balance)
            if card == 22:
                self.assertEqual(m.kv[1, stage.KEYS[22]], 5)

    def test_full_pack_cannot_be_declared_complete_with_missing_cards(self):
        self.assertEqual(len(stage.all_sheet_ids()), 45)
        self.assertNotIn(39, stage.all_sheet_ids())
        stage.require_complete()
        with patch.object(stage, 'CARDS', {k:v for k,v in stage.CARDS.items() if k != 42}):
            with self.assertRaisesRegex(ValueError, 'unconnected IDs'):
                stage.require_complete()

    def test_enemy_hp_modifier_is_idempotent_and_keeps_current_fraction(self):
        for scale in (0.5, 2):
            model = UnitModel()
            unit = model.units['a']
            apply = stage.eca.function_id(16)
            model.invoke(apply, 'a', 6, scale)
            self.assertEqual(unit['ratio'] + 100, 125 * scale)
            self.assertEqual(unit['hp'], 60 * scale)
            model.invoke(apply, 'a', 6, scale)
            self.assertEqual(unit['ratio'] + 100, 125 * scale)
            self.assertEqual(unit['hp'], 60 * scale)
            unit['ratio'] += 10
            unit['hp'] = (unit['ratio'] + 100) / 2
            model.invoke(apply, 'a', 7, 1)
            self.assertEqual(unit['ratio'] + 100, 135)
            self.assertEqual(unit['hp'], 67.5)

    def test_enemy_hp_cards_are_scheduled_for_next_wave(self):
        for card in (15, 16):
            model = AwardModel(card)
            model.run(stage.award_function({})['action'])
            self.assertEqual(model.kv, {(1, stage.KEYS[card]): 6})

    def test_battle_opening_checks_current_wave_without_reward_configuration(self):
        for both, mirror, expected in ((False, False, 62.5), (True, False, 125), (False, True, 125)):
            with self.subTest(both=both, mirror=mirror):
                model = UnitModel()
                model.globals.update({'当前进程所在波次编号': 6, '镜像挑战模式': mirror,
                                      '敌人单位信息-表': {1: {'归属波次': 6, '单位': 'a'},
                                                        2: {'归属波次': 7, '单位': 'b'},
                                                        3: {'归属波次': 6, '单位': None}}})
                model.kv[1, stage.KEYS[15]] = 6
                model.kv[2, stage.KEYS[16]] = 6 if both else 7
                model.kv[1, stage.KEYS[17]] = 1
                model.invoke(stage.eca.function_id(18))
                self.assertEqual(model.units['a']['ratio'] + 100, expected)
                self.assertEqual(model.units['b']['ratio'] + 100, 100)
                self.assertEqual(model.kv[1, stage.KEYS[17]], 0)

    def test_paid_recruit_price_keeps_free_and_invalid_quotes(self):
        model = UnitModel()
        get_quote = lambda quote: model.invoke(stage.eca.function_id(14), 1, quote)
        self.assertEqual(get_quote(130.5), 130.5)
        model.kv[1, stage.KEYS[26]] = 1
        self.assertEqual(get_quote(130.5), 117.45)
        self.assertEqual(get_quote(0), 0)
        self.assertEqual(get_quote(-1), -1)

    def test_hero_focus_filters_reserve_down_and_soldiers_before_sampling(self):
        for roll, expected in ((1, 102), (2, 101)):
            model = UnitModel(36, (1, roll))
            model.invoke(stage.eca.function_id(15), 1, False)
            self.assertEqual(model.bounds, [])
            model.run(stage.award_function({})['action'])
            self.assertEqual(model.bounds, [(1, 1), (1, 2)])
            self.assertEqual(model.kv[1, stage.HERO_FOCUS], expected)
        model = UnitModel(36)
        model.units['a']['alive'] = model.units['b']['alive'] = False
        self.assertIsNone(model.invoke(stage.eca.function_id(15), 1, False))

    def test_hero_hp_persists_on_rebuild_without_healing_or_rerolling(self):
        model = UnitModel(35, (1, 2))
        model.run(stage.award_function({})['action'])
        self.assertEqual(model.kv[1, stage.HERO_HEALTH], 101)
        self.assertEqual(model.units['a']['ratio'], 62.5)
        self.assertEqual(model.units['a']['hp'], 78)
        model.units['a']['hp'] = 10
        apply = stage.eca.function_id(17)
        model.invoke(apply, 'a')
        self.assertEqual(model.units['a']['hp'], 10)
        model.units['new'] = dict(model.units['a'], hp=200, ratio=100)
        model.units['enemy'] = dict(model.units['new'], owner=2)
        model.invoke(apply, 'new')
        model.invoke(apply, 'enemy')
        model.invoke(apply, 'b')
        self.assertEqual(model.units['new']['hp'], 260)
        self.assertEqual(model.units['enemy']['hp'], 200)
        self.assertEqual(model.units['b']['hp'], 100)
        self.assertEqual(model.bounds, [(1, 1), (1, 2)])

    def test_level_card_uses_native_unit_level_not_star_or_skill_progression(self):
        model = UnitModel(23, (1, 1))
        model.run(stage.award_function({})['action'])
        self.assertEqual(model.units['b']['level'], 2)
        self.assertNotIn('level', model.units['a'])
        self.assertFalse(any(key != '归属阵型编号' for _, key in model.kv))

    def test_prices_round_the_final_stacked_discount_without_changing_legacy_cards(self):
        class PriceModel(Model):
            def value(self, expr):
                if expr.get('sub_type') == 'ROUND_DEC':
                    value, digits = map(self.value, expr['args_list'])
                    return round(value, digits)
                return super().value(expr)

            def test(self, expr):
                if expr['condition_type'] == 'STRING_COMPARE':
                    lhs, _, rhs = map(self.value, expr['args_list'])
                    return lhs == rhs
                return super().test(expr)

        price = stage.card_price({})['action']
        for half, permanent, category, expected in (
            (0, 0, stage.market.PILOT_KIND, 10), (1, 0, stage.market.PILOT_KIND, 5),
            (0, 1, stage.market.PILOT_KIND, 9), (1, 1, stage.market.PILOT_KIND, 4),
            (1, 1, '锻造军略', 10),
        ):
            model = PriceModel({'执行玩家': 1, '基础金币': 10, '卡牌分类': category})
            model.kv[1, stage.KEYS[17]] = half
            model.kv[1, stage.KEYS[25]] = permanent
            self.assertEqual(model.run(price), expected)


@unittest.skipUnless((stage.b.MAP / stage.REWARD_PATH).is_file(), 'local Y3 source map not installed')
class CombinedWiringTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files = stage.build_project(stage.b.MAP)

    def test_same_ids_and_descriptions_in_actual_entry_and_battle_maps(self):
        for level in stage.market.PILOT_LEVELS:
            prefix = f'maps/{level}/'
            table = self.files[prefix + stage.eca.PILOT_TABLE]
            descriptions = self.files[prefix + stage.market.DESCRIPTION]
            rows = {int(r[0]): r[1] for r in table['table_data']['data'][2:]}
            self.assertEqual(rows, stage.CARDS)
            self.assertTrue(set(rows.values()) <= {r[1] for r in descriptions['table_data']['data'][2:]})

    def test_formal_candidate_omits_only_pilot_stage_and_movement_diagnostics(self):
        prefix = 'maps/map3/'
        phase = prefix + stage.PHASE_PATH
        published = stage.build_project(stage.b.MAP, probe_diagnostics=False)
        expected = dict(self.files)
        del expected[prefix + stage.combat_trace.STAGE_UI]
        expected[phase] = deepcopy(expected[phase])
        source = stage.market.read(stage.b.MAP / stage.PHASE_PATH)
        movement = stage.combat_trace.MOVEMENT
        expected[phase]['sub_trigger'][movement] = source['sub_trigger'][movement]
        self.assertEqual(published, expected)

    def test_settlement_grants_use_per_player_locals_and_dont_overwrite_base(self):
        source = stage.market.read(stage.b.MAP / stage.REWARD_PATH)
        candidate = deepcopy(self.files['maps/map3/' + stage.REWARD_PATH])
        find = lambda d: next(n for n in stage.b.walk(d)
                              if n.get('action_type') == 'PICK_PLAYER_DO_ACTION'
                              and any(a.get('action_type') == 'ROLE_CHANGE_RES' for a in n['args_list'][1]['args_list']))
        grants = [a for a in find(candidate)['args_list'][1]['args_list'] if a['action_type'] == 'ROLE_CHANGE_RES']
        self.assertEqual([a['args_list'][-1]['args_list'][0]['items'][1] for a in grants],
                         ['羁绊结算_金币奖励', '羁绊结算_木头奖励', '羁绊结算_徽章奖励'])
        find(candidate)['args_list'][1] = find(source)['args_list'][1]
        settle = stage.skip.node(candidate, 2102819000000098)
        native, forced = settle['args_list'][0]['args_list'][0]['args_list'][0]['args_list']
        self.assertEqual(forced['args_list'][-1], stage.i(6))
        settle['args_list'][0]['args_list'] = [native]
        scope = stage.skip.actions(stage.skip.node(settle, 2102819000000072))
        tier = stage.skip.node(scope, 2102819000000066)
        override = scope.pop(scope.index(tier) - 1)
        self.assertIn('实际用时', str(override))
        candidate['var_data'] = source['var_data']
        self.assertEqual(candidate, source)

    def test_enemy_hp_hook_precedes_original_battle_timer_and_skips_reward_guard(self):
        source = stage.market.read(stage.b.MAP / stage.PHASE_PATH)
        candidate = deepcopy(self.files['maps/map3/' + stage.PHASE_PATH])
        candidate['sub_trigger'][stage.combat_trace.MOVEMENT] = source['sub_trigger'][stage.combat_trace.MOVEMENT]
        stage.skip.node(candidate, stage.polish.DEBUG_SHOW)['args_list'][1] = stage.eca.native.flag(True)
        battle, = [n for n in stage.b.walk(candidate) if n.get('element_id') == 1252758182001087]
        actions = battle['args_list'][1]['args_list']
        skip_gate = actions.pop()
        fallback = stage.skip.actions(skip_gate)
        self.assertIn(stage.eca.function_id(24), str(skip_gate['args_list'][0]))
        actions.extend(fallback)
        strike = actions.pop()
        self.assertEqual(strike['args_list'][0]['sub_type'], stage.eca.function_id(28))
        timer, = [a for a in actions if a['element_id'] == 2102819001000001]
        lease = actions.pop(actions.index(timer) + 1)
        self.assertEqual(lease['args_list'][0]['sub_type'], stage.eca.function_id(25))
        buffs = actions.pop(actions.index(timer) + 1)
        self.assertEqual(buffs['args_list'][0]['sub_type'], stage.eca.function_id(29))
        self.assertEqual(buffs['args_list'][0]['args_list'], [stage.eca.native.flag(True)])
        hook = actions.pop(actions.index(timer) - 1)
        self.assertEqual(hook['args_list'][0]['sub_type'], stage.eca.function_id(18))
        transition = stage.skip.node(actions, 1252758182001195)
        moved = actions.pop(actions.index(transition) + 1)
        click = '2100363942'
        original_hide = stage.skip.node(source['sub_trigger'][click], 2100363942986847)
        for left, right in zip(stage.b.walk(moved), stage.b.walk(original_hide), strict=True):
            if 'element_id' in right:
                left['element_id'] = right['element_id']
        self.assertEqual(moved, original_hide)
        stage.skip.actions(stage.skip.node(candidate['sub_trigger'][click], 2101241001000028)).append(moved)
        ready, = [n for n in stage.b.walk(candidate) if n.get('element_id') == 1252758182000771]
        retry = ready['args_list'][1]['args_list'].pop()
        self.assertIn(stage.eca.function_id(21), str(retry))
        for leaving in (ready, stage.skip.node(candidate, 1252758182001136)):
            clear = stage.skip.actions(leaving).pop(0)
            self.assertEqual(clear['args_list'][0]['sub_type'], stage.eca.function_id(29))
            self.assertEqual(clear['args_list'][0]['args_list'], [stage.eca.native.flag(False)])
        spawn = stage.skip.actions(stage.skip.node(ready, 1252758182987865))
        reset, table, refresh_if = spawn
        create = stage.skip.actions(stage.skip.node(table, 1252758182990410))
        mark = create.pop()
        key = '本波已刷出敌方队伍'
        local = stage.market.local('BOOLEAN', key)
        self.assertEqual(reset['args_list'][0], mark['args_list'][0])
        self.assertEqual(reset['args_list'][0]['args_list'], local['args_list'])
        self.assertEqual(reset['args_list'][1], stage.eca.native.flag(False))
        self.assertEqual(mark['args_list'][1], stage.eca.native.flag(True))
        self.assertEqual(refresh_if['args_list'][0]['args_list'][0]['args_list'][0], local)
        self.assertEqual(stage.skip.actions(refresh_if, False), [])
        refresh, = stage.skip.actions(refresh_if)
        self.assertEqual(refresh['element_id'], 1252758182990409)
        create.append(refresh)
        spawn[:] = [table]
        phases = candidate['sub_trigger']['1252758182']
        values, lengths, order = phases['var_data']
        self.assertEqual(values.pop('BOOLEAN'), {key: False})
        self.assertEqual(lengths.pop(key), 0)
        order.remove(key)
        native_parent = source['sub_trigger'][stage.skip.VICTORY]
        natural = candidate['sub_trigger'][stage.skip.VICTORY]
        enemies = stage.skip.actions(stage.skip.node(natural, 1459212972986867))
        heal = enemies.pop(0)
        self.assertEqual(heal['args_list'][0]['sub_type'], stage.eca.function_id(27))
        previous = stage.skip.actions(stage.skip.node(natural, stage.skip.VICTORY_IF))
        self.assertEqual(previous[0]['args_list'][0]['sub_type'], stage.eca.function_id(23))
        previous[:] = stage.skip.actions(stage.skip.node(native_parent, stage.skip.VICTORY_IF))
        self.assertEqual(candidate, source)

    def test_market_purchase_no_longer_routes_to_the_old_full_bag_replacement(self):
        market = self.files['maps/map3/' + stage.eca.UNIVERSE]
        buy = market['sub_trigger']['520528613']
        checkout = stage.skip.actions(buy['action'][0])
        self.assertIn(stage.skip.node(checkout, 520528613000017), checkout)
        self.assertIn(stage.skip.node(checkout, 520528613000045), checkout)
        self.assertNotIn('0b75d179b5c711f1a7d63343501ca841', str(checkout))

    def test_all_experimental_function_links_are_resolved_with_expected_arity(self):
        functions = {d['func_id']: d for path, d in self.files.items()
                     if path.startswith('maps/map3/') and 'func_id' in d
                     and d.get('group_id') == stage.eca.GROUP_ID}
        known = {stage.eca.function_id(n) for n in range(1, 36)}
        used = set()
        for d in self.files.values():
            for n in stage.b.walk(d):
                fid = n.get('sub_type')
                if fid in known:
                    self.assertIn(fid, functions)
                    self.assertEqual(len(n['args_list']), len(functions[fid]['func_param_list']))
                    used.add(fid)
        self.assertTrue({stage.eca.function_id(n) for n in range(10, 36)} <= used)
        for d in functions.values():
            ids = Counter(n['element_id'] for n in stage.b.walk(d['action']) if 'element_id' in n)
            self.assertTrue(all(n == 1 for n in ids.values()), d['func_name'])

    def test_opening_buff_resources_use_new_keys_and_own_gain_and_loss_nodes(self):
        base = 'maps/map3/'
        buffs = stage.opening_buffs
        folder = self.files[base + buffs.FOLDER]['d']
        for card, (template, key, previous) in buffs.BUFFS.items():
            obj = self.files[base + f'editor_table/modifierall/{key}.json']
            self.assertEqual(obj['key'], key)
            self.assertEqual(obj['_ref_'], key)
            self.assertIn(str(obj['name']), self.files[base + 'zhlanguage.json'])
            self.assertIn(str(key), folder)
            self.assertIn(str(template), folder)
            code = self.files[base + f'modifier/{key}.json']
            triggers = code['trigger_dict']
            self.assertFalse(set(map(str, previous)) & triggers.keys())
            self.assertTrue(all(t['group_id'] == key for t in triggers.values()))
            gain, loss = triggers.values()
            self.assertEqual(gain['event'][0]['event_type'], 'OBTAIN_MODIFIER')
            self.assertEqual(loss['event'][0]['event_type'], 'LOSS_MODIFIER')
            act, = gain['action']
            if card == 41:
                self.assertEqual(act['action_type'], 'SET_BUFF_SHIELD')
                self.assertEqual(act['args_list'][1]['args_list'][-1], stage.b.f(0.2))
                self.assertIn('hp_max', str(act))
            else:
                self.assertEqual(act['action_type'], 'ADD_MODIFIER_OWNER_ATTR')
                self.assertEqual(act['args_list'][-1], stage.b.f(30))
                self.assertEqual(loss['action'][0]['action_type'], 'CLEAR_MODIFIER_OWNER_ATTR')

    def test_recruitment_changes_only_the_targeted_quote_and_success_nodes(self):
        source = stage.market.read(stage.b.MAP / stage.RECRUIT_PATH)
        candidate = deepcopy(self.files['maps/map3/' + stage.RECRUIT_PATH])
        quote, = [n for n in stage.b.walk(candidate) if n.get('element_id') == 2101241001000085]
        player, original = quote['args_list'][1]['args_list']
        self.assertEqual(player['sub_type'], 'GET_CUS_EVENT_PARAM')
        self.assertEqual(quote['args_list'][1]['sub_type'], stage.eca.function_id(14))
        quote['args_list'][1] = original
        draw, = [n for n in stage.b.walk(candidate) if n.get('element_id') == 2101241001000111]
        self.assertIn(stage.eca.function_id(22), str(draw['args_list'][1]['args_list'].pop(0)))
        draw_actions = stage.skip.actions(draw)
        free, = [a for a in draw_actions if stage.eca.function_id(19) in str(a)]
        old_draw, = stage.skip.actions(free, passed=False)
        draw_actions[draw_actions.index(free)] = old_draw
        candidate['sub_trigger']['1124561667']['var_data'] = source['sub_trigger']['1124561667']['var_data']
        selection, = [n for n in stage.b.walk(candidate) if n.get('element_id') == 2101241001000074]
        self.assertIn(stage.recruit.QUOTE_FACTION, str(selection['args_list'][0]['args_list'].pop()))
        committed, = [n for n in stage.b.walk(candidate) if n.get('element_id') == 2101241001000228]
        self.assertIn(stage.recruit.FACTION_USES, str(committed['args_list'][1]['args_list'].pop(0)))
        self.assertIn(stage.recruit.QUOTE_FACTION, str(committed['args_list'][1]['args_list'].pop(0)))
        subs = candidate['sub_trigger']
        subs['1124561669']['condition'].pop()
        subs['128942859']['condition'].pop()
        stage.skip.actions(stage.skip.node(subs['889680646'], 2101241001000275)).pop()
        stage.skip.actions(stage.skip.node(subs['1258779396'], 2101241001000194)).pop()
        stage.skip.actions(stage.skip.node(subs['1124561669'], 2101241001000263), passed=False).pop(0)
        xp = stage.skip.actions(stage.skip.node(committed, 2101241001000218), passed=False)
        xp[:] = stage.skip.actions(xp[0])
        confirm_success = stage.skip.actions(committed)
        gate = confirm_success.pop(1)
        self.assertIn(stage.eca.function_id(30), str(gate['args_list'][0]))
        confirm_success[1:1] = stage.skip.actions(gate)[:-1]
        self.assertEqual(candidate, source)

    def test_hero_hp_rebuild_hook_keeps_all_native_initialization_actions(self):
        source = stage.market.read(stage.b.MAP / stage.HERO_SETUP_PATH)
        candidate = deepcopy(self.files['maps/map3/' + stage.HERO_SETUP_PATH])
        hook = candidate['action'].pop()
        self.assertEqual(hook['args_list'][0]['sub_type'], stage.eca.function_id(17))
        self.assertEqual(candidate, source)

    def test_damage_hook_retains_native_formula_once_and_both_actor_slots(self):
        source = stage.market.read(stage.b.MAP / stage.fixed.DAMAGE_TRIGGER)
        candidate = self.files['maps/map3/' + stage.fixed.DAMAGE_TRIGGER]
        get = lambda d: next(n for n in stage.b.walk(d) if n.get('element_id') == 1404961588000056)
        affected = get(candidate)['args_list'][1]
        self.assertEqual(affected['args_list'][0]['args_list'][0], get(source)['args_list'][1])
        calls = [n for n in stage.b.walk(affected) if n.get('sub_type') == stage.eca.function_id(12)]
        self.assertEqual([n['args_list'][1]['args_list'][0] for n in calls], [False, True])
        self.assertEqual(calls[1]['args_list'][0]['sub_type'], 'DAMAGE_TARGET_UNIT')

    def test_quote_debit_and_failed_grant_refund_share_price_function(self):
        for rel in (stage.eca.UNIVERSE, stage.market.PURCHASE_CHECK, stage.market.GRANT):
            d = self.files['maps/map3/' + rel]
            uses = [n for n in stage.b.walk(d) if n.get('sub_type') == stage.eca.function_id(13)]
            self.assertEqual(len(uses), 1)
            self.assertEqual(uses[0]['arg_type'], 100000)
            self.assertEqual(len(uses[0]['args_list']), 3)
            if rel == stage.eca.UNIVERSE:
                displayed, = [n for n in stage.b.walk(d) if n.get('sub_type') == 'F2I' and uses[0] in n['args_list']]
                self.assertEqual(displayed['arg_type'], 100002)


if __name__ == '__main__':
    unittest.main()
