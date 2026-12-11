from collections import Counter
import os
from pathlib import Path
import unittest

import y3_run_hud_refine as r


h = r.h


class RunHUDRefineTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = Path(os.environ.get('Y3_RUN_HUD_REFINE_SOURCE', h.b.MAP))
        cls.docs = r.build(cls.base)

    def old(self, path):
        return h.m.read(self.base / path)

    def test_static_toggles_only_open_when_the_panel_is_hidden(self):
        for rel, tid, panel in ((h.eca.CHEAT, r.CARD_OPEN, r.CARD_PANEL), (h.EQUIP, None, r.GEAR_PANEL)):
            orig, revised = self.old(rel), self.docs[rel]
            if tid:
                orig, revised = [x['sub_trigger'][tid] for x in (orig, revised)]
            self.assertEqual(revised['event'], orig['event'])
            route, = revised['action']
            self.assertEqual(h.actions(route, False), orig['action'])
            close, = h.actions(route)
            self.assertEqual(close['args_list'], [h.player, h.flag(False), h.comp(panel)])
            self.assertEqual(route['args_list'][0]['args_list'][0]['args_list'][0],
                             r.visible(h.player, h.comp(panel)))

    def test_hero_toggle_uses_the_native_abort_control(self):
        orig = self.old(h.RECRUIT)
        revised = self.docs[h.RECRUIT]
        abort = orig['sub_trigger']['889680646']
        self.assertEqual(revised['sub_trigger']['889680646'], abort)
        t = revised['sub_trigger'][r.HERO_OPEN]
        first, = t['action']
        route, = h.actions(first)
        close, = h.actions(route)
        self.assertEqual(close['action_type'], 'TRIGGER_UI_EVENT')
        self.assertEqual(close['args_list'][1], h.node(abort, 2101241001000272)['args_list'][2])
        self.assertEqual(close['args_list'][2], h.b.text('choosePartnerAbort'))
        nested, = h.actions(route, False)
        self.assertEqual(h.actions(nested), orig['sub_trigger'][r.HERO_OPEN]['action'])

    def test_right_rail_is_hidden_and_cannot_create_cards(self):
        hud = self.docs[h.HUD]
        self.assertFalse(h.part(hud, h.ui.BAG)['visible'])
        actions = self.docs[h.BAG]['action']
        self.assertEqual(actions[0]['args_list'][1:], [h.flag(False), h.comp(h.ui.BAG)])
        self.assertNotIn('CREATE_UI_PREFAB_INSTANCE', str(actions))
        self.assertIn(h.POOL_BUTTON, str(self.docs[h.m.GRANT]['action']))
        self.assertNotIn(h.BOARD, self.docs)
        fly = self.old(h.BOARD)['anim_data'][h.ui.uid('card/animation')]
        for kind in ('group', 'flash', 'sparks'):
            item, = [t for t in fly['dt'] if t['name'] == h.ui.uid('card/' + kind)]
            move, = [t for t in item['dt'] if t['tp'] == 1]
            self.assertIn(h.ui.move(1870, 50), [v['val'] for v in move['dt'].values()])

    def test_reward_preview_uses_native_lookup_and_only_writes_ui_or_locals(self):
        t = self.docs[h.stage.PHASE_PATH]['sub_trigger'][str(h.TIMER_TRIGGER)]
        self.assertEqual(self.old(h.stage.PHASE_PATH)['sub_trigger'][str(h.TIMER_TRIGGER)]['event'], t['event'])
        ops = [n for n in h.b.walk(t['action']) if 'action_type' in n]
        self.assertIn('SET_UI_COMP_LOADINGBAR_CURRENT_VALUE', {x['action_type'] for x in ops})
        self.assertTrue(all(x['args_list'][0]['args_list'][0]['items'][-1] == 'local'
                            for x in ops if x['action_type'] == 'SET_VARIABLE'))
        loop, = [n for n in ops if n['action_type'] == 'TRAVERSE_TABLE_NEW']
        original = h.node(self.old(h.stage.REWARD_PATH), 2102819000000024)
        self.assertEqual(loop['args_list'][0], original['args_list'][0])
        self.assertIn('GET_TIMER_REMAINING_TIME', str(t))
        self.assertIn('现在清完可得', str(t))
        self.assertIn('待开战', str(t))
        gauge = h.part(self.docs[h.HUD], h.uid('reward/gauge'))
        for k in ('bg_image', 'image', 'title_label'):
            self.assertEqual(len([n for n in gauge['children'] if n['uid'] == gauge[k]]), 1)

    def test_new_ids_do_not_add_duplicates(self):
        scan = lambda d: Counter(n['element_id'] for n in h.b.walk(d) if 'element_id' in n)
        for path, modified in self.docs.items():
            if 'global_trigger' not in path:
                continue
            before, after = scan(self.old(path)), scan(modified)
            self.assertTrue(all(after[k] <= max(1, before[k]) for k in after), path)
