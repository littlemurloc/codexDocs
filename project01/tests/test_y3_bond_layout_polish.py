"""Check that the native layout fixes stay within their viewport and bindings."""

import unittest

from test_y3_bond_combined_stage import stage


class LayoutPolishTest(unittest.TestCase):
    def test_hero_badges_use_fixed_in_card_bounds(self):
        layout = stage.layout
        native = stage.market.read(stage.b.MAP / layout.HERO_OFFER)
        candidate = layout.hero_badges(native)
        badges = [n for n in stage.b.walk(candidate) if n.get('name') == '品质']
        self.assertEqual(len(badges), 3)
        for badge in badges:
            self.assertFalse(badge['size_adaptive'] or badge['open_adapter'])
            w, h = badge['size']['items']
            x, y = badge['pos_data']['items'][:2]
            self.assertLess(w / 2, x)
            self.assertLess(y + h / 2, 416.67)

    def test_roster_fits_nine_full_rows_without_wrapping_above_minimap(self):
        layout = stage.layout
        native = stage.market.read(stage.b.MAP / layout.TEAM_ROW)
        tile = layout.compact_roster(native)['data']
        board = stage.market.read(stage.b.MAP / stage.feedback_ui.BOARD)
        layout.constrain_roster(board)
        root = stage.feedback_ui.tree_part(board, stage.polish.TEAM_PANEL)
        grid = stage.feedback_ui.tree_part(root, layout.TEAM_GRID)
        row_w, row_h = tile['size']['items']
        w, h = grid['size']['items']
        _, gap = grid['grid_space']['items']
        self.assertGreaterEqual(w, row_w + 10)
        self.assertGreaterEqual(h, 9 * row_h + 8 * gap + 10)
        x, y = root['pos_data']['items'][:2]
        self.assertGreater(x - w / 2, 0)
        self.assertGreaterEqual(y - h / 2, 180)
        self.assertLess(w, 2 * row_w + 10)

    def test_blank_settlement_reward_has_no_visible_preview_icon(self):
        layout = stage.layout
        source = stage.market.read(stage.b.MAP / layout.REWARD_ROW)
        candidate = layout.no_preview_reward_icon(source)
        icon, = [n for n in stage.b.walk(candidate) if n.get('name') == '图标']
        self.assertEqual(icon['image'], 999)
        self.assertFalse(icon['visible'])
