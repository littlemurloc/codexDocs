"""Guard the two rear-row ranged mitigations against skill-less damage."""

from y3_hero_repair_p1_shared import Nodes, ex, load


TARGETS = {
    'ability/134234910.json': ('544759813', 544759813000002),
    'ability/134237143.json': ('1777139717', 1777139717000023),
}
DAMAGE_ABILITY = ex(100014, 'DAMAGE_ABILITY')


def patch(document, tid, failure):
    t = document['trigger_dict'][tid]
    original = t['condition']
    assert [a['condition_type'] for a in original] == ['ABILITY_TYPE_COMPARE', 'ABILITY_HAS_TAG', 'OR']
    assert original[0]['element_id'] == failure
    assert original[0]['args_list'][0] == ex(100182, 'TYPE_OF_ABILITY', DAMAGE_ABILITY)
    assert original[1]['args_list'][0] == DAMAGE_ABILITY
    assert original[1]['args_list'][1] == ex(100003, 1, '远程普攻')
    n = Nodes(document)
    n.next = int(tid) * 1000000 + 996500
    # Keep the dereferences inside the branch: peer conditions are not a guard.
    gated = n.branch(original, t['action'])
    t['condition'] = []
    t['action'] = [n.branch([n.exists(DAMAGE_ABILITY)], [gated])]
    return document


def build(map_path):
    return {rel: patch(load(map_path / rel), tid, failure)
            for rel, (tid, failure) in TARGETS.items()}
