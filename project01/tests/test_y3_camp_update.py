import csv
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import y3_camp_update as patch
import y3_snow_and_arrow as fx


def read(k):
    return json.loads((patch.STAGE/k).read_bytes())


def original(k):
    folder = patch.BACKUP if patch.BACKUP.exists() else patch.PROJECT
    return json.loads((folder/k).read_bytes())


def impact(actions, removed=None, killed=False, changed=None):
    missing = {removed} if removed else set()
    dead = set()
    out = []

    def key(node):
        return node['args_list'][0]['items'][1].removeprefix('定弦_')

    def condition(node):
        typ = node['condition_type']
        operands = node['args_list']
        if typ=='TYPE_IS_EXIST':
            return key(operands[0]) not in missing
        if typ=='FLOAT_COMPARE':
            return changed!=key(operands[2])
        if typ=='BOOL_NOT':
            return key(operands[0]['args_list'][0]) not in dead
        if typ=='IS_ENEMY':
            return True
        if typ=='IS_UNIT_ALIVE':
            name = key(operands[0])
            assert name not in missing
            return name not in dead
        raise AssertionError(typ)

    def run(block):
        for a in block:
            if not a['enable']:
                continue
            typ = a['action_type']
            if typ=='IF_THEN_ELSE':
                cond,yes,no = a['args_list']
                values = [condition(n) for n in cond['args_list']]
                run((yes if all(values) else no)['args_list'])
            else:
                out.append(typ)
                if typ=='APPLY_DAMAGE' and killed:
                    dead.add('箭靶')
    run(actions)
    return out


@unittest.skipUnless((patch.STAGE/'receipt.json').is_file(),'Run y3_camp_update.py stage first')
class CampUpdate(unittest.TestCase):
    def test_arrow(self):
        doc = read(fx.ARROW)
        ids = [n['element_id'] for n in fx.walk(doc) if 'element_id' in n]
        self.assertEqual(len(ids),len(set(ids)))
        cast = doc['trigger_dict'][fx.CAST]
        mover, = [n for n in fx.walk(cast) if n.get('action_type')=='CREATE_CHASING_MOVER']
        callback = mover['args_list'][5]['args_list']
        self.assertNotIn('actor',str(callback))
        self.assertNotIn('CUR_ABILITY',str(callback))
        self.assertNotIn('ABILITY_OWNER',str(callback))
        hit = ['CREATE_SFX_ON_POINT_NEW','APPLY_DAMAGE']
        cleanup = ['PROJECTILE_DELETE']
        self.assertEqual(impact(callback),hit+['ADD_MODIFIER']+cleanup)
        self.assertEqual(impact(callback,killed=True),hit+cleanup)
        for missing in ('施法者','箭靶','技能'):
            self.assertEqual(impact(callback,removed=missing),cleanup)
        for changed in ('波次','阶段'):
            self.assertEqual(impact(callback,changed=changed),cleanup)
        orig = original(fx.ARROW)
        for k in ('trigger_dict','local_variable'):
            del orig[k][fx.CAST],doc[k][fx.CAST]
        self.assertEqual(orig,doc)

    def test_loop(self):
        hud,reg,init = map(read,(fx.HUD,fx.REG,fx.INIT))
        anim = hud['anim_data'].pop(fx.ANIM)
        self.assertEqual(hud['ui_anims'].pop(),fx.ANIM)
        self.assertEqual(anim,reg.pop(fx.ANIM))
        self.assertEqual(anim['group'],hud['uid'])
        scene, = [n for n in fx.walk(hud) if n.get('image')==134263779 and n.get('uid')=='c67ddfd9-53b9-5028-9d60-260f9fd30436']
        layer = scene['children'].pop(0)
        self.assertFalse(layer['swallow_touches'])
        self.assertEqual([n['uid'] for n in layer['children']],[t['name'] for t in anim['dt']])
        self.assertTrue(all(not n['swallow_touches'] and not n['event_list'] for n in layer['children']))
        for track in anim['dt']:
            pos,opacity = [t['dt'] for t in track['dt']]
            for frames in (pos,opacity):
                self.assertEqual(frames['0'],frames[str(fx.END)])
            for i,j in zip(list(pos),list(pos)[1:]):
                if pos[i]['val']['items'][3]<pos[j]['val']['items'][3]:
                    self.assertEqual((opacity[i]['val'],opacity[j]['val']),(0,0))
        play = init['action'][0]['args_list'][1]['args_list'][7]['args_list'][1]['args_list'].pop(2)
        self.assertEqual(play['args_list'][1]['args_list'],[fx.ANIM])
        self.assertEqual([v['args_list'][0] for v in play['op_arg']],[0,fx.END,1,3])
        for k,doc in [(fx.HUD,hud),(fx.REG,reg),(fx.INIT,init)]:
            self.assertEqual(doc,original(k))

    def test_lines(self):
        a,b = map(read,patch.TABLES)
        self.assertEqual(a,b)
        self.assertEqual(a,patch.lines.build(original(patch.TABLES[0])))
        rows = {r[1]:r[3:10] for r in a['table_data']['data'][2:] if r[1]}
        self.assertEqual(rows.keys(),patch.lines.LINES.keys())
        self.assertEqual(len({s for row in rows.values() for s in row if s}),189)
        with (Path(__file__).resolve().parents[1]/'deliverables/英雄行为台词.csv').open(encoding='utf-8-sig') as f:
            self.assertEqual(rows,{int(r['单位类型']):[r[c] for c in patch.lines.HEADER[3:]] for r in csv.DictReader(f)})


if __name__=='__main__':
    unittest.main()
