from collections import Counter
import os
from pathlib import Path
import unittest

import y3_run_hud_hotfix as fix


h = fix.h


class HotfixTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = Path(os.environ.get('Y3_RUN_HUD_HOTFIX_SOURCE', h.b.MAP))
        cls.payload = fix.build(cls.source)

    def test_recruit_opens_with_native_flag_and_closes_without_ui_lookup(self):
        old = h.m.read(self.source / h.RECRUIT)
        doc = self.payload[h.RECRUIT]
        trigger = doc['sub_trigger'][fix.FIRST_KEY]
        self.assertEqual(trigger['event'], old['sub_trigger'][fix.FIRST_KEY]['event'])
        self.assertEqual(doc['sub_trigger']['889680646'], old['sub_trigger']['889680646'])
        toggle, = trigger['action']
        self.assertEqual(h.actions(toggle), [h.node(old, 554136322000004)])
        self.assertNotIn('GET_UI_PREFAB_CHILD_BY_PATH', str(toggle))
        close, = [n for n in h.b.walk(h.actions(toggle, False)) if n.get('action_type') == 'DEL_UI_PREFAB_INS']
        self.assertEqual(close['args_list'], h.node(old, 2101241001000274)['args_list'])

    def test_runtime_moves_all_layers_toward_the_anchored_button(self):
        board = self.payload[h.BOARD]
        anim = board['anim_data'][h.ui.uid('card/animation')]
        doc = self.payload[h.m.GRANT]
        moves = [n for n in h.b.walk(doc) if n.get('action_type') == 'SET_UI_COMP_ANIM_POS'
                 and '飞牌目标X' in str(n)]
        for k in fix.CARDS:
            uid = h.ui.uid('card/' + k)
            channel, = [n for n in anim['dt'] if n['name'] == uid]
            self.assertNotIn(1, [n['tp'] for n in channel['dt']])
            self.assertEqual(len([n for n in moves if n['args_list'][1] == h.comp(uid)]), 1)
        for axis in ('X', 'Y'):
            element, = [n for n in h.b.walk(doc) if n.get('action_type') == 'SET_VARIABLE'
                        and f'飞牌目标{axis}' in str(n['args_list'][0])]
            goal = element['args_list'][1]
            self.assertIn(h.b.n(100000, 'GET_UI_COMP_WORLD_POS_' + axis, h.comp(h.POOL_BUTTON)),
                          list(h.b.walk(goal)))
            self.assertIn(h.b.n(100000, 'GET_UI_COMP_WORLD_SCALE_' + axis, h.comp(h.ui.uid('card/root'))),
                          list(h.b.walk(goal)))

    def test_preserve_reward_art_and_do_not_add_duplicate_ids(self):
        before = h.m.read(self.source / h.BOARD)
        self.assertEqual(before['children'], self.payload[h.BOARD]['children'])
        diff = [k for k in before['anim_data'] if before['anim_data'][k] != self.payload[h.BOARD]['anim_data'][k]]
        self.assertEqual(diff, [h.ui.uid('card/animation')])
        scan = lambda d: Counter(n['element_id'] for n in h.b.walk(d) if 'element_id' in n)
        for path in (h.RECRUIT, h.m.GRANT):
            orig, new = scan(h.m.read(self.source / path)), scan(self.payload[path])
            self.assertTrue(all(new[k] <= max(1, orig[k]) for k in new))
