"""Structural regression checks against the saved Y3 source map."""

from collections import Counter
from copy import deepcopy
import os
from pathlib import Path
import unittest

import y3_run_hud as h


class RunHUDTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = Path(os.environ.get('Y3_RUN_HUD_SOURCE', h.b.MAP))
        cls.docs = h.build(cls.source)

    def old(self, rel):
        return h.m.read(self.source / rel)

    def test_buttons_share_existing_effects_and_conditions(self):
        for key, rel, sub in (('hero', h.RECRUIT, '554136322'), ('card', h.eca.CHEAT, '411075303'),
                              ('gear', h.EQUIP, None)):
            old, new = self.old(rel), deepcopy(self.docs[rel])
            if sub:
                old, new = (d['sub_trigger'][sub] for d in (old, new))
            click = new['event'].pop()
            self.assertEqual(click['event_type'], 'TRIGGER_COMPONENT_EVENT')
            self.assertEqual(click['args_list'], [h.b.lit(100067, h.KEYS[key])])
            view = h.part(self.docs[h.HUD], h.uid('open/' + key))
            self.assertEqual([x['name'] for x in view['event_list']], [h.KEYS[key]])
            self.assertEqual(new, old)

    def test_four_column_viewports_and_owned_card_prefab(self):
        board = self.docs[h.BOARD]
        widget = h.part(board, h.TAB)
        self.assertEqual(widget['item_list'][0], [h.uid('owned/button'), h.uid('owned/pane')])
        for key in (*h.GRIDS, h.uid('owned/grid')):
            grid = h.part(board, key)
            self.assertFalse(grid['size_adaptive'])
            self.assertTrue(grid['scroll_bar_enable'])
            self.assertEqual(grid['grid_count']['items'], [0, 4])
            wx = 4 * grid['grid_size']['items'][0] + 3 * grid['grid_space']['items'][0] + 10
            self.assertLessEqual(wx, grid['size']['items'][0])
        cards = self.docs[h.GATHER]
        event = cards['sub_trigger'][str(h.POOL_TRIGGER)]
        self.assertIn(h.POOL_TRIGGER, h.actions(h.node(cards, 875815623989998)))
        self.assertEqual(event['event'][0]['args_list'], [h.b.lit(100067, h.NEW_POOL_EVENT)])
        self.assertIn('军令卡牌base-表', str(event['action']))
        self.assertIn('是否已抽取', str(event['action']))
        self.assertNotIn('是否格子展示', str(event['action']))
        self.assertIn(self.docs[h.PREFAB]['key'], str(self.docs[h.PREFAB_INDEX]))
        self.assertIn(self.docs[h.PREFAB]['key'], str(event['action']))
        self.assertEqual(cards['sub_trigger']['2078216939'], self.old(h.GATHER)['sub_trigger']['2078216939'])

    def test_flight_targets_pool_not_legacy_right_slots(self):
        fly = self.docs[h.BOARD]['anim_data'][h.ui.uid('card/animation')]
        card, = [t for t in fly['dt'] if t['name'] == h.ui.uid('card/group')]
        move, = [d for d in card['dt'] if d['tp'] == 1]
        self.assertEqual(move['dt'][str(h.ui.ARRIVE_FRAME)]['val'], h.ui.move(1870, 50))
        grant = self.docs[h.m.GRANT]
        original = self.old(h.m.GRANT)
        op = lambda doc, name: [n for n in h.b.walk(doc['action']) if n.get('action_type') == name]
        self.assertEqual(op(grant, 'SET_TABLE_VALUE_ND'), op(original, 'SET_TABLE_VALUE_ND'))
        self.assertNotIn(h.stage.feedback.BAG_PENDING, str(grant['action']))
        self.assertIn(h.NEW_POOL_EVENT, str(grant['action']))
        self.assertIn(h.m.PILOT_KIND, str(h.node(self.docs[h.BAG], 303522606000520)['args_list'][0]))

    def test_reward_hud_reads_existing_timer_and_table_without_writes(self):
        doc = self.docs[h.stage.PHASE_PATH]
        ticker = doc['sub_trigger'][str(h.TIMER_TRIGGER)]
        self.assertEqual(ticker['event'][0]['event_type'], 'GAME_ELAPSE_REPEAT')
        self.assertEqual(ticker['event'][0]['args_list'], [h.b.f(1)])
        native = self.old(h.stage.REWARD_PATH)
        elapsed = h.node(native, 2102819000000043)['args_list'][1]
        self.assertIn(elapsed, list(h.b.walk(ticker['action'])))
        for key in ('快档秒数', '中档秒数', '保底徽章', '中木', '快金币', '波次奖励_计时状态',
                    h.eca.function_id(4)):
            self.assertIn(key, str(ticker['action']))
        ops = {n['action_type'] for n in h.b.walk(ticker['action']) if 'action_type' in n}
        self.assertLessEqual(ops, {'IF_THEN_ELSE', 'PICK_PLAYER_DO_ACTION', 'SET_UI_COMP_TEXT',
                                   'SET_UI_COMP_VISIBLE', 'SET_VARIABLE'})
        self.assertEqual(doc['sub_trigger']['1252758182'],
                         self.old(h.stage.PHASE_PATH)['sub_trigger']['1252758182'])

    def test_new_ids_and_ui_layout_are_well_formed(self):
        for rel, doc in self.docs.items():
            if 'global_trigger' not in rel:
                continue
            count = lambda d: Counter(n['element_id'] for n in h.b.walk(d) if 'element_id' in n)
            before, after = count(self.old(rel)), count(doc)
            self.assertTrue(all(after[k] == 1 for k in after if k not in before), rel)
            self.assertTrue(all(after[k] <= before[k] for k in after if k in before), rel)
        for rel in (h.HUD, h.BOARD):
            ids = [n['uid'] for n in h.b.walk(self.docs[rel]) if 'uid' in n]
            self.assertEqual(len(ids), len(set(ids)))


if __name__ == '__main__':
    unittest.main()
