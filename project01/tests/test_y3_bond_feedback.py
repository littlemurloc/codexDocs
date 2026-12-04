"""Check presentation follows a committed purchase or effect."""

import unittest

from test_y3_bond_combined_stage import UnitModel, stage


ui = stage.feedback_ui
fb = stage.feedback


class FeedbackModel(UnitModel):
    def __init__(self):
        super().__init__(rolls=(120,))
        self.output = []
        self.limit = 75
        self.resource = stage.eca.RESOURCES[19]
        self.next_timer = 1
        self.timers = set()
        self.arrivals = []
        self.published = []

    def test(self, expression):
        if expression['condition_type'] == 'STRING_COMPARE':
            lhs, op, rhs = map(self.value, expression['args_list'])
            assert op == '=='
            return lhs == rhs
        if expression['condition_type'] == 'INTEGER_COMPARE':
            lhs, op, rhs = map(self.value, expression['args_list'])
            if op == '<=':
                return lhs <= rhs
            if op == '<':
                return lhs < rhs
        if expression['condition_type'] == 'IS_TIMER_VALID':
            return self.value(expression['args_list'][0]) in self.timers
        return super().test(expression)

    def value(self, expression):
        op, args = expression['sub_type'], expression['args_list']
        if op in ('GET_ABILITY_CONF_STR_ATTR', 'GET_ICON_BY_ABILITY_TYPE'):
            return f'{op}:{self.value(args[0])}'
        if op == 'GET_INTEGER_KV':
            return self.kv.get(tuple(map(self.value, args)), 0)
        if op == 'GET_NEW_TIMER_KV':
            return self.kv.get(tuple(map(self.value, args)), -1)
        if op == 'IS_TIMER_VALID':
            return self.value(args[0]) in self.timers
        if op == 'CURRENT_EXPIRED_TIMER':
            return -1
        if op == stage.recruit.INDEX:
            return 1
        if op == 'GET_UI_PREFAB_CHILD_BY_PATH':
            return self.value(args[1])
        if op == fb.BAG_REFRESH:
            actor, limit = map(self.value, args)
            self.published.append((actor, limit, self.kv[actor, fb.BAG_PENDING]))
            return
        if op == 6 and args and self.name(expression) == '玩家卡牌背包格子上限':
            return 18
        if op == 'ANY_VAR_TO_STR':
            return f'{self.value(args[0]):g}'
        if op == 'STR_JOIN':
            return ''.join(map(self.value, args))
        if op == stage.eca.MONEY_FID:
            player, resource, amount = map(self.value, args)
            previous = self.balances.get((player, resource), 0)
            self.balances[player, resource] = min(self.limit, previous + amount)
            return
        return super().value(expression)

    def run(self, actions):
        for action in actions:
            op = action['action_type']
            if op in ('SET_UI_COMP_TEXT', 'SET_UI_COMP_VISIBLE', 'PLAY_UI_COMP_ANIM_NEW',
                      'SET_UI_COMP_IMAGE_NEW', 'SET_UI_COMP_ANIM_SCALE'):
                self.output.append((op, *map(self.value, action['args_list'])))
            elif op == 'RUN_ONCE_TIMER':
                handle, delay, _ = action['args_list']
                assert self.value(delay) > ui.FLY_FRAMES / ui.FLY_FPS
                self.values[self.name(handle)] = self.next_timer
                self.timers.add(self.next_timer)
                self.next_timer += 1
            elif op == 'RUN_ONCE_TIMER_NO_SAVE':
                delay, callback = action['args_list']
                self.arrivals.append((self.value(delay), callback['args_list']))
            else:
                super().run([action])
        return self.result


class FeedbackTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files = stage.build_project(stage.b.MAP)

    def receipt(self):
        grant = self.files['maps/map3/' + stage.market.GRANT]
        success = stage.skip.actions(stage.skip.node(grant['action'], 454042342980022))
        reveal, = [a for a in success if ui.uid('card/animation') in str(a)]
        return [reveal]

    def buyer(self, card, *, overflow=False):
        model = FeedbackModel()
        model.values.update({'执行玩家': 1, '处理技能类型': stage.CARDS[card], 'index': card, fb.OVERFLOW: overflow})
        return model

    def test_wood_notice_reports_actual_increase_without_a_second_roll(self):
        function = self.files['maps/map3/' + stage.fnpath(stage.eca.NAMES[2])]
        for remaining in (50, 0):
            model = FeedbackModel()
            model.balances[1, model.resource] = model.limit - remaining
            model.functions[stage.eca.function_id(2)] = function
            model.invoke(stage.eca.function_id(2), 1, 19)
            self.assertEqual(model.bounds, [(30, 300)])
            if not remaining:
                self.assertEqual(model.output, [])
                continue
            self.assertEqual([op[-1] for op in model.output if op[0] == 'SET_UI_COMP_TEXT'],
                             ['征材', '即时获得木头', '+50'])
            self.assertEqual(model.output[-1], ('PLAY_UI_COMP_ANIM_NEW', 1, ui.uid('wood/animation')))

    def test_skip_notice_uses_completed_fast_reward_scope_only(self):
        reward = self.files['maps/map3/' + stage.REWARD_PATH]
        render = stage.skip.actions(stage.skip.node(reward, 2102819014000013))
        notice = render[0]
        model = FeedbackModel()
        model.picked_player = 1
        model.values.update({'奖励档位': '中档', '实际用时': 42})
        model.values['操作'] = 1
        model.run([notice])
        self.assertEqual([op[-1] for op in model.output], ['波次奖励 · 中档', '用时 42 秒'])
        model.output.clear()
        model.values['操作'] = stage.skip.SKIP_REWARD_OP
        model.run([notice])
        self.assertEqual([op[-1] for op in model.output], ['不战而胜 · 快档', '本波自动通过'])
        self.assertEqual(render[-1]['args_list'][1]['args_list'], [ui.SCROLL])

    def test_rescue_float_is_on_rescued_hero_after_native_buff_success(self):
        rescue = self.files['maps/map3/' + stage.fnpath(stage.guards.NAMES[34])]
        gain, = [n for n in stage.b.walk(rescue['action']) if n.get('action_type') == 'IF_THEN_ELSE'
                 and any(a.get('action_type') == 'CREATE_HARM_TEXT_NEW' for a in stage.skip.actions(n))]
        self.assertIn('保命效果实例', str(gain['args_list'][0]))
        self.assertEqual(gain['args_list'][0]['args_list'][0]['condition_type'], 'TYPE_IS_EXIST')
        display = stage.skip.actions(gain)[-1]
        self.assertEqual(display['args_list'][2]['args_list'], ['绝处逢生'])
        self.assertIn('即将死亡的英雄', str(display['args_list'][0]))

    def test_acquisition_animates_all_purchases_but_not_automatic_bundle_gifts(self):
        for card, gift in ((18, False), (19, False), (42, False), (43, False), (43, True)):
            model = self.buyer(card)
            model.kv[1, fb.FREE_ROW] = card if gift else 0
            model.run(self.receipt())
            if gift:
                self.assertEqual(model.output, [])
                continue
            self.assertEqual([op[0] for op in model.output], [
                'SET_UI_COMP_IMAGE_NEW', 'SET_UI_COMP_TEXT', 'SET_UI_COMP_VISIBLE', 'PLAY_UI_COMP_ANIM_NEW'])
            self.assertEqual(model.output[1][-1], f'GET_ABILITY_CONF_STR_ATTR:{stage.CARDS[card]}')
            self.assertEqual(model.output[2], ('SET_UI_COMP_VISIBLE', 1, True, ui.uid('card/root')))
            self.assertEqual(model.output[-1][-1], ui.uid('card/animation'))

    def test_rapid_checkout_cannot_repaint_or_restart_a_reveal_in_progress(self):
        model = self.buyer(19)
        model.run(self.receipt())
        model.values['处理技能类型'] = stage.CARDS[42]
        model.output.clear()
        model.run(self.receipt())
        self.assertEqual(model.output, [])
        self.assertEqual(len(model.timers), 1)
        self.assertEqual(len(model.arrivals), 1)
        model.timers.clear()
        model.run(self.receipt())
        self.assertEqual(model.output[1][-1], f'GET_ABILITY_CONF_STR_ATTR:{stage.CARDS[42]}')

    def test_bag_remains_unchanged_until_landing_then_only_landed_row_flashes(self):
        model = self.buyer(19)
        model.run(self.receipt())
        pending = (1, fb.BAG_PENDING)
        render = self.files['maps/map3/' + fb.BAG_PATH]
        hold_gate, = render['action']
        self.assertEqual(model.kv[pending], 19)
        model.run([hold_gate])  # Would hit the native renderer if the positive latch failed.
        self.assertEqual(model.published, [])
        delay, arrival = model.arrivals.pop()
        self.assertGreater(delay, ui.ARRIVE_FRAME / ui.FLY_FPS)
        self.assertAlmostEqual(delay, ui.PUBLISH_FRAME / ui.FLY_FPS)
        model.run(arrival)
        self.assertEqual(model.published, [(1, 18, -19)])
        self.assertEqual(model.kv[pending], 0)
        model.run(arrival)
        self.assertEqual(len(model.published), 1)
        build = stage.skip.actions(stage.skip.node(render, 303522606000520))
        flash = build[-1]
        model.kv[pending] = -19
        for row in (18, 19, 20):
            model.row = row
            model.output.clear()
            model.run([flash])
            self.assertEqual(len(model.output), 3 if row == 19 else 0)
            if row == 19:
                self.assertEqual(model.output[0], ('SET_UI_COMP_VISIBLE', 1, True, '技能卡牌.入袋金光'))
        slot_fx = self.files['maps/map3/' + ui.BAG_PREFAB]['data']['children'][0]['children'][-1]
        self.assertEqual(slot_fx['name'], '入袋金光')
        self.assertFalse(slot_fx['visible'] or slot_fx['swallow_touches'])

    def test_overflow_card_does_not_wait_for_a_nonexistent_bag_slot(self):
        model = self.buyer(18)
        model.run(self.receipt())
        model.values.update({'处理技能类型': stage.CARDS[19], 'index': 19, fb.OVERFLOW: True})
        model.output.clear()
        model.run(self.receipt())
        self.assertEqual(len(model.arrivals), 1)
        self.assertEqual(model.kv[1, fb.BAG_PENDING], 18)
        self.assertEqual(model.output[2], ('SET_UI_COMP_VISIBLE', 1, True, ui.uid('card-hold/root')))
        self.assertEqual(model.output[-1], ('PLAY_UI_COMP_ANIM_NEW', 1, ui.uid('card-hold/animation')))

    def test_animation_nodes_register_on_shared_board_and_hide_at_end(self):
        base = stage.market.read(stage.b.MAP / ui.BOARD)
        stage.layout.constrain_roster(base)
        board = self.files['maps/map3/' + ui.BOARD]
        self.assertEqual(board['children'][:-3], base['children'])
        self.assertEqual({k: board['anim_data'][k] for k in base['anim_data']}, base['anim_data'])
        self.assertEqual(board['ui_anims'][:-3], base['ui_anims'])
        for label, root, duration in (('wood', 'wood/' + ui.ROOT, 60), ('card', 'card/root', ui.FLY_FRAMES),
                                      ('card-hold', 'card-hold/root', ui.HOLD_FRAMES)):
            key = ui.uid(label + '/animation')
            self.assertIn(key, board['ui_anims'])
            anim = board['anim_data'][key]
            root = ui.tree_part(board, ui.uid(root))
            self.assertFalse(root['visible'])
            for n in stage.b.walk(root):
                if 'uid' in n:
                    self.assertFalse(n['swallow_touches'])
                    self.assertEqual(n['event_list'], [])
            self.assertEqual(anim['group'], board['uid'])
            self.assertEqual(anim['max_frame'], duration)
            self.assertEqual(anim['dt'][0]['dt'][0]['dt'], {'0': {'val': True}, str(duration): {'val': False}})
            for track in anim['dt']:
                ui.tree_part(root, track['name'])
        fly = board['anim_data'][ui.uid('card/animation')]['dt'][1]['dt'][0]
        hud = stage.market.read(stage.b.MAP / 'ui/GameHUD.json')
        self.assertEqual(fly['dt'][str(ui.ARRIVE_FRAME)]['val']['items'][2:],
                         ui.tree_part(hud, ui.BAG)['pos_data']['items'][:2])
        self.assertEqual(fly['dt']['0'], fly['dt'][str(ui.DEPART_FRAME)])
        stay = board['anim_data'][ui.uid('card-hold/animation')]['dt'][1]['dt'][0]
        self.assertEqual(stay['dt'], {'0': fly['dt']['0']})
        self.assertGreaterEqual((ui.DEPART_FRAME - ui.REVEAL_FRAME) / ui.FLY_FPS, 1.25)
        face = ui.tree_part(board, ui.uid('card/face'))
        prefab = stage.market.read(stage.b.MAP / ui.CARD_PREFAB)
        native, = [n for n in prefab['data']['children'][0]['children'] if n['name'] == 'bg']
        w, h = face['size']['items']
        self.assertEqual(w / h, 300 / 500)
        self.assertEqual(face['image'], native['image'])
        native_group, = [n for n in prefab['data']['children'][0]['children'] if n['name'] == 'skillName']
        title = ui.tree_part(board, ui.uid('card/title'))
        for actual, expected in zip(title['pos_data']['items'][2:4], native_group['pos_data']['items'][2:4]):
            self.assertAlmostEqual(actual, expected, places=4)
        tracks = {t['tp']: t['dt'] for t in board['anim_data'][ui.uid('card/animation')]['dt'][1]['dt']}
        rotation = tracks[3]
        self.assertEqual(rotation[str(ui.DEPART_FRAME)]['val'], 0)
        self.assertEqual(rotation[str(ui.ARRIVE_FRAME)]['val'], 360)
        scale = lambda frame: tracks[2][str(frame)]['val']['items'][0]
        self.assertGreater(scale(5), scale(ui.REVEAL_FRAME))
        self.assertGreater(scale(ui.ARRIVE_FRAME + 3), scale(ui.ARRIVE_FRAME))
        ring = ui.tree_part(board, ui.uid('card/flash'))
        self.assertEqual(ring['image'], ui.GOLD_RING)
        flash = next(t for t in board['anim_data'][ui.uid('card/animation')]['dt'] if t['name'] == ring['uid'])
        fade = next(t['dt'] for t in flash['dt'] if t['tp'] == 4)
        self.assertGreater(fade['4']['val'], .8)
        self.assertGreater(fade[str(ui.ARRIVE_FRAME + 3)]['val'], .8)
        self.assertEqual(fade[str(ui.FLY_FRAMES - 1)]['val'], 0)
