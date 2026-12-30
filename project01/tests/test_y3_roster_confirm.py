"""Offline replay of map3 confirmation, battle gate, roster and avatar bindings."""
import unittest,sys,json,zipfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tests'))
live='--live' in sys.argv
if live:sys.argv.remove('--live')
import test_y3_roster_rotation as old
import y3_roster_hotfix as fix
from test_y3_roster_rotation import q,b,at,args,sub,docs
manifest=json.loads((fix.WORK/'checksums.json').read_bytes())
root=q.M if live else fix.WORK/'stage'
if live:fix.r.verify(manifest)
def baseline(k,unused=True):
    backup=Path('C:/Users/littl/Documents/Y3Backups/ProjectMonster02-roster-rotation-20261230-013923.zip')
    with zipfile.ZipFile(backup) as z:raw=z.read('maps/map3/'+k)
    assert q.sha(raw)==old.manifest['before'][k]
    return json.loads(raw)
old.read=baseline
for k,h in manifest['after'].items():
    raw=(root/k).read_bytes()
    assert q.sha(raw)==h
    docs[k]=json.loads(raw)
old.fresh[q.e.FIDS[q.HAS]]=docs[fix.HAS]
start=sub(json.loads((q.M/b.U1).read_bytes()),'子触发器_218')['action']
buy=sub(docs[b.U4],'子触发器_263')['action']
class Context(old.Run):
    def ev(self,x,v):
        if x.get('sub_type')==q.ACTIVE:return self.ev(at(x,1),v)//10 in self.team
        return super().ev(x,v)
class Play(Context):
    def __init__(self,n=0):
        super().__init__(n)
        self.kv['p'].clear()
        self.gold=500
        self.ui,self.labels,self.closed,self.events,self.upgrades={},{},[],[],[]
        self.fail=False
        self.bonus=False
        for j,r in self.members.items():r['人物界面控件']=str(j)
        self.global_.update({'首将招募_已入队':bool(n),'局内伙伴召唤开关':True,
            '局内-仆从召唤累计经验':0,'首将招募_报价状态':0})
    def quote(self,j,mode):
        self.source='ok'
        self.global_.update({'局内伙伴召唤开关':False,'首将招募_报价状态':mode,
          '局内-3选1仆从召唤选择':10*j,'首将招募_报价徽章':0 if mode==1 else 20,
          '首将招募_当前弹窗':j,'首将招募_待选武将表':{1:{'单位类型':10*j,'本次升级':j in self.members}}})
    def hud(self,force=False):
        self.run(docs[q.HUD]['action'][:2],{'执行玩家':'p','强制重绘':force,'请求英雄':None,'空详情引用':None})
    def create(self,j):
        v={'执行玩家':'p','创建的单位类型':10*j,'玩家队伍单位':j}
        act=docs[q.CREATE]['action']
        self.run(act[:3],v)
        if self.fail or not v['阵型编号count']:return
        self.kv[j]={'归属阵型编号':v['阵型编号count'],'自动施法':True}
        body=args(at(act[3],1,1,1))
        self.run(body[5:8]+body[12:],v)
        self.members[len(self.members)]['人物界面控件']=str(j)
    def ev(self,x,v):
        op=x.get('action_type',x.get('condition_type',x.get('sub_type')))
        a=args(x)
        def val(i):return self.ev(a[i],v)
        if op==q.ACTIVE:return val(1)//10 in self.team
        if op=='NONE_UNIT_KEY':return 0
        if op=='GET_UI_COMP_FROM_EVENT':return self.source
        if op=='GET_UI_PREFAB_CHILD_BY_PATH':return 'ok'
        if op=='GET_ROLE_RES':return self.gold
        if op=='ROLE_CHANGE_RES':self.gold+=val(2);return
        if op=='ARITHMETIC_OPERATION':return val(0)-val(2)
        if op=='DEL_UI_PREFAB_INS':self.closed.append(val(0));return
        if op=='GET_NEW_TABLE':return {}
        if op=='GET_INTEGER_KV':return self.kv[val(0)].get(val(1),0)
        if op=='CALL_TRIGGER_FUNC' and a[0]['sub_type']=='df4b0357949e11f1bc8dc596ba0dbd93':
            return self.create(self.ev(at(a[0],0),v)//10)
        if op=='SET_TABLE_VALUE_ND':val(0).setdefault(val(1),{})[val(2)]=val(3);return
        if op=='92fb5b928d25595da71afab068e002e7':
            assert val(1)>=2
            return self.bonus
        if op=='4a16264494b311f1a9607f1d27d1d2ac':
            assert val(0)//10 in self.team
            self.upgrades.append(val(0)//10)
            return True
        if op=='ADD_UNIT_LEVEL':self.upgrades.append(val(0));return
        if op=='PRINT_MESSAGE_ACTION_TO_DIALOG':return
        if op=='SEND_CUSTOM_EVENT':self.events.append(val(0));return
        if op=='GET_UI_COMP_BY_PATH':return val(1)+'/'+val(2)
        if op=='GET_UI_COMP_VISIBLE':return self.ui.get(val(1),False)
        if op=='SET_UI_COMP_VISIBLE':self.ui[val(2)]=val(1);return
        if op=='SET_UI_COMP_TEXT':self.labels[val(1)]=val(2);return
        if op=='GET_UNIT_NAME':return str(val(0))
        if op in ('SET_UI_COMP_IMAGE_NEW','SET_UI_IMAGE_COLOR_HEX'):return
        if op=='INT_TO_STR':return str(val(0))
        if op=='STR_JOIN':return val(0)+val(1)
        if op=='BOOL_NOT':return not val(0)
        if op=='FOR_INT_DO_ACTION_NEW':
            for i in range(val(1),val(2)+1):
                v[at(a[0],0)['items'][1]]=i
                self.run(args(a[3]),v)
            return
        return super().ev(x,v)

old.Run=Context
TestRoster=old.Test
class TestFlow(unittest.TestCase):
    def test_first_then_start(self):
        for j in range(1,28):
            s=Play()
            s.quote(j,1)
            s.run(buy,{})
            s.run(buy,{})
            self.assertTrue(s.global_['首将招募_已入队'])
            self.assertEqual((s.team,s.closed,s.gold,s.upgrades),([j],[j],500,[]))
            self.assertEqual(s.global_['首将招募_待选武将表'],{})
            self.assertFalse(s.global_['首将招募_提交中'])
            s.source='2e63e9a7-61e6-453e-b919-1d66fa2450f7'
            s.run(start,{})
            self.assertEqual(s.events,[1646669129])
    def test_ten_and_upgrades(self):
        s=Play()
        for j in range(1,11):
            s.quote(j,1 if j==1 else 2)
            s.run(buy,{})
            s.run(buy,{})
            self.assertEqual(len(s.members),j)
            self.assertEqual(len(s.team),min(5,j))
            self.assertEqual(s.gold,500-20*(j-1))
            self.assertEqual(s.closed[-1],j)
        for j in (2,6,10,11):
            s.quote(j,3)
            s.run(buy,{})
        self.assertEqual(s.upgrades,[2,6,10])
        self.assertEqual(s.tags,set(range(6,11)))
        self.assertEqual(s.gold,260)
    def test_failed_grants(self):
        for i in (0,2,5):
            s=Play(i)
            s.fail=True
            s.quote(9,2 if i else 1)
            s.run(buy,{})
            s.run(buy,{})
            self.assertEqual((s.gold,s.closed,len(s.members)),(500,[9],i))
            self.assertEqual(s.global_['首将招募_已入队'],bool(i))
    def test_bonus(self):
        s=Play(3)
        s.bonus=True
        s.quote(4,2)
        s.run(buy,{})
        self.assertEqual(s.closed,[])
    def test_hud(self):
        s=Play(6)
        p=q.PANEL+'/'
        s.hud(False)
        self.assertTrue(s.ui[p+'下阵'])
        self.assertIn('待命 1',s.labels[p+'标题'])
        self.assertEqual(s.labels[p+'6/待命'],'待命·换将')
        s.call(q.SWAP,'p',None,True)
        s.hud(True)
        self.assertIn('待命 2',s.labels[p+'标题'])
        self.assertEqual(s.labels[p+'5/待命'],'待命·上阵')
        self.assertEqual(s.kv['p']['主HUD_头像单位_5'],1)
        s.call(q.SWAP,'p',1,False)
        s.hud(True)
        self.assertFalse(s.ui[p+'5/待命底板'])
        self.assertEqual(s.labels[p+'6/待命'],'待命·换将')
        s.global_['当前游戏进程阶段']=2
        s.hud(False)
        self.assertFalse(s.ui[p+'下阵'])
        s.global_['当前游戏进程阶段']=1
        s.hud(False)
        self.assertTrue(s.ui[p+'下阵'])
if __name__=='__main__':unittest.main(argv=[sys.argv[0]],verbosity=2)
