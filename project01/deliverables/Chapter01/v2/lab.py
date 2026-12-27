from pathlib import Path
import json,sys,math,time,uuid
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent.parent/'GatePass/v7/gatewalk_y3'))
import pipeline as p
root=(P/'../../../tmp/Y3BridgeLab/EmbersLab').resolve()
m=root/'maps/EntryMap'
form=p.read(P/'formation.json')
assert str(uuid.UUID(int=p.read(m/'header.map')['id']))==form['uuid']
assert p.read(root/'header.project')['project_name']=='EmbersLab'
bundle=p.read(P/'Y3/layout.json')
assert not any(bundle[k] for k in ['ground_cells','markers','terrain','path'])
job=dict(project=str(root),level='EntryMap',assets=str(P/'Y3/assets'),slot='chapter01',bundle=bundle)
class Static(p.Session):
    def check(self):
        r=self.call('get_map_info')
        assert Path(r['project_path']).resolve()==root and r['terrain_mode']==1,r
        if r['map_name']=='map1':
            assert not (root/'maps/map1').exists() and list(root.glob('maps/*/header.map'))==[m/'header.map']
            assert p.read(root/'header.project')['entry_map']==dict(name='EntryMap',id=int(self.gmp.stem))
            assert self.call('get_editor_camera')['map_cells']==[112,112]
        else:
            assert Path(r['map_path']).resolve()==m and r['map_name']=='EntryMap' and (r['width'],r['height'])==(113,113),r
    def snapshot(self):
        assert not self.dest and not self.state.get('owned') and not self.state.get('markers')
        return self.objects(),{},{}
    def import_one(self,k,entry):
        print('import',k,flush=True)
        time.sleep(6)
        super().import_one(k,entry)
        time.sleep(3)
        self.check()
        print('verified',k,entry['id'],flush=True)
s=Static(job)
def coords():
 return [dict(x=x,z=z) for x in range(32,81,4) for z in range(46,67,4)]
def areas():
 data=s.logic()['2048']
 return {str(r['id']):data[str(r['id'])] for r in form['rects']}
def terrain():
 return s.invoke('terrain_get_block',cells=coords())
def save(name,obj):p.write(P/name,obj)
