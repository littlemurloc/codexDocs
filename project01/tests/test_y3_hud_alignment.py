from collections import Counter
from copy import deepcopy
import os
from pathlib import Path
import unittest

import y3_hud_alignment as fix


h = fix.h


class HUDAlignmentTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path(os.environ.get('Y3_HUD_ALIGNMENT_SOURCE', h.b.MAP))
        cls.new = fix.build(root)
        cls.old = {p: h.m.read(root / p) for p in cls.new}

    def test_flight_stays_visible_and_hits_the_actual_pool(self):
        board, hud = [self.new[p] for p in (h.BOARD, h.HUD)]
        button = h.part(hud, h.POOL_BUTTON)
        area, = [n for n in hud['children'] if button in n.get('children', [])]
        root = h.part(board, h.ui.uid('card/root'))
        self.assertEqual(area['adapter_option'][:4], root['adapter_option'][:4])
        self.assertEqual(area['adapter_option'][5::2], root['adapter_option'][5::2])
        self.assertEqual(button['event_list'], h.part(self.old[h.HUD], h.POOL_BUTTON)['event_list'])
        anim = board['anim_data'][h.ui.uid('card/animation')]
        (ax, ay), (aw, ah) = fix.geometry(area)
        (bx, by), _ = fix.geometry(button)
        target = (ax - aw / 2 + bx, ay - ah / 2 + by)
        self.assertEqual(target, (1870, 50))
        for key in fix.LAYERS:
            uid = h.ui.uid('card/' + key)
            ch, = [n for n in anim['dt'] if n['name'] == uid]
            move, = [n['dt'] for n in ch['dt'] if n['tp'] == 1]
            source = h.part(board, uid)['pos_data']['items'][:2]
            self.assertEqual(move[str(h.ui.DEPART_FRAME)]['val'], h.ui.move(*source))
            mid = move[str(h.ui.DEPART_FRAME + 10)]['val']['items'][2:]
            self.assertTrue(source[0] < mid[0] < target[0] and target[1] < mid[1] < source[1])
            self.assertEqual(move[str(h.ui.ARRIVE_FRAME)]['val'], h.ui.move(*target))
            old_ch, = [n for n in self.old[h.BOARD]['anim_data'][h.ui.uid('card/animation')]['dt']
                       if n['name'] == uid]
            self.assertEqual([n for n in ch['dt'] if n['tp'] != 1], old_ch['dt'])
        pulse = h.node(self.new[h.m.GRANT], 454042342989601)
        self.assertEqual(pulse['args_list'][1], h.comp(h.POOL_BUTTON))

    def test_native_animation_is_the_only_translation_driver(self):
        doc = self.new[h.m.GRANT]
        self.assertNotIn('飞牌起点', str(doc))
        self.assertNotIn('GET_UI_COMP_WORLD_POS', str(doc))
        old = self.old[h.m.GRANT]
        for eid in (454042342985226, 454042342985209):
            self.assertEqual(h.node(doc, eid), h.node(old, eid))
        others = self.old[h.BOARD]['anim_data']
        actual = self.new[h.BOARD]['anim_data']
        self.assertEqual([key for key in others if actual[key] != others[key]], [h.ui.uid('card/animation')])

    def test_centered_timeline_is_behind_the_start_button(self):
        hud, phase = [self.new[p] for p in (h.HUD, fix.PHASE)]
        pane = h.part(hud, h.uid('reward'))
        (x, y), (_, height) = fix.geometry(pane)
        self.assertAlmostEqual(x, 960, delta=1)
        self.assertAlmostEqual(y + height / 2, 925, delta=1)
        self.assertFalse(pane.get('open_adapter'))
        old = h.part(self.old[h.HUD], h.uid('reward'))
        self.assertEqual(pane['children'], old['children'])
        self.assertEqual(h.part(hud, fix.START), h.part(self.old[h.HUD], fix.START))
        t = phase['sub_trigger'][str(h.TIMER_TRIGGER)]
        move = [n for n in h.b.walk(t) if n.get('action_type') == 'SET_UI_COMP_POSITION_NO_TRANS'
                and n['args_list'][1] == h.comp(fix.START)]
        self.assertFalse(move)
        self.assertEqual(hud['children'][hud['children'].index(pane) + 1]['uid'], fix.PHASE_UI)
        copies = deepcopy(phase)
        copies['sub_trigger'][str(h.TIMER_TRIGGER)] = self.old[fix.PHASE]['sub_trigger'][str(h.TIMER_TRIGGER)]
        self.assertEqual(copies, self.old[fix.PHASE])
        ids = lambda d: Counter(n['element_id'] for n in h.b.walk(d) if 'element_id' in n)
        before, after = ids(self.old[fix.PHASE]), ids(phase)
        self.assertFalse([k for k, v in after.items() if v > max(1, before[k])])

    def test_upgrade_preserves_start_and_timeline_geometry(self):
        path = os.environ.get('Y3_HUD_RESTORE_START_SOURCE')
        if not path:
            self.skipTest('set Y3_HUD_RESTORE_START_SOURCE to the installed alignment baseline')
        source = Path(path)
        result = fix.restore_installed_start(source)
        self.assertEqual(set(result), {h.HUD, fix.PHASE})
        original = h.m.read(source / h.HUD)
        hud = result[h.HUD]
        self.assertEqual({n['uid']: n for n in original['children']},
                         {n['uid']: n for n in hud['children']})
        pane = h.part(hud, h.uid('reward'))
        self.assertEqual(hud['children'][hud['children'].index(pane) + 1]['uid'], fix.PHASE_UI)
        _, draw, clear = fix.render_loops(result[fix.PHASE])
        self.assertNotIn(fix.START, str([draw, clear]))
        self.assertIn(fix.LIMIT, str(draw))
