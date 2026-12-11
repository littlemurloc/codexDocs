from collections import Counter
from copy import deepcopy
import os
from pathlib import Path
import unittest

import y3_guard_ranged_passives as fix
from y3_hero_repair_p1_shared import walk
from y3_hero_repair_publish import MAP


def evaluate(actions, skill, row, trace):
    def compare(rule):
        kind = rule['condition_type']
        trace.append(kind)
        if kind == 'TYPE_IS_EXIST':
            return skill is not None
        if kind == 'ABILITY_TYPE_COMPARE':
            return skill['type'] == rule['args_list'][2]['args_list'][0]
        if kind == 'ABILITY_HAS_TAG':
            return rule['args_list'][1]['args_list'][0] in skill['tags']
        if kind == 'OR':
            return any(row == r['args_list'][2]['args_list'][0] for r in rule['args_list'][0]['args_list'])
        raise AssertionError(kind)

    for a in actions:
        if a['action_type'] == 'IF_THEN_ELSE':
            conditions, yes, no = a['args_list']
            valid = all(compare(c) for c in conditions['args_list'])
            evaluate((yes if valid else no)['args_list'], skill, row, trace)
        else:
            trace.append(a['action_type'])


class DamageSkillGuardTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = Path(os.environ.get('Y3_RANGED_GUARD_SOURCE', MAP))
        cls.docs = fix.build(cls.root)

    def test_nil_never_dereferences_skill_and_existing_filter_still_works(self):
        for rel, (tid, _) in fix.TARGETS.items():
            actions = self.docs[rel]['trigger_dict'][tid]['action']
            trace = []
            evaluate(actions, None, 7, trace)
            self.assertEqual(trace, ['TYPE_IS_EXIST'])
            for skill, row, should_apply in [({'type': 1, 'tags': {'远程普攻'}}, 7, True),
                                             ({'type': 1, 'tags': {'远程普攻'}}, 9, True),
                                             ({'type': 1, 'tags': {'远程普攻'}}, 4, False),
                                             ({'type': 1, 'tags': set()}, 7, False),
                                             ({'type': 3, 'tags': {'远程普攻'}}, 7, False)]:
                with self.subTest(file=rel, skill=skill, row=row):
                    trace = []
                    evaluate(actions, skill, row, trace)
                    self.assertEqual(trace.count('SET_CUR_DAMAGE'), int(should_apply))

    def test_keeps_native_event_registration_effect_and_ids(self):
        for rel, (tid, _) in fix.TARGETS.items():
            old = fix.load(self.root / rel)
            new = deepcopy(self.docs[rel])
            t = new['trigger_dict'][tid]
            outer, = t['action']
            exists, = outer['args_list'][0]['args_list']
            self.assertEqual(exists['args_list'], [fix.DAMAGE_ABILITY])
            nested, = outer['args_list'][1]['args_list']
            self.assertEqual(t['condition'], [])
            t['condition'] = nested['args_list'][0]['args_list']
            t['action'] = nested['args_list'][1]['args_list']
            self.assertEqual(old, new)
            ids = lambda d: Counter(n['element_id'] for _, n in walk(d) if 'element_id' in n)
            before, after = ids(old), ids(self.docs[rel])
            self.assertEqual(sum(after.values()) - sum(before.values()), 3)
            self.assertTrue(all(after[k] <= max(1, before[k]) for k in after))
