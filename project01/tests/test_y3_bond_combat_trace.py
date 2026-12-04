"""Verify pilot diagnostics use the native target once and never issue an order."""

from collections import Counter
from copy import deepcopy
import unittest

from test_y3_bond_combined_stage import stage


class CombatTraceTest(unittest.TestCase):
    def test_movement_keeps_native_condition_and_order(self):
        trace = stage.combat_trace
        source = stage.market.read(stage.b.MAP / stage.PHASE_PATH)
        candidate = deepcopy(source)
        trace.hook_movement(candidate)
        traced = deepcopy(candidate['sub_trigger'][trace.MOVEMENT])
        for gate_id in (819237541000107, 819237541000129):
            gate = stage.skip.node(traced['action'], gate_id)
            assign, recording, command = stage.skip.actions(gate)
            self.assertEqual(assign['action_type'], 'SET_VARIABLE')
            self.assertIn(trace.TRACE_KEYS[0], str(recording))
            self.assertIn(trace.TRACE_KEYS[1], str(gate['args_list'][2]))
            self.assertEqual(command['args_list'][1]['args_list'][0]['sub_type'], 19)
            command['args_list'][1]['args_list'][0] = assign['args_list'][1]
            stage.skip.actions(gate)[:] = [command]
            gate['args_list'][2]['args_list'].pop()
        original = source['sub_trigger'][trace.MOVEMENT]
        self.assertEqual(dict(traced, var_data=original['var_data']), original)
        ids = Counter(n['element_id'] for n in stage.b.walk(candidate['sub_trigger'][trace.MOVEMENT])
                      if 'element_id' in n)
        self.assertTrue(all(count == 1 for key, count in ids.items() if key >= 819237541980001))

    def test_banner_logs_actual_reason_before_native_ui_actions(self):
        trace = stage.combat_trace
        source = stage.market.read(stage.b.MAP / trace.STAGE_UI)
        candidate = trace.stage_banner(source)
        record = candidate['action'].pop(0)
        self.assertEqual(record['action_type'], 'PRINT_MESSAGE_ACTION_TO_DIALOG')
        self.assertIn('阶段名称', str(record))
        self.assertEqual(candidate, source)
