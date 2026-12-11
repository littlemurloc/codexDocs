from collections import Counter
from copy import deepcopy
import operator
import os
from pathlib import Path
import unittest

import y3_reward_timeline as tl


h = tl.h
OPS = {'<': operator.lt, '<=': operator.le, '>': operator.gt, '==': operator.eq,
       '+': operator.add, '-': operator.sub, '*': operator.mul, '/': operator.truediv}


def play(actions, values, row):
    def expr(node):
        kind, args = node['sub_type'], node['args_list']
        if kind == 1:
            return args[0]
        if kind in (2, 6, 'VARIABLE'):
            name = args[0]['items'][1]
            return values[name]
        if kind in ('ARITHMETIC_OPERATION', 'MATH_OPERATION'):
            return OPS[expr(args[1])](expr(args[0]), expr(args[2]))
        if kind == 'GET_FLOAT_TABLE_VAR_ND':
            return row[expr(args[-1])]
        if kind in ('F2I', 'I2F', 'ANY_VAR_TO_STR'):
            return {'F2I': int, 'I2F': float, 'ANY_VAR_TO_STR': str}[kind](expr(args[0]))
        if kind == 'STR_JOIN':
            return ''.join(map(expr, args))
        raise AssertionError(kind)

    for a in actions:
        kind, args = a['action_type'], a['args_list']
        if kind == 'IF_THEN_ELSE':
            result = all(OPS[expr(op)](expr(lhs), expr(rhs))
                         for lhs, op, rhs in (n['args_list'] for n in args[0]['args_list']))
            play(h.actions(a, result), values, row)
        elif kind == 'SET_VARIABLE':
            values[expr(args[0])['items'][1]] = expr(args[1])
        else:
            raise AssertionError(kind)


def render(t):
    formal, = h.actions(t['action'][1])
    return h.actions(formal)[-1]


class RewardTimelineTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = Path(os.environ.get('Y3_REWARD_TIMELINE_SOURCE', h.b.MAP))
        cls.old = {p: h.m.read(cls.source / p) for p in (h.HUD, tl.PHASE)}
        cls.new = tl.build(cls.source)
        cls.tid = str(h.TIMER_TRIGGER)
        cls.old_t = cls.old[tl.PHASE]['sub_trigger'][cls.tid]
        cls.new_t = cls.new[tl.PHASE]['sub_trigger'][cls.tid]

    def test_only_reward_nodes_changed(self):
        hud, phase = [deepcopy(self.new[p]) for p in (h.HUD, tl.PHASE)]
        key = h.uid('reward')
        for j, n in enumerate(hud['children']):
            if n['uid'] == key:
                hud['children'][j] = h.part(self.old[h.HUD], key)
                break
        self.assertEqual(hud, self.old[h.HUD])
        phase['sub_trigger'][self.tid] = self.old_t
        self.assertEqual(phase, self.old[tl.PHASE])
        self.assertEqual(self.old_t['event'], self.new_t['event'])
        self.assertEqual(self.old_t['action'][0], self.new_t['action'][0])

    def test_tier_boundaries_match_existing_reward_calculation(self):
        old, revised = (h.actions(render(t)) for t in (self.old_t, self.new_t))
        for elapsed, rank, fill, clock in ((0, 3, 0, '00:30'), (22, 3, 24.2, '00:08'),
                                          (30, 3, 33, '00:00'), (31, 2, 35.2666667, '00:14'),
                                          (45, 2, 67, '00:00'), (46, 1, 83.5, '00:00')):
            with self.subTest(elapsed=elapsed):
                v = [{'当前用时': elapsed}, {'当前用时': elapsed}]
                for block, result in zip((old, revised), v):
                    play(block[:-1], result, {'快档秒数': 30, '中档秒数': 45})
                    self.assertEqual(result['当前星档'], rank)
                    self.assertEqual(result['倒计时文本'], clock)
                self.assertAlmostEqual(v[-1]['时间轴进度'], fill)
        v = {'当前用时': 11}
        play(revised[:-1], v, {'快档秒数': 10, '中档秒数': 10})
        self.assertEqual(v['当前星档'], 1)

    def test_rail_fits_its_parent_and_only_has_intended_content(self):
        pane = h.part(self.new[h.HUD], h.uid('reward'))
        self.assertEqual(pane['adapter_option'][:4], [True, False, False, True])
        self.assertFalse(pane['visible'])
        texts = Counter(n['text']['items'][0] for n in h.b.walk(pane) if 'text' in n)
        self.assertEqual(texts, {'': 2, '\u2502': 2, '\u25bc': 1,
                                 '\u2605': 2, '\u2605\u2605': 2, '\u2605\u2605\u2605': 2})
        gauge = h.part(pane, h.uid('reward/gauge'))
        self.assertEqual({gauge[k] for k in ('bg_image', 'image', 'title_label')},
                         {n['uid'] for n in gauge['children']})
        bar = next(n for n in self.new[h.HUD]['children'] if n.get('name') == '战斗次数血量')
        left = pane['pos_data']['items'][0] - tl.WIDTH / 2
        self.assertGreaterEqual(left + tl.LEFT - 28, bar['pos_data']['items'][0] + bar['size']['items'][0] / 2 - 3)
        for parent in h.b.walk(pane):
            if 'size' not in parent:
                continue
            pw, ph = parent['size']['items']
            for child in parent.get('children', ()):
                x, y = child['pos_data']['items'][:2]
                w, height = child['size']['items']
                self.assertTrue(w / 2 <= x <= pw - w / 2, child['name'])
                self.assertTrue(height / 2 <= y <= ph - height / 2, child['name'])

    def test_ui_only_actions_and_references(self):
        pane = h.part(self.new[h.HUD], h.uid('reward'))
        uids = {n['uid'] for n in h.b.walk(pane) if 'uid' in n}
        gate = self.new_t['action'][1]
        for n in h.b.walk(gate):
            if n.get('arg_type') == 100070 and n.get('sub_type') == 1:
                self.assertIn(n['args_list'][0], uids)
            if n.get('action_type') == 'SET_VARIABLE':
                self.assertEqual(n['args_list'][0]['args_list'][0]['items'][-1], 'local')
        self.assertNotIn('GET_UI_COMP_VISIBLE', str(gate))
        ops = {n['action_type'] for n in h.b.walk(gate) if 'action_type' in n}
        self.assertEqual(ops, {'IF_THEN_ELSE', 'SET_VARIABLE', 'TRAVERSE_TABLE_NEW', 'BREAK_LOOP',
                              'PICK_PLAYER_DO_ACTION', 'SET_UI_COMP_VISIBLE', 'SET_UI_COMP_TEXT',
                              'SET_UI_COMP_LOADINGBAR_CURRENT_VALUE', 'SET_UI_COMP_POSITION_NO_TRANS'})
        ids = lambda d: Counter(n['element_id'] for n in h.b.walk(d) if 'element_id' in n)
        before, after = ids(self.old[tl.PHASE]), ids(self.new[tl.PHASE])
        self.assertFalse({k for k in after if after[k] > max(1, before[k])})
