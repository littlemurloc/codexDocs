"""Exercise the importer against an in-memory Y3 adapter and a private file fixture."""
import sys,copy,unittest,shutil,time
from pathlib import Path
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P/'gatewalk_y3'))
import pipeline as p
class Mock:
    def __init__(self,case):
        self.j=p.read(P/'job.json')
        self.r=P/'checks'/str(time.time_ns())/'TestMap'
        self.m=self.r/'maps/test'
        self.m.mkdir(parents=True)
        self.j.update(project=str(self.r),level='test',slot=case)
        p.write(self.r/'header.project',{})
        p.write(self.m/'header.map',dict(id=10))
        (self.m/'10.gmp').write_bytes(b'mock')
        (self.m/'terrain.json').write_bytes(p.struct.pack('<II',176,208))
        self.obj={201:dict(name='外部摆件',id=201,pos_m=[0,0,0],model_id='1')}
        self.cells={(459,132):4}
        self.land={}
        self.logic={'1024':{},'2048':{}}
        p.write(self.m/'logicres.json',self.logic)
        self.uid=301
        self.calls=[]
        self.fail=False
    def session(self):
        s=p.Session(self.j,self.api)
        s.models=lambda:{a:dict(id=i+1000,signature=a) for i,a in enumerate(sorted(set(o['asset'] for o in s.bundle['instances'])))}
        def save():p.write(self.m/'logicres.json',self.logic)
        s.save=save
        return s
    def api(self,tool,**kw):
        self.calls.append(tool)
        if tool=='get_map_info':return dict(project_path=str(self.r),map_path=str(self.m),map_name='test',width=177,height=209,terrain_mode=1)
        if tool=='get_scene_decorations':return dict(decorations=copy.deepcopy(list(self.obj.values())))
        def k(o):return o['x'],o['z']
        if tool=='terrain_get_grid_flags':return dict(cells=[dict(o,obstacle_mask=self.cells.get(k(o),0)) for o in kw['cells']])
        if tool=='terrain_get_block':
            return [dict(o,detail_height=self.land.get(k(o),(0,None))[0],is_crack=False,has_water=self.land.get(k(o),(0,None))[1]!=None,water_height=self.land.get(k(o),(0,None))[1]) for o in kw['cells']]
        if tool=='terrain_hill_flat_block':
            for o in kw['cells']:self.land[k(o)]=(o['detail_height'],None)
        elif tool in ('terrain_set_plain_water_block','terrain_erase_plain_water_block'):
            for o in kw['cells']:self.land[k(o)]=(self.land[k(o)][0],o.get('detail_height'))
        elif tool=='terrain_set_grid_flags':
            for o in kw['cells']:
                v=self.cells.get(k(o),0)
                self.cells[k(o)]=v|32 if kw['mode']=='add' else v&~32
        elif tool=='add_decoration':
            for o in kw['items']:
                self.uid+=1
                self.obj[self.uid]=dict(o,id=self.uid,model_id=str(o['model_id']),pos_m=[0,0,0])
            return dict(applied=len(kw['items']))
        elif tool=='update_decorations':
            if self.fail:
                self.fail=False
                raise RuntimeError('simulated write failure')
            for o in kw['items']:self.obj[o['id']].update(o)
        elif tool=='delete_decorations':
            for i in kw['ids']:self.obj.pop(i)
        elif tool in ('add_point','add_rect_area'):
            self.uid+=1
            def fp(x):return [p.math.floor(x),round((x%1)*4294967296)]
            if tool=='add_point':
                x,y=kw['pos_x']/100,kw['pos_y']/100
                t='1024'
                o={}
            else:
                x,y=[v/100 for v in kw['left_up_pos']]
                u,v=[i/100 for i in kw['right_bottom_pos']]
                t='2048'
                o={'width':dict(items=fp(u-x)),'height':dict(items=fp(v-y))}
            self.logic[t][str(self.uid)]=dict(o,pos=dict(items=[fp(x),fp(0),fp(y)]))
            return dict(res_id=self.uid)
        elif tool=='entity_delete_block':
            for o in kw['entities']:del self.logic[str(o['type'])][str(o['unit_id'])]
        else:raise AssertionError(tool)
        return {}
class Cases(unittest.TestCase):
    def run_case(self):
        m=Mock(self._testMethodName)
        s=m.session()
        return m,s
    def test_roundtrip(self):
        m,s=self.run_case()
        before=s.snapshot()
        r=s.preview()
        self.assertEqual(r['create'],30)
        self.assertEqual(r['terrain'],221)
        self.assertTrue(s.apply(r)['verified'])
        self.assertEqual(len(m.logic['1024']),4)
        s=m.session()
        self.assertEqual(s.apply(s.preview())['writes'],0)
        self.assertTrue(s.rollback(s.state['backup'])['restored'])
        self.assertEqual(s.snapshot(),before)
    def test_live_conflict(self):
        m,s=self.run_case()
        r=s.preview()
        m.obj[201]['pos_m'][0]=1
        with self.assertRaisesRegex(ValueError,'过期'):s.apply(r)
    def test_recovery(self):
        m,s=self.run_case()
        snap=s.snapshot()
        m.fail=True
        with self.assertRaisesRegex(RuntimeError,'地图已回退'):s.apply(s.preview())
        self.assertEqual(snap,s.snapshot())
    def test_delta(self):
        m,s=self.run_case()
        s.apply(s.preview())
        m.j['bundle']['instances'][1]['yaw_deg']+=10
        s=m.session()
        r=s.preview()
        self.assertEqual((r['move'],r['create'],r['markers']),(1,0,False))
        self.assertTrue(s.apply(r)['verified'])
        self.assertEqual(m.session().preview()['move'],0)
    def test_wrong_project(self):
        m,s=self.run_case()
        s.root=P
        with self.assertRaisesRegex(ValueError,'当前编辑器'):s.preview()
    def test_external_grid(self):
        m,s=self.run_case()
        s.apply(s.preview())
        pt=next(k for k,v in s.snapshot()[1].items() if v==0)
        m.cells[pt]=32
        with self.assertRaisesRegex(ValueError,'区域阻挡'):s.rollback(s.state['backup'])
        self.assertEqual(m.cells[pt],32)
    def test_protected(self):
        m,s=self.run_case()
        m.obj[201]['pos_m']=[64,0,-144]
        with self.assertRaisesRegex(ValueError,'其他摆件'):s.preview()
if __name__=='__main__':unittest.main(verbosity=2)
