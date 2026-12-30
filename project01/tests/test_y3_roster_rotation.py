"""Replay emitted ECA nodes against small offline doubles. No game writes."""
import sys,json,unittest,operator,zipfile
from pathlib import Path
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import y3_roster_rotation as q
from y3_roster_rotation import at,args,walk,sub,b
LIVE='--live' in sys.argv
manifest=json.loads((q.WORK/'checksums.json').read_bytes())
root=q.M if LIVE else q.WORK/'stage'
if LIVE:
    backup=max(Path('C:/Users/littl/Documents/Y3Backups').glob('ProjectMonster02-roster-rotation-*.zip'),key=lambda p:p.stat().st_mtime)
    z=zipfile.ZipFile(backup)
    assert json.loads(z.read('feedback-checksums.json'))==manifest
def read(k,old=False):
    raw=(z.read('maps/map3/'+k) if LIVE else (q.M/k).read_bytes()) if old else (root/k).read_bytes()
    assert q.sha(raw)==manifest['before' if old else 'after'][k]
    return json.loads(raw)
docs={k:read(k) for k in manifest['after']}
fresh={v['func_id']:v for k,v in docs.items() if k not in manifest['before']}
def fn(name):return fresh[q.e.FIDS[name]]
class Break(Exception):pass
class Ret(Exception):pass

class Run:
    def __init__(self,n=7,cap=5):
        self.cap=cap
        self.team=list(range(1,min(n,cap)+1))
        self.members={j:{'单位':j}for j in range(1,n+1)}
        self.cards={j:{'归属单位':j,'是否上锁':j>cap,'是否已抽取':True} for j in self.members}
        self.tags=set(range(cap+1,n+1))
        self.sleep=self.tags|{100+j for j in self.tags}
        self.dead=set()
        self.kv={'p':{'主HUD_选中英雄':1}}
        for j in self.members:
            self.kv[j]={'归属阵型编号':j if j<=cap else 0,'带领小队':[100+j],'自动施法':j%2==0}
            self.kv[100+j]={'所属英雄':j}
        self.global_={'玩家队伍信息-表':self.members,'玩家队伍':self.team,'局内招募_正式关卡':True,
          '镜像挑战模式':False,'首将招募_已入队':True,'首将招募_提交中':False,'当前游戏进程阶段':1,
          '卡牌技能池-表':self.cards,'英雄队长上阵数量上限':cap}
        self.calls=[]
    def call(self,k,*values):
        d=fresh[q.e.FIDS.get(k,k)]
        ps=[p['items'][0]for p in d['func_param_list']]
        assert len(ps)==len(values)
        try:self.run(d['action'],dict(zip(ps,values)))
        except Ret as r:return r.args[0]
    def run(self,seq,v):
        for x in seq:
            if x.get('enable',True):self.ev(x,v)
    def ev(self,x,v):
        op=x.get('action_type',x.get('condition_type',x.get('sub_type')))
        a=args(x)
        def val(i):return self.ev(a[i],v)
        if op==1 and x['arg_type']==100021:return all(self.ev(y,v) for y in a)
        if op==1:return a[0]
        if op in ('VARIABLE',2,6,11,14):
            key=a[0]['items']
            return (v if len(key)==3 else self.global_)[key[1]]
        if op=='GET_CUS_EVENT_PARAM':return 'p'
        if op=='TRIGGER_PLAYER':return 'p'
        if op=='NONE_UNIT':return None
        if op=='NONE_UNIT_GROUP':return []
        if op=='ITER_TABLE_KEY_INT':return v['_row']
        if op=='FOR_EACH_SELECTED_UNIT':return v['_unit']
        if op=='IF_THEN_ELSE':return self.run(args(a[1 if val(0) else 2]),v)
        if op=='STORAGE_BOX':return self.run(args(a[1]),v)
        if op=='SET_VARIABLE':
            key=at(x,0,0)['items']
            (v if len(key)==3 else self.global_)[key[1]]=val(1)
            return
        if op=='AND':return val(0)
        if op=='OR':return any(self.ev(y,v) for y in args(a[0]))
        if isinstance(op,str) and op.endswith('_COMPARE'):
            return {'==':operator.eq,'!=':operator.ne,'>=':operator.ge,'<=':operator.le,'>':operator.gt,'<':operator.lt}[val(1)](val(0),val(2))
        if op=='TYPE_IS_EXIST':return val(0)!=None
        if op=='GET_UNIT_KEY_OF_UNIT':return val(0)*10
        if op=='OWNER_PLAYER':return 'p'
        if op=='UNIT_ENTITY_POINT':return val(0)
        if op=='IS_UNIT_ALIVE':return val(0) not in self.dead
        if op=='UNIT_HAS_TAG':return val(0) in (self.tags if val(1)==q.WAIT else self.dead)
        if op=='UNIT_IN_GROUP':return val(0) in val(1)
        if op=='HAS_KV_ANY':return val(1) in self.kv[val(0)]
        if op=='SET_ENTITY_KV':
            self.kv[val(0)][val(1)]=val(2)
            return
        if op=='GET_UI_COMP_VISIBLE':return False
        if op=='SET_TABLE_VALUE_ND':
            val(0)[val(1)][val(2)]=val(3)
            return
        if op in ('GET_TABLE_LENGTH','GET_COUNT'):return len(val(0))
        if op=='MATH_OPERATION':
            assert val(1)=='-'
            return val(0)-val(2)
        if op=='INT_PLUS_ONE':return val(0)+1
        if op=='TRAVERSE_TABLE_NEW' or op=='PICK_UNIT_DO_ACTION':
            for y in list(val(0)):
                v['_row' if op=='TRAVERSE_TABLE_NEW' else '_unit']=y
                try:self.run(args(a[1]),v)
                except Break:break
            return
        if op=='BREAK_LOOP':raise Break
        if op==400342:raise Ret(val(0))
        if op=='CALL_TRIGGER_FUNC':
            if a[0]['sub_type'] in fresh:return val(0)
            self.calls.append(a[0]['sub_type'])
            return
        if op==q.FIRST:return next(z for z in range(1,10) if z not in [self.kv[j]['归属阵型编号']for j in self.team])
        if op==q.LIMIT:return len(self.team)>=self.cap
        if op in fresh:return self.call(op,*(self.ev(y,v)for y in a))
        if op=='REMOVE_UNIT_ENTITY_IN_GROUP':return val(0).remove(val(1))
        if op=='GROUP_ADD_UNIT':return val(1).append(val(0))
        if op=='UNIT_ADD_TAG':return self.tags.add(val(0))
        if op=='UNIT_REMOVE_TAG':return self.tags.discard(val(0))
        if op=='SET_UNIT_IS_SLEEPING':return (self.sleep.add if val(1)else self.sleep.discard)(val(0))
        if op in ('SELECT_UNIT','NEW_CAMERA_LINEAR_MOVE_TIME','CANCEL_MOUSE_FOLLOWER','DISPLAY_INFO_TO_PLAYER','FORCE_TRANSMIT_UNIT'):return
        if op.endswith('_KV'):return self.kv[val(0)][val(1)]
        if op.endswith('_TABLE_VAR_ND'):return val(0)[val(1)][val(2)]
        raise AssertionError(op)

class Test(unittest.TestCase):
    def test_roster(self):
        for n in range(11):
            s=Run(n)
            self.assertEqual(s.call(q.SLOTS,'p'),10-n)
            for j in range(1,28):
                self.assertEqual(s.call(q.HAS,'p',10*j),j<=n)
    def test_market(self):
        t=sub(docs[b.U4],'子触发器_261')
        pool=at(t['action'][0],1,0,1,0,1,3,1,1,2,0,3,4,1,1,1,2,1,0)
        for cap in (3,5,6):
            for n in range(1,11):
                s=Run(n,cap)
                if n>1:s.team.pop()
                for j in range(1,28):
                    cond=at(pool,1 if n==10 else 2,0,0)
                    self.assertEqual(s.ev(cond,{'招募_正在检查武将':10*j}),j<=n if n==10 else n>=cap or j>n)
    def test_validation(self):
        for n in range(1,11):
            s=Run(n)
            s.global_['首将招募_待选武将表']={1:{'单位类型':10,'本次升级':True},2:{'单位类型':70,'本次升级':False},3:{'单位类型':110,'本次升级':False}}
            for k,ok in [(10,True),(20,False),(70,n<7),(110,n<10)]:
                self.assertEqual(s.call(q.CHECK,'p',k,2),ok)
        s=Run(0)
        s.global_['首将招募_待选武将表']={1:{'单位类型':30}}
        self.assertTrue(s.call(q.CHECK,'p',30,1))
    def test_swap(self):
        for i in range(1,6):
            for j in range(6,11):
                s=Run(10)
                s.kv['p']['主HUD_选中英雄']=i
                s.call(q.SWAP,'p',j,False)
                self.assertEqual(set(s.team),set(range(1,6))-{i}|{j})
                self.assertEqual(s.kv[j]['归属阵型编号'],i)
                self.assertTrue({100+i,i}<=s.sleep)
                self.assertTrue({j,100+j}.isdisjoint(s.sleep))
                self.assertTrue(s.cards[i]['是否上锁'])
                self.assertEqual(s.cards[j]['是否上锁'],j%2==0)
                self.assertTrue(all(v['是否已抽取']for v in s.cards.values()))
                self.assertIn(q.REFRESH,s.calls)
    def test_remove_restore(self):
        s=Run()
        for j in range(1,6):
            s.kv['p']['主HUD_选中英雄']=j
            s.call(q.SWAP,'p',None,True)
        self.assertEqual(s.team,[5])
        for j in (6,3,7,4):s.call(q.SWAP,'p',j,False)
        self.assertEqual(sorted(s.kv[u]['归属阵型编号'] for u in s.team),[1,2,3,4,5])
    def test_reject(self):
        for k,v in [('当前游戏进程阶段',2),('当前游戏进程阶段',4),('镜像挑战模式',True),('首将招募_提交中',True),('局内招募_正式关卡',False)]:
            s=Run()
            s.global_[k]=v
            s.call(q.SWAP,'p',6,False)
            s.call(q.SWAP,'p',None,True)
            self.assertEqual(s.team,[1,2,3,4,5])
        s=Run()
        s.dead={2,3,4,5}
        s.call(q.SWAP,'p',None,True)
        s.call(q.SWAP,'p',2,False)
        self.assertEqual(s.team,[1,2,3,4,5])
    def test_direct(self):
        gate=at(docs[q.BOND[20]]['action'][8],1,1,1,1,0,0)
        for n in range(1,11):
            for k in (1,2):self.assertEqual(Run(n).ev(gate,{'执行玩家':'p','需要空位数':k}),10-n>=k)
        self.assertNotIn(q.FIRST,str(docs[q.BOND[21]]))
        self.assertIn(q.e.FIDS[q.CHECK],str(docs[q.BOND[30]]))
    def test_original_routes(self):
        for j in (261,263):
            a=sub(docs[b.U4],'子触发器_'+str(j))['action'][0]
            orig=sub(read(b.U4,True),'子触发器_'+str(j))['action'][0]
            self.assertEqual(at(a,2),at(orig,2))
            self.assertEqual([x for x in walk(a) if x.get('action_type')=='ROLE_CHANGE_RES'],
                           [x for x in walk(orig) if x.get('action_type')=='ROLE_CHANGE_RES'])
        self.assertEqual(at(docs[q.CREATE]['action'][3],1,1,1,9),at(read(q.CREATE,True)['action'][1],1,1,1,9))
    def test_ui(self):
        ui=docs[b.HUD]
        events=docs[q.CLICK]
        child=events['sub_trigger'][str(q.BASE+14)]
        self.assertIn(child['trigger_id'],events['action'])
        self.assertEqual(at(child['event'][0],0,0,0),q.BUTTON)
        self.assertEqual(sum(o.get('name')==q.BUTTON for o in walk(ui)),1)
        self.assertEqual(sum(o.get('name')=='待命'for o in walk(ui)),10)
        for j in range(1,11):
            nm='局内单位信息_'+str(j)
            self.assertEqual(b.named(ui,nm),b.named(read(b.HUD,True),nm))
    def test_refs(self):
        for k,d in docs.items():
            if k in [q.IDX,b.HUD]:continue
            for t in [d,*d.get('sub_trigger',{}).values()]:
                for o in walk(t['action']):
                    if o.get('sub_type') in fresh:
                        dest=fresh[o['sub_type']]
                        self.assertEqual(len(args(o)),len(dest['func_param_list']))
                        self.assertEqual(o['arg_type'],{'INTEGER':100002,'BOOLEAN':100001,'UNIT_ENTITY':100006}.get(dest.get('func_rtv_name_list',[q.tup('',None)])[0]['items'][1],100177))
                        for obj in walk(o):
                            a=obj.get('items',[])
                            if len(a)==3 and a[2]=='local':self.assertIn(a[1],t['var_data'][0][a[0]])
            old=Counter(x['element_id']for x in walk(read(k,True))if 'element_id'in x)if k in q.OLD else Counter()
            new=Counter(x['element_id']for x in walk(d)if 'element_id'in x)
            self.assertFalse([v for v,c in new.items() if c>max(1,old[v])])
        for f in q.NAMES:self.assertIn(f+'.json',docs[q.IDX])
if __name__=='__main__':unittest.main(argv=[sys.argv[0]],verbosity=2)

