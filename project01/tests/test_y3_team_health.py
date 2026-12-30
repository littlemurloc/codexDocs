"""Interpret actual team-health ECA with small deterministic unit groups."""
import json,operator,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import y3_team_health as h
from y3_team_health import r,b,at,args,sub,walk
base=h.M if '--live' in sys.argv else h.WORK/'stage'
def doc(k):return json.loads((base/k).read_bytes())
meter=doc(h.FILE)
u=doc(b.U1)
def unit(cap,hp,idx=None,dead=False):
    a={'hp_max':cap,'hp':hp,'已死亡':dead}
    if idx is not None:a['敌人单位信息表编号']=idx
    return a

class Model:
    def __init__(self):
        self.player={}
        self.rows={1:1,2:1,3:2}
        self.groups=[[],[]]
        self.ui={}
    def ev(self,x):
        a=args(x)
        t=x.get('condition_type',x.get('sub_type'))
        if t==1:return a[0]
        if t in (2,6,'VARIABLE'):return self.env[a[0]['items'][1]]
        if t=='FOR_EACH_SELECTED_UNIT':return self.current
        v=[self.ev(i) for i in a]
        if t==h.SOURCE:return self.groups[v[1]]
        if t=='TYPE_IS_EXIST':return v[0] is not None
        if t=='HAS_KV_ANY':return v[1] in v[0]
        if t in ('GET_INTEGER_KV','GET_FLOAT_KV','UNIT_HAS_TAG'):return v[0][v[1]]
        if t=='GET_TABLE_LENGTH':return len(v[0])
        if t=='GET_INTEGER_TABLE_VAR_ND':
            assert v[2]=='归属波次'
            return v[0][v[1]]
        if t=='IS_UNIT_ALIVE':return v[0]['hp']>0
        if t=='GET_HP_CUR':return v[0]['hp']
        if t=='GET_UNIT_ATTR':
            assert v[1:]==['ATTR_RESULT','hp_max']
            return v[0][v[2]]
        if t in ('BOOL_COMPARE','FLOAT_COMPARE','ARITHMETIC_OPERATION','MATH_OPERATION'):
            return {'>':operator.gt,'<':operator.lt,'<=':operator.le,'==':operator.eq,'!=':operator.ne,
                    '+':operator.add,'-':operator.sub,'*':operator.mul,'/':operator.truediv}[v[1]](v[0],v[2])
        if t=='GET_UI_COMP_BY_PATH':return v[1]+'/'+v[2]
        if t=='STR_JOIN':return ''.join(v)
        if t=='INT_PLUS_ONE':return v[0]+1
        if t=='INT_TO_STR':return str(v[0])
        if t=='FLOAT_TO_STR_NEW':return str(round(v[0]))
        raise AssertionError(t)
    def run(self,actions):
        for x in actions:
            assert x['enable']
            t=x['action_type']
            if t=='STORAGE_BOX':self.run(args(at(x,1)))
            elif t=='IF_THEN_ELSE':
                self.run(args(at(x,1 if all(self.ev(c) for c in args(at(x,0))) else 2)))
            elif t=='PICK_UNIT_DO_ACTION':
                for self.current in self.ev(at(x,0)):self.run(args(at(x,1)))
            elif t=='SET_VARIABLE':self.env[at(x,0,0)['items'][1]]=self.ev(at(x,1))
            elif t=='SET_ENTITY_KV':self.ev(at(x,0))[self.ev(at(x,1))]=self.ev(at(x,2))
            elif t=='SET_UI_COMP_VISIBLE':self.ui[self.ev(at(x,2))+'/show']=self.ev(at(x,1))
            elif t in ('SET_UI_COMP_LOADINGBAR_CURRENT_VALUE','SET_UI_COMP_TEXT'):
                self.ui[self.ev(at(x,1))]=self.ev(at(x,2))
            else:raise AssertionError(t)
    def draw(self,i=0,phase=2,wave=1,total=15,reset=False,lost=False,deaths=0,mirror=False):
        self.env={'执行玩家':self.player,'敌方':bool(i),'关卡总波数':total,'记录开战上限':reset,
                  '本方已败':lost,'当前游戏进程阶段':phase,'当前进程所在波次编号':wave,'镜像挑战模式':mirror,
                  '本关死亡次数上限':3,'玩家本关累计死亡次数':deaths,'敌人单位信息-表':self.rows}
        self.run(meter['action'])
        return self.ui[h.BARS[i]],self.ui.get(h.counter(i))
class Checks(unittest.TestCase):
    def setUp(self):self.m=Model()
    def test_empty_and_dynamic(self):
        self.assertEqual(self.m.draw(phase=1),(0,'重试 ×2'))
        self.m.groups[0]=[unit(300,300),unit(100,0),None]
        self.assertEqual(self.m.draw(phase=1)[0],75)
    def test_damage_death_heal(self):
        m=self.m
        m.groups[0]=[unit(300,300),unit(100,100)]
        self.assertEqual(m.draw(reset=True)[0],100)
        m.groups[0][0]['hp']=100
        m.groups[0][1]['已死亡']=True
        self.assertEqual(m.draw()[0],25)
        m.groups[0].pop()
        m.groups[0][0]['hp']=200
        self.assertEqual(m.draw()[0],50)
        self.assertEqual(m.ui[h.BARS[0]+'/progress_percent_label'],'50%')
        m.groups[0][0]['hp']=999
        self.assertEqual(m.draw()[0],100)
    def test_wave_and_foreign_rows(self):
        m=self.m
        m.groups[1]=[unit(200,150,1),unit(100,0,2),unit(500,500,3),unit(999,999),unit(1,1,999)]
        self.assertEqual(m.draw(1,reset=True),(50,'剩余波次 ×15'))
        self.assertEqual(m.draw(1,phase=4,lost=True),(0,'剩余波次 ×14'))
        self.assertEqual(m.draw(1,phase=1,wave=2),(100,'剩余波次 ×14'))
        self.assertEqual(m.draw(1,wave=2,reset=True)[0],100)
        self.assertEqual(m.draw(1,phase=4,wave=15,lost=True),(0,'剩余波次 ×0'))
    def test_retry(self):
        m=self.m
        m.groups[0]=[unit(100,100)]
        m.draw(reset=True)
        for i in [1,2,3]:
            self.assertEqual(m.draw(deaths=i,lost=True),(0,'重试 ×'+str(max(0,2-i))))
            m.groups[0]=[unit(200*i,100*i)]
            self.assertEqual(m.draw(reset=True,deaths=i)[0],50)
    def test_mirror(self):
        m=self.m
        m.groups[1]=[unit(200,100)]
        m.draw(1)
        self.assertEqual(m.draw(1,mirror=True,reset=True)[0],50)
        self.assertFalse(m.ui[h.counter(1)+'/show'])
    def test_routes(self):
        phase=sub(u,'阶段判定')
        def calls(d):return [z for z in walk(d) if z.get('sub_type')==h.FID]
        self.assertEqual(len(calls(sub(u,'每秒显示波次星级奖励'))),2)
        self.assertEqual(len(calls(phase['action'][4])),2)
        opening=args(at(phase['action'][2],1,0,1,4,1))
        self.assertEqual([at(z,3,0) for z in calls(opening[-2])],[True,True])
        self.assertEqual([at(z,4,0) for z in calls(doc(r.WIN))],[False,True])
        self.assertEqual([at(z,4,0) for z in calls(doc(r.FAIL))],[True])
        for k in (r.FAIL,r.WIN):
            self.assertNotIn('a06f2aed9ba411f1960abbedd4def87d',str(doc(k)))
        self.assertIn(h.NAME+'.json',doc(b.INDEX))
    def test_layout(self):
        root=h.named(doc(b.HUD),'战斗次数血量')
        for i,side in enumerate(root['children']):
            label=h.named(side,'progress_percent_label')
            tag=h.named(side,h.TITLES[i])
            self.assertEqual(tag['uid'],h.counter(i))
            self.assertFalse(tag.get('swallow_touches',False))
            self.assertFalse(tag.get('event_list'))
            if not any(child['name']=='次数底板' for child in side['children']):
                self.assertGreater(abs(tag['pos_data']['items'][0]-250),(label['size']['items'][0]+tag['size']['items'][0])/2)
                continue
            # InkJade places the counter below the bar. Compare in the side's coordinates.
            plate=h.named(side,'次数底板')
            bar=h.named(side,'bar_progress')
            self.assertIn(label,bar['children'])
            for axis in (0,1):
                center=plate['pos_data']['items'][axis]
                half=plate['size']['items'][axis]/2
                self.assertLessEqual(abs(tag['pos_data']['items'][axis]-center)+tag['size']['items'][axis]/2,half)
                self.assertGreaterEqual(center-half,0)
                self.assertLessEqual(center+half,side['size']['items'][axis])
            bottom=bar['pos_data']['items'][1]-bar['size']['items'][1]/2
            self.assertLessEqual(plate['pos_data']['items'][1]+plate['size']['items'][1]/2,bottom)
            self.assertGreaterEqual(label['pos_data']['items'][1]-label['size']['items'][1]/2,0)
    def test_per_player(self):
        m=self.m
        m.groups[0]=[unit(100,100)]
        m.draw(reset=True)
        a=m.player
        m.player={}
        m.groups[0]=[unit(500,500)]
        m.draw(reset=True)
        self.assertEqual((a[h.CAPS[0]],m.player[h.CAPS[0]]),(100,500))
if __name__=='__main__':unittest.main(argv=[sys.argv[0]],verbosity=2)
