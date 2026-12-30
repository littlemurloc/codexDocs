"""Replay roster-view ECA events, including all full/partial team sizes."""
import json,sys,operator,unittest
from collections import Counter
live='--live' in sys.argv
if live:sys.argv.remove('--live')
import test_y3_roster_confirm as base
from test_y3_roster_confirm import q,b,at,args,docs,old
import y3_roster_view as view
m=json.loads((view.W/'checksums.json').read_bytes())
if live:q.r.verify(m)
root=q.M if live else view.W/'stage'
for k,h in m['after'].items():
    raw=(root/k).read_bytes()
    assert q.sha(raw)==h
    docs[k]=json.loads(raw)
old.fresh[q.e.FIDS[q.SWAP]]=docs[view.SWAP]
old.fresh[docs[view.DETAIL]['func_id']]=docs[view.DETAIL]
p=q.PANEL+'/'
events=docs[q.CLICK]['sub_trigger']
class Sim(base.Play):
    def __init__(self,n=10):
        super().__init__(n)
        self.xy,self.scale,self.camera,self.selected={},{},[],[]
        self.render(True)
    def render(self,force=False,u=None):
        v={'执行玩家':'p','请求英雄':u,'强制重绘':force,'空详情引用':None}
        self.run(docs[q.HUD]['action'][:2],v)
        self.focus=v['选中英雄']
        self.detail=v['选中详情']
    def click(self,slot):
        self.source=p+str(slot)
        k={'下阵':q.BASE+14,'上阵':view.ID+2}.get(slot,2099947403)
        self.run(events[str(k)]['action'],{})
    def ev(self,x,v):
        op=x.get('action_type',x.get('condition_type',x.get('sub_type')))
        a=args(x)
        def val(i):return self.ev(a[i],v)
        if op=='MATH_OPERATION':return {'+':operator.add,'-':operator.sub,'*':operator.mul}[val(1)](val(0),val(2))
        if op=='I2F':return float(val(0))
        if op=='SET_UI_COMP_POSITION_NO_TRANS':self.xy[val(1)]=(val(2),val(3));return
        if op=='SET_UI_COMP_SCALE':self.scale[val(1)]=val(2);return
        if op=='GET_UI_COMP_NAME':return val(1).split('/')[-1]
        if op=='GET_UI_COMP_PARENT':return val(1).rsplit('/',1)[0]
        if op in old.fresh and op==docs[view.DETAIL]['func_id']:return self.call(op,val(0),val(1))
        if op=='STR_TO_INT':return int(val(0))
        if op=='CALL_TRIGGER_FUNC' and a[0]['sub_type']==q.REFRESH:
            return self.render(self.ev(at(a[0],2),v),self.ev(at(a[0],1),v))
        if op=='NEW_CAMERA_LINEAR_MOVE_TIME':self.camera.append(val(1));return
        if op=='SELECT_UNIT':self.selected.append(val(1));return
        return super().ev(x,v)

class TestView(unittest.TestCase):
    def test_clicks_without_transfer(self):
        s=Sim()
        for j in [1,2,7,3,4,10,6,7,5,8]:
            s.click(j)
            s.render()
            self.assertEqual(s.focus,j)
            self.assertEqual(s.detail,str(j))
            self.assertEqual(s.team,[1,2,3,4,5])
            self.assertEqual([i for i in range(1,11)if s.ui.get(p+str(i)+'/选中框')],[j])
            self.assertEqual(s.ui[p+'上阵'],j>5)
            self.assertEqual(s.ui[p+'下阵'],j<=5)
        self.assertEqual(s.camera,[1,2,3,4,5])
        self.assertEqual(s.selected,[])
    def test_all_pairs(self):
        for j in range(1,6):
            for k in range(6,11):
                s=Sim()
                s.click(j);s.click(k)
                self.assertEqual(s.labels[p+'操作说明'],f'{k} 换下 {j}')
                self.assertEqual(s.labels[p+'上阵.上阵文字'],'换将')
                s.click('上阵');s.click('上阵')
                self.assertEqual(set(s.team),set(range(1,6))-{j}|{k})
                self.assertEqual(s.focus,k)
                self.assertTrue(all(x is None for x in s.selected))
    def test_remove_and_return(self):
        s=Sim()
        for i in range(4):
            s.click(1);s.click('下阵')
            self.assertEqual(len(s.team),4-i)
            self.bounds(s)
        s.click(1);s.click('下阵')
        self.assertEqual(len(s.team),1)
        s.click(2)
        self.assertEqual(s.labels[p+'上阵.上阵文字'],'上阵')
        s.click('上阵')
        self.assertEqual(set(s.team),{1,5})
        self.bounds(s)
    def bounds(self,s):
        for y in (81,192):
            prev=139
            row=sorted((x,s.scale[key]) for key,(x,yy) in s.xy.items() if y==yy)
            for x,scale in row:
                self.assertGreater(x-47*scale,prev)
                prev=x+47*scale
            self.assertLess(prev,660)
            self.assertEqual(len(row),len(s.team) if y==192 else len(s.members)-len(s.team))
    def test_layout(self):
        for i in range(1,11):
            s=Sim(i)
            self.bounds(s)
            for j in range(min(i,5)-1):
                s.click(1);s.click('下阵')
                self.bounds(s)
    def test_board(self):
        a=docs[view.BOARD]['action'][0]
        for side in [1,2]:
            seq=args(at(a,2,1,side,0,3))
            self.assertEqual([x['action_type'] for x in seq[2:]],['DEL_UI_COMP_EVENT']*2+['CREATE_UI_COMP_EVENT_EX_EX'])
            self.assertEqual(seq[3]['op_arg'][0],at(seq[4],2))
            self.assertNotEqual(seq[2]['op_arg'][0],at(seq[4],2))
    def test_bindings(self):
        ui=b.named(docs[b.HUD],'英雄队伍头像')
        for j in [view.ID+2,q.BASE+14,2099947403]:
            self.assertIn(j,docs[q.CLICK]['action'])
            for a in events[str(j)]['event']:
                self.assertEqual(sum(o.get('name')==at(a,0,0,0)for o in q.walk(ui)),1)
        for j in [2099947403,2099947404]:
            objs=list(q.walk(events[str(j)]))
            self.assertFalse(any(o.get('action_type')=='SELECT_UNIT' or o.get('sub_type')==q.e.FIDS[q.SWAP] for o in objs))
        for k in view.FILES-{b.HUD}:
            ids=Counter(o['element_id'] for o in q.walk(docs[k]) if 'element_id'in o)
            self.assertEqual(max(ids.values()),1,k)
    def test_hover(self):
        s=Sim()
        for j in range(1,11):
            self.assertEqual(s.call(docs[view.DETAIL]['func_id'],'p',str(j)),j)
    def test_reserve_auto(self):
        s=Sim()
        s.click(6)
        s.source='6/自动战斗'
        s.run(events['2099947405']['action'],{})
        self.assertFalse(s.kv[6]['自动施法'])
        self.assertTrue(s.cards[6]['是否上锁'])
        self.assertEqual(s.focus,6)
        s.click('上阵')
        self.assertFalse(s.cards[6]['是否上锁'])
        self.assertTrue(s.cards[1]['是否上锁'])
    def test_widget_bounds(self):
        ui=docs[b.HUD]
        panel=b.named(ui,'英雄队伍头像')
        host=b.named(ui,'英雄信息区')
        left=host['pos_data']['items'][0]-host['size']['items'][0]/2
        x,y=panel['pos_data']['items'][:2]
        w,h=panel['size']['items']
        self.assertGreater(left+x-w/2,335)
        self.assertLess(left+x+w/2,1065)
        self.assertLess(y+h/2,318)
        self.assertEqual(left+b.named(host,'scroll_view_team2')['pos_data']['items'][0],1190)
        for o in panel['children']:
            x,y=o['pos_data']['items'][:2]
            a,c=o['size']['items']
            self.assertTrue(a/2<=x<=w-a/2 and c/2<=y<=h-c/2,o['name'])
    def test_phase(self):
        s=Sim()
        s.click(7)
        s.global_['当前游戏进程阶段']=2
        s.render()
        s.click('上阵');s.click('下阵')
        self.assertEqual(s.team,[1,2,3,4,5])
        self.assertFalse(s.ui[p+'上阵'] or s.ui[p+'下阵'])
        s.global_['当前游戏进程阶段']=1
        s.render()
        self.assertTrue(s.ui[p+'上阵'])
        self.assertEqual(s.focus,7)
if __name__=='__main__':
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(TestView)
    for case in [base.TestFlow,old.Test]:
        for test in unittest.defaultTestLoader.loadTestsFromTestCase(case):
            if test._testMethodName not in ['test_hud','test_ui','test_refs']:suite.addTest(test)
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
