"""Execute the published conditions and dispatch paths without starting Y3."""
import sys,json,unittest,operator
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import y3_feedback_retest as r
from y3_feedback_retest import walk,at,args,sub,one,named,focus,M
def read(k):return json.loads(k.read_bytes())
base=M if '--live' in sys.argv else r.STAGE
health=r.ROOT/'tmp/team-health-v1'
overlay=read(health/'checksums.json') if '--team-health' in sys.argv else None
def doc(k):
    if overlay and base!=M and k in overlay['after']:return read(health/'stage'/k)
    return read(base/k)
fac,roster,main,ui,wb,u,win,fail,wave,clock=map(doc,[r.FAC,one(r.NEW),r.MAIN,r.UI,r.WB,r.U1,r.WIN,r.FAIL,r.WAVE,r.CLOCK])
gate=sub(u,'本波结算_确认后推进或重试')
PH='当前游戏进程阶段'
NUM='当前进程所在波次编号'
def val(x,e):
    t=x.get('sub_type',x.get('condition_type'))
    a=args(x)
    if t==1:return a[0]
    if t in (2,6,'VARIABLE'):return e[a[0]['items'][1]]
    if t=='OR':return any(val(k,e) for k in args(a[0]))
    if t=='GET_UNIT_NAME_TABLE_VAR_ND':return e['武将类型']
    if t=='GET_STRING_KV':return e[val(a[1],e)]
    if t==fac['func_id']:return faction(val(a[0],e))
    if t=='INT_PLUS_ONE':return val(a[0],e)+1
    if t.endswith('_COMPARE'):
        return {'==':operator.eq,'!=':operator.ne,'>=':operator.ge,'<':operator.lt,'<=':operator.le,'>':operator.gt}[val(a[1],e)](val(a[0],e),val(a[2],e))
    raise AssertionError(t)
def run(body,e):
    for x in body:
        if not x['enable']:continue
        t=x['action_type']
        if t=='IF_THEN_ELSE':
            run(args(at(x,1 if all(val(z,e) for z in args(at(x,0))) else 2)),e)
        elif t=='SET_VARIABLE':e[at(x,0,0)['items'][1]]=val(at(x,1),e)
        elif t==400342:e['result']=val(at(x,0),e)
        elif t=='CALL_TRIGGER_FUNC':
            if at(x,0)['sub_type']==wave['func_id']:
                e['grants'].append(at(x,0,0,0))
                if e['configured']:
                    e['波次奖励_已结算波']=e[NUM]
                    e['visible']=True
        elif t=='PICK_PLAYER_DO_ACTION':run(args(at(x,1)),e)
        elif t=='SET_UI_COMP_VISIBLE':
            if at(x,2,0)==r.ROLL:e['visible']=at(x,1,0)
        elif t=='SEND_CUSTOM_EVENT':
            e['events'].append((at(x,0,0),at(x,1,0)))
            if at(x,0,0)==1646669129:e[PH]=at(x,1,0)
        elif t not in ('SET_UI_COMP_TEXT','PICK_UNIT_DO_ACTION','TRAVERSE_TABLE_NEW'):raise AssertionError(t)
def faction(k):
    env={'武将类型':k}
    run(fac['action'],env)
    return env['result']
def ack(env):
    if all(val(x,env) for x in gate['condition']):run(gate['action'],env)
def state(k=1,auto=False,configured=True):
    return {PH:1 if auto else 2,NUM:k,'最终波次数':3,'波次奖励_已结算波':0,'自动过波':auto,'镜像挑战模式':False,
            '玩家本关累计死亡次数':0,'本关死亡次数上限':2,'visible':False,'configured':configured,'grants':[],'events':[],'游戏时长-秒':10}
class Checks(unittest.TestCase):
    @unittest.skipIf(base==M and not (r.WORK/'checksums.json').exists(),
                     'Historical feedback-retest-v1 release receipt archived with its backup')
    def test_manifest(self):
        data=read(r.WORK/'checksums.json')
        for k,v in data['after'].items():
            if overlay and k in overlay['before']:
                self.assertEqual(overlay['before'][k],v,k)
                self.assertEqual(r.sha(((M if base==M else health/'stage')/k).read_bytes()),overlay['after'][k],k)
            else:self.assertEqual(r.sha((base/k).read_bytes()),v,k)
        for k,v in data['guards'].items():self.assertEqual(r.sha((r.PROJECT/k).read_bytes()),v,k)
    def test_actors_and_buttons(self):
        people=read(M/'tables/仆从列表.json')['table_data']['data'][2:]
        expected={k:one(set(read(M/f'editor_table/editorunit/{k}.json')['tags']['items'])&set(r.b.FAC)) for _,k,*_ in people}
        self.assertEqual(len(expected),27)
        self.assertEqual({k:faction(k) for k in expected},expected)
        self.assertEqual(faction(0),'未分类')
        self.assertEqual(sum(z.get('sub_type')==fac['func_id'] for z in walk(read(M/r.b.U4))),2)
        self.assertIn(r.LIST+'.json',doc(r.b.INDEX))
        self.assertNotIn('TRIGGER_PLAYER',str(roster))
        for label,count in zip(r.c.TAB,[27,9,7,7,4]):
            btn=named(ui,'选择阵营'+label)
            s=sub(main,'武将收藏_选择'+label)
            self.assertEqual(btn['event_list'][0]['name'],at(s['event'][0],0,0))
            self.assertEqual(sum(x.get('args_list',[]).count(s['trigger_id']) for x in walk(main['action'])),1)
            change,call=s['action']
            self.assertEqual(at(call,0)['sub_type'],roster['func_id'])
            self.assertFalse(at(call,0,1,0))
            env={at(change,1,0):at(change,2,0)}
            active=[at(x,1,0,2,0) for x in args(at(roster['action'][1],1)) if val(at(x,0,0),env)]
            self.assertEqual(active,[named(ui,'阵营选中'+label)['uid']])
            show=at(roster['action'][4],1,1,0,0)
            keys=[k for k in expected if val(show,{**env,'武将类型':k})]
            self.assertEqual(keys,[k for k,v in expected.items() if label in ('全部',v)])
            self.assertEqual(len(keys),count)
    def test_layout(self):
        for data in (ui,wb):
            ids=[z['uid']for z in walk(data) if z.get('uid')]
            self.assertEqual(len(ids),len(set(ids)))
        t=named(doc(r.ROW),'text')
        self.assertEqual(t['text_border_width'],0)
        self.assertEqual(t['text_border_color']['items'][3],0)
        v=focus(ui,'35d7e6f8')
        for i in '123':
            btn=named(v,'切页'+i)
            self.assertEqual(btn['size'],named(v,'页签底'+i)['size'])
            self.assertEqual(btn['pos_data'],named(v,'军藏导航底'+i)['pos_data'])
            for key in ['军藏主图','常页','亮页']:
                z=named(v,key+i)
                for a,b,w,h in zip(z['pos_data']['items'],btn['pos_data']['items'],z['size']['items'],btn['size']['items']):
                    self.assertLessEqual(abs(a-b)+w/2,h/2)
    def test_modal(self):
        roll=focus(wb,r.ROLL)
        self.assertFalse(roll['visible'])
        self.assertEqual(at(gate['event'][0],0,0),named(roll,'本波确认继续')['event_list'][0]['name'])
        self.assertEqual(sum(z.get('args_list',[]).count(gate['trigger_id']) for z in walk(u['action'])),1)
        anim_id=one(k for k,z in wb['anim_data'].items() if '波次奖励'in z['anim_name'])
        self.assertEqual(wb['ui_anims'].count(anim_id),1)
        play=one(x for x in walk(wave) if x.get('action_type')=='PLAY_UI_COMP_ANIM_NEW' and x['enable'])
        self.assertEqual(at(play,1,0),anim_id)
        registry=base/r.ANIMS
        if '--scroll-only' in sys.argv and base!=M:registry=r.ROOT/'tmp/feedback-scroll-hold/stage'/r.ANIMS
        anim=read(registry)[anim_id]
        self.assertEqual(anim,wb['anim_data'][anim_id],'Map-level animation may still dismiss the result')
        for t in anim['dt']:
            self.assertNotEqual(t['name'],r.ROLL)
            for prop in t['dt']:
                if prop['tp']==4:self.assertEqual(prop['dt']['60']['val'],1)
        self.assertEqual(sum(z.get('action_type')=='ROLE_CHANGE_RES' for z in walk(wave)),3)
    def test_wins(self):
        for k in (1,2,3):
            for auto in (True,False):
                for configured in (True,False):
                    e=state(k,auto,configured)
                    ack(e)
                    run(win['action'],e)
                    run(win['action'],e)
                    self.assertEqual((e[PH],e[NUM],e['grants'],e['events'],e['visible']),(4,k,[6 if auto else 1],[],True))
                    ack(e)
                    ack(e)
                    self.assertEqual((e[NUM],e['events'],e['visible']),(k+1,[(1646669129,1 if k<3 else 3)],False))
    def test_losses(self):
        for prev in (0,1):
            for mirror in (True,False):
                e=state()
                e['镜像挑战模式']=mirror
                e['玩家本关累计死亡次数']=prev
                run(fail['action'],e)
                if not mirror:
                    run(fail['action'],e)
                    self.assertEqual((e[PH],e['visible'],e['events']),(5+prev,True,[]))
                else:self.assertEqual(len(e['events']),1)
                ack(e)
                ack(e)
                self.assertEqual(e['events'],[(1646669129,1) if prev==0 else (1990730222,False)])
                self.assertEqual((e[NUM],e['grants'],e['玩家本关累计死亡次数']),(1,[],prev+1))
    def test_clock(self):
        for k in range(7):
            e=state()
            e[PH]=k
            run(args(at(clock['action'][3],2)),e)
            self.assertEqual(e['游戏时长-秒'],10+(k<4))
if __name__=='__main__':unittest.main(argv=[sys.argv[0]],verbosity=2)
