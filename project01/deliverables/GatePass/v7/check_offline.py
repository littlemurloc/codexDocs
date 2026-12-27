"""Run locally with python -B check_offline.py. No editor, map or network required."""
import sys,copy,unittest,json,math
from pathlib import Path
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P/'gatewalk_y3'))
import layout as l
import engine as e
class Offline(unittest.TestCase):
    def setUp(self):
        self.p=l.profile(l.P/'outpost.json')
        self.rows=[dict(name='wall',asset='G3_Wall',xyz=[0,0,0],scale=1,yaw=0)]
        self.d=dict(layout=self.rows,markers=dict(spawn=[0,-9],area=[0,8,2,1],enemies=[[4,8]]))
    def test_rotation(self):
        h=l.footprint(self.p,self.rows[0])
        self.rows[0]['yaw']=90
        v=l.footprint(self.p,self.rows[0])
        self.assertEqual(len(v),len(h))
        self.assertEqual(v,{(j,255-i) for i,j in h})
        self.assertNotEqual(h,v)
    def test_door(self):
        self.rows[0].update(asset='G3_Gate',yaw=90)
        hit=l.footprint(self.p,self.rows[0])
        self.assertNotIn(l.grid(self.p,(0,0)),hit)
        self.assertIn(l.grid(self.p,(0,3.5)),hit)
        self.assertIn(l.grid(self.p,(0,-3.5)),hit)
    def test_map_offset(self):
        self.p.update(origin_m=[-30,3,9],grid_origin=[256,200],cell_m=.25)
        self.assertEqual(l.transform(self.p,(4,2,5)),[-26,8,7])
        for xy in [(199,221),(260,200),(241,201)]:self.assertEqual(l.grid(self.p,l.center(self.p,xy)),xy)
        self.assertEqual(l.compile_scene(self.p,self.d)['markers']['spawn'],[-30,18])
    def test_stranded(self):
        self.p['blocked_rects']=[[-16,-1,16,1]]
        with self.assertRaisesRegex(ValueError,'可走路径'):l.compile_scene(self.p,self.d)
    def test_invalid(self):
        for key,value in [('xyz',[16,0,0]),('scale',0),('scale',math.nan),('asset','other')]:
            with self.subTest(key=key):
                alt=copy.deepcopy(self.d)
                alt['layout'][0][key]=value
                with self.assertRaises(ValueError):l.compile_scene(self.p,alt)
        for key,value in [('spawn',[0,0]),('area',[0,8,3,7]),('enemies',[[0,0]])]:
            with self.subTest(key=key):
                alt=copy.deepcopy(self.d)
                alt['markers'][key]=value
                with self.assertRaises(ValueError):l.compile_scene(self.p,alt)
    def test_small_tree(self):
        self.rows[0].update(asset='G3_Pine',scale=.72)
        self.assertEqual(len(l.footprint(self.p,self.rows[0])),4)
    def test_overlap(self):
        self.rows.append(dict(self.rows[0],name='copy'))
        blocks,shapes=l.build_grid(self.p,self.rows)
        self.assertEqual(blocks,shapes['copy'])
        self.assertEqual(blocks,l.build_grid(self.p,self.rows[:1])[0])
    def test_gate_compatibility(self):
        data=l.profile(l.P/'baseline.json')
        current=l.profile(P/'exports/GateWalk/layout.json')
        self.assertEqual(set(map(tuple,current['ground_cells'])),e.footprint(data['layout']))
        self.assertEqual(len(e.footprint(data['layout'])),888)
        self.assertEqual(len(e.CELLS),2912)
    def test_safe_preview(self):
        self.rows[0]['name']='</script><h1>test</h1>'
        page=l.preview(l.compile_scene(self.p,self.d))
        self.assertEqual(page.count('</script>'),1)
if __name__=='__main__':unittest.main(verbosity=2)
