"""Exercise the two late-stage error paths using actual pilot ability exports."""

import unittest

from test_y3_bond_combined_stage import stage
from test_y3_skill_trace_repair import VM


class LateActionVM(VM):
    def __init__(self, doc):
        super().__init__(doc)
        self.global_values['当前游戏进程阶段'] = 2
        self.aim = self.target
        self.orders = []
        self.heals = []

    def ev(self, n):
        if n['sub_type'] == 'GET_UNIT_AI_BATTLE_TARGET_UNIT':
            self.require(self.ev(n['args_list'][0]), 'unit')
            return self.aim
        if n['sub_type'] == 'MOVER_COLLIDE_UNIT':
            return self.target
        return super().ev(n)

    def cond(self, n):
        if n['condition_type'] == 'INTEGER_COMPARE':
            lhs, op, rhs = map(self.ev, n['args_list'])
            assert op == '=='
            return lhs == rhs
        return super().cond(n)

    def run(self, items):
        for action in items:
            if action['action_type'] == 'UNIT_RELEASE_COMMAND':
                self.require(self.ev(action['args_list'][0]), 'unit')
                self.orders.append(self.require(self.ev(action['args_list'][1]['args_list'][0]), 'unit'))
            elif action['action_type'] == 'ADD_CUR_HP':
                self.heals.append(self.require(self.ev(action['args_list'][0]), 'unit'))
            else:
                super().run([action])


class RuntimePolishTest(unittest.TestCase):
    def test_wind_knockup_hit_and_debuff_are_protected_after_wave_exit(self):
        p = stage.polish
        doc = p.wind(stage.market.read(stage.b.MAP / p.WIND))
        actions = stage.skip.node(doc, 476327941000042)['args_list'][3]['args_list']
        v = LateActionVM(doc)
        v.global_values['当前游戏进程阶段'] = 1
        v.target.valid = False
        v.skill.valid = False
        v.run(actions)
        self.assertEqual(v.hits, [])
        self.assertEqual(len(v.target.modifiers), 0)

    def test_lumeng_teardown_does_not_evaluate_lost_ability_kv(self):
        p = stage.polish
        doc = p.lumeng(stage.market.read(stage.b.MAP / p.LUMENG))
        trigger = doc['trigger_dict']['58232837']
        v = LateActionVM(doc)
        v.global_values['当前游戏进程阶段'] = 3
        self.assertFalse(v.cond(trigger['condition'][0]))
        v.skill.valid = False
        v.run(trigger['action'])
        self.assertEqual(v.logs, [])
        self.assertTrue(any(n.get('element_id') == 58232837974093 for n in stage.b.walk(trigger['action'])))

    def test_both_results_hide_battle_roster_before_showing_settlement(self):
        p = stage.polish
        source = stage.market.read(stage.b.MAP / p.SETTLEMENT)
        board = stage.market.read(stage.b.MAP / stage.feedback_ui.BOARD)
        d = p.settlement(source, board)
        root = d['sub_trigger']['498086070']['action']
        show = stage.skip.node(root, 498086070976482)
        hide = root.pop(root.index(show) - 1)
        self.assertEqual(hide['action_type'], 'SET_UI_COMP_VISIBLE')
        self.assertEqual(hide['args_list'][1:], [stage.eca.native.flag(False), stage.b.lit(100070, p.TEAM_PANEL)])
        valid = stage.skip.node(root, 2112719040000050)
        self.assertEqual(valid['args_list'][0]['args_list'].pop()['args_list'][-1], stage.b.lit(100046, 0))
        for key in (2112719040000048, 498086070978211):
            paint = stage.skip.node(root, key)
            body, = [a['args_list'] for a in stage.b.walk(root) if a.get('arg_type') == 100022
                     and any(child is paint for child in a['args_list'])]
            visibility = body.pop(body.index(paint) + 1)
            self.assertEqual(visibility['args_list'][2], paint['args_list'][1])
        self.assertEqual(d, source)

    def test_slow_or_dead_heroes_do_not_heal_from_old_buff_actions(self):
        p = stage.polish
        for path, tid, action, timed in (
                (p.REGEN_BUFF, 1625518081, 1625518081810125, True),
                (p.SELF_HEAL, 1984061441, 1984061441000157, False)):
            source = stage.market.read(stage.b.MAP / path)
            d = p.guard_heal_action(source, tid, action, timed=timed)
            trigger = d['trigger_dict'][str(tid)]
            body = stage.skip.node(trigger, 1625518081810073)['args_list'][-1]['args_list'] if timed else trigger['action']
            guard, = [a for a in body if str(action) in str(a)]
            for case in ('live', 'fake_dead', 'native_dead'):
                v = LateActionVM(d)
                v.current = v.core
                if case == 'fake_dead':
                    v.owner.tags.add('已死亡')
                elif case == 'native_dead':
                    v.owner.alive = False
                v.run([guard])
                self.assertEqual(len(v.heals), int(case == 'live'))

    def test_cast_tail_does_not_read_removed_target_when_wave_is_over(self):
        p = stage.polish
        for path, aoe in ((p.HENGJIANG, True), (p.MANWANG, False)):
            d = p.end_cast_guard(stage.market.read(stage.b.MAP / path), aoe=aoe)
            tail = d['trigger_dict']['893440004']['action'][-1]
            v = LateActionVM(d)
            v.target.valid = False
            v.global_values['当前游戏进程阶段'] = 1
            v.run([tail])
            self.assertEqual(v.hits, [])

    def test_late_ambush_and_dangyang_stop_before_reading_invalid_targets(self):
        p = stage.polish
        for path, ambush in ((p.WHITE_AMBUSH, True), (p.DANGYANG, False)):
            d = p.guard_finished_cast(stage.market.read(stage.b.MAP / path), ambush=ambush)
            tail = d['trigger_dict']['893440004']['action'][-1]
            for case in ('preparation', 'gone', 'marked'):
                v = LateActionVM(d)
                if case == 'preparation':
                    v.global_values['当前游戏进程阶段'] = 1
                elif case == 'gone':
                    v.target.valid = False
                else:
                    v.target.tags.add('已死亡')
                v.run([tail])
                self.assertEqual(v.hits, [])

    def test_victory_reward_event_preserves_payout_and_renders_actual_loot_as_modern_rows(self):
        p = stage.polish
        native = stage.market.read(stage.b.MAP / p.REWARD_EVENT)
        candidate = p.replace_legacy_reward_display(native)
        original = native['sub_trigger']['1150812736']
        fixed = candidate['sub_trigger']['1150812736']
        old_award = stage.skip.actions(stage.skip.node(original, 1150812736000059))
        new_award = stage.skip.actions(stage.skip.node(fixed, 1150812736000059))
        only_render = {1150812736000054, 1150812736000168}
        self.assertEqual([a for a in old_award if a['element_id'] not in only_render],
                         [a for a in new_award if a['element_id'] not in only_render])
        self.assertNotIn(p.LEGACY_REWARD_ROW, str(fixed))
        self.assertIn(p.REWARD_ROW, str(fixed))
        self.assertEqual(stage.skip.node(fixed, 1150812736000047), stage.skip.node(original, 1150812736000047))
        self.assertEqual(stage.skip.node(fixed, 1150812736000273), stage.skip.node(original, 1150812736000273))
        paint = stage.skip.node(fixed, 1150812736000195)
        body = stage.skip.actions(stage.skip.node(fixed, 1150812736000168))
        visible = body[body.index(paint) + 1]
        self.assertEqual(visible['action_type'], 'SET_UI_COMP_VISIBLE')
        self.assertEqual(visible['args_list'][2], paint['args_list'][1])
        assembled = stage.build_project(stage.b.MAP)['maps/map3/' + p.REWARD_EVENT]
        self.assertEqual(assembled['sub_trigger']['1150812736'], fixed)
        expected_death = stage.guards.hook_death(native)
        for tid, trigger in assembled['sub_trigger'].items():
            if tid != '1150812736':
                self.assertEqual(trigger, expected_death['sub_trigger'][tid])

    def test_huang_launch_and_hit_only_while_targets_valid_in_combat(self):
        p = stage.polish
        source = stage.market.read(stage.b.MAP / p.HUANG)
        patched = p.huang(source)
        v = LateActionVM(patched)
        v.shot()
        v.callback()
        self.assertEqual(v.hits, [100.25])
        self.assertEqual(len(v.deleted), 1)
        for when in ('before_launch', 'before_hit'):
            for invalid in ('phase', 'target', 'pseudo'):
                with self.subTest(when=when, invalid=invalid):
                    v = LateActionVM(patched)
                    if when == 'before_hit':
                        v.shot()
                    if invalid == 'phase':
                        v.global_values['当前游戏进程阶段'] = 1
                    elif invalid == 'target':
                        v.target.valid = False
                    else:
                        v.target.tags.add('已死亡')
                    if when == 'before_hit':
                        v.callback()
                        self.assertEqual(len(v.deleted), 1)
                    else:
                        v.shot()
                        self.assertEqual(v.callbacks, [])
                    self.assertEqual(v.hits, [])

    def test_lv_follow_up_never_reads_a_removed_target_or_attacks_a_friend(self):
        p = stage.polish
        pdoc = p.lv(stage.market.read(stage.b.MAP / p.LV))
        mover = stage.skip.node(pdoc, 893440004974051)
        guard = mover['args_list'][5]['args_list'][-1]
        for situation in ('ok', 'prep', 'gone', 'friend', 'no_ai_target'):
            v = LateActionVM(pdoc)
            if situation == 'prep':
                v.global_values['当前游戏进程阶段'] = 1
            elif situation == 'gone':
                v.target.valid = False
            elif situation == 'friend':
                v.aim = v.owner
            elif situation == 'no_ai_target':
                v.aim = None
            v.run([guard])
            self.assertEqual(v.orders, [v.target] if situation == 'ok' else [], situation)

    def test_red_debug_button_has_no_active_callback_and_is_never_shown(self):
        p = stage.polish
        phase = stage.market.read(stage.b.MAP / stage.PHASE_PATH)
        hud = stage.market.read(stage.b.MAP / 'ui/GameHUD.json')
        p.hide_debug_win(phase, hud)
        self.assertEqual(stage.skip.node(phase, p.DEBUG_SHOW)['args_list'][1], stage.eca.native.flag(False))
        for n in stage.b.walk(phase):
            if n.get('event_type') == 'TRIGGER_COMPONENT_EVENT' and '阶段确认按钮_2' in str(n['args_list']):
                self.assertFalse(n['enable'])
