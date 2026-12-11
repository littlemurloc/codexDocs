import os
from pathlib import Path
import unittest

import y3_card_flight_registry as sync


h = sync.h


class CardFlightRegistryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.map = Path(os.environ.get('Y3_CARD_FLIGHT_SOURCE', h.b.MAP))
        cls.payload = sync.build(cls.map)

    def test_eca_and_both_ui_stores_point_to_the_same_flight(self):
        old = h.m.read(self.map / sync.REGISTRY)
        board = h.m.read(self.map / h.BOARD)
        runtime = self.payload[sync.REGISTRY]
        self.assertEqual(set(self.payload), {sync.REGISTRY})
        self.assertEqual(runtime[sync.FLIGHT], board['anim_data'][sync.FLIGHT])
        self.assertEqual({k: v for k, v in runtime.items() if k != sync.FLIGHT},
                         {k: v for k, v in old.items() if k != sync.FLIGHT})

    def test_runtime_flight_ends_at_pool_not_the_old_side_panel(self):
        runtime = self.payload[sync.REGISTRY][sync.FLIGHT]
        for key in ('group', 'flash', 'sparks'):
            ch, = [n for n in runtime['dt'] if n['name'] == h.ui.uid('card/' + key)]
            pos, = [n['dt'] for n in ch['dt'] if n['tp'] == 1]
            self.assertEqual(pos[str(h.ui.DEPART_FRAME)]['val']['items'][2:], [960, 812])
            self.assertEqual(pos[str(h.ui.ARRIVE_FRAME)]['val']['items'][2:], [1870, 50])
            self.assertNotIn([1777.8125, 517.1861], [entry['val']['items'][2:] for entry in pos.values()])
