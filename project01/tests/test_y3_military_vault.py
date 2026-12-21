"""Execute generated native vault nodes in isolation. Does not simulate engine persistence/rendering."""
import sys,json,random,operator,unittest,os
from pathlib import Path
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import y3_military_vault as v
import y3_vault_currency as currency
from functools import lru_cache

staging='--currency' in sys.argv
if staging:sys.argv.remove('--currency')
def candidate(f):
    if os.environ.get('VAULT_CEREMONY_STAGE')=='1':
        c=v.WORK/'ceremony-v4/after'/f.relative_to(v.P)
        if c.exists():return c
    if os.environ.get('VAULT_FEEDBACK_STAGE')=='1':
        c=v.WORK/'feedback-v3/after'/f.relative_to(v.P)
        if c.exists():return c
    if os.environ.get('VAULT_UNIFIED_STAGE')=='1':
        c=v.WORK/'unified-rewards/after'/f.relative_to(v.P)
        if c.exists():return c
    if os.environ.get('VAULT_REWARD_STAGE')=='1':
        reward=v.WORK/'stage-rewards/after'/f.relative_to(v.P)
        if reward.exists():return reward
    if os.environ.get('VAULT_FX_STAGE')=='1':
        fx=v.WORK/'reveal-fx/after'/f.relative_to(v.P)
        if fx.exists():return fx
    if os.environ.get('VAULT_JADE_STAGE')=='1':
        jade=v.WORK/'jade-v2/after'/f.relative_to(v.P)
        if jade.exists():return jade
    alt=currency.DEST/'after'/f.relative_to(v.P)
    return alt if staging and alt.exists() else f

def read(path):return json.loads(path.read_bytes())
@lru_cache(maxsize=1)
def timelines():return read(candidate(v.M/'uianim.json'))
src=v.M if (v.FD/'军藏_开启宝箱.json').exists() else v.WORK/'after/maps/map3'
fd=src/'global_trigger/function/new/UI'
functions={a['func_id']:a for p in fd.glob('军藏_*.json') if (a:=read(candidate(p)))}
for path in [currency.PUBLIC,currency.PAYMENT,*[v.FD/('军藏_'+name+'.json') for name in currency.NAMES]]:
    a=read(candidate(path));functions[a['func_id']]=a
if '--history' in sys.argv:
    sys.argv.remove('--history')
    for path in (v.WORK/'history-fix-v1/after').rglob('军藏_*.json'):
        a=read(path);functions[a['func_id']]=a
if '--n1' in sys.argv:
    sys.argv.remove('--n1')
    src=v.WORK/'n1/after/maps/map3'
    for path in (src/'global_trigger/function/new/UI').glob('军藏_*.json'):
        a=read(path);functions[a['func_id']]=a
tables={}
for path in [*(v.M/'tables').glob('军藏_*.json'),*(v.M/'tables').glob('关卡介绍*奖励表.json')]:
    d=read(candidate(path))
    fields,types,*rows=d['table_data']['data']
    tables[d['tid']]={r[0]:dict(zip(fields,r))for r in rows}
events={}
for a in read(candidate(fd.parents[2]/'trigger/UI/安全区界面风格交互.json'))['sub_trigger'].values():
    if a['trigger_name'].startswith('军藏_'):events[a['trigger_name'][3:]]=a['action']
class Break(Exception):pass
class VM:
    def __init__(self):
        self.save={};self.kv={};self.ui={};self.r=random.Random(3221)
        self.role={};self.debits=[]
        self.timers=[];self.hold=False
        self.sequences=[];self.timelines=[]
        self.ui_events=[]
    def call(self,name,*args):
        self.invoke(v.fid(name),[1,*args])
    def invoke(self,f,args):
        if f.startswith('c38cdfb8'):return
        doc=functions[f];local={}
        for group in doc['var_data'][0].values():local.update(group)
        params=doc['func_param_list']
        assert sum(x['items'][1] for x in params)<=len(args)<=len(params)
        for param,value in zip(params,args):local[param['items'][0]]=value
        for a in doc['action']:
            result=self.execute(a,local)
            if a['action_type']==400342:return result
    def click(self,name):
        self.run(events[name],{})
        if not self.hold:self.flush()
    def flush(self):
        queued,self.timers=self.timers,[]
        for _,acts,local in sorted(queued,key=lambda timer:timer[0]):self.run(acts,local)
    def run(self,acts,L):
        for a in acts:self.execute(a,L)
    def execute(self,n,L):
        t=n.get('action_type',n.get('condition_type',n.get('sub_type')))
        aa=n['args_list']
        E=lambda x:self.execute(x,L)
        V=lambda i:E(aa[i])
        if n.get('enable') is False:return
        if t==400342:return V(0)
        if t=='I2F':return float(V(0))
        if t=='F2I':return int(V(0))
        if t=='FLOAT_TO_STR_NEW':return format(V(0),'.%df'%V(1))
        if t=='RUN_ONCE_TIMER_NO_SAVE':
            self.timers.append((V(0),aa[1]['args_list'],L.copy()));return
        if t=='SET_UI_IMAGE_COLOR_HEX':self.ui[V(1),t]=V(2);return
        if t=='PLAY_UI_COMP_SEQUENCE':
            self.sequences.append((V(1),E(n['op_arg'][0]),E(n['op_arg'][1])))
            return
        if t=='PLAY_UI_COMP_ANIM_NEW':
            self.timelines.append(V(1))
            for row in timelines()[V(1)]['dt']:
                for track in row['dt']:
                    if track['tp']==5 and '0' in track['dt']:
                        self.ui[row['name'],'SET_UI_COMP_VISIBLE']=track['dt']['0']['val']
            return
        if t=='GET_CURRENT_LEVEL':return 'test-map'
        if t=='PICKED_PLAYER':return 1
        if t=='GET_ROLE_RES':return self.role.get(V(1),0)
        if t=='ROLE_SET_RES':self.role[V(1)]=V(2);return
        if t=='ROLE_CHANGE_RES':self.role[V(1)]=self.role.get(V(1),0)+V(2);return
        if t=='STORAGE_BOX':
            assert not aa[0]['args_list']
            return self.run(aa[1]['args_list'],L)
        if t==v.PAY:
            self.debits.append((V(0),V(1)))
            return self.invoke(t,[E(x) for x in aa])
        if t in (2,6,'VARIABLE') or (t==1 and n.get('arg_type')==100081):
            value=L[aa[0]['items'][1]]
            return value[V(1)] if len(aa)>1 else value
        if t=='SET_VARIABLE_STR_LIST':L[aa[0]['args_list'][0]['items'][1]]=V(1).split(V(2));return
        if t=='LEN_OF_VAR':return len(V(0))
        if t=='STR_TO_INT':return int(V(0))
        if t=='GET_PLAYER_SAVE_DATA_TABLE_VALUE':return V(1)
        if t=='GET_TABLE_TABLE_VAR_1D':return V(0),V(1)
        if t=='TABLE_HAS_KEY':return (*V(0),V(1)) in self.save
        if t==1:return aa[0]
        if t in ('TRIGGER_PLAYER','GET_CLIENT_ROLE'):return 1
        if t=='7d5c80a8f8e311efb25ff97912079429':return self.chapter
        if t=='SET_VARIABLE':L[aa[0]['args_list'][0]['items'][1]]=V(1);return
        if t=='TRIGGER_UI_EVENT':
            self.ui_events.append((V(0),V(1),V(2)))
            return
        if t=='CALL_TRIGGER_FUNC':
            call=aa[0];args=[E(x) for x in call['args_list']]
            if call['sub_type']==v.CREDIT and call['op_arg_enable'][0]:args.append(E(call['op_arg'][0]))
            return self.invoke(call['sub_type'],args)
        if t=='IF_THEN_ELSE':
            self.run(aa[1 if all(E(x) for x in aa[0]['args_list'])else 2]['args_list'],L);return
        if t=='OR':return any(E(x) for x in aa[0]['args_list'])
        if t=='BREAK_LOOP':raise Break()
        if t in ('FOR_INT_DO_ACTION','FOR_INT_DO_ACTION_NEW'):
            for i in range(V(1),V(2)+1):
                L[aa[0]['args_list'][0]['items'][1]]=i
                try:self.run(aa[3]['args_list'],L)
                except Break:break
            return
        if t=='SET_ENTITY_KV':self.kv[V(1)]=V(2);return
        if t=='HAS_KV_ANY':return V(1) in self.kv
        if t.endswith('_KV'):return self.kv[V(1)]
        if 'PLAYER_SAVE_TABLE_VALUE' in t:
            k=(V(1),V(2),E(n['op_arg'][0]))
            if t.startswith('GET'):return self.save.get(k,0)
            assert (k[0]==9 and k[2] in [f'{i}星奖励领取状态' for i in (1,2,3)]) or (k[0]==20 and 1<=k[1]<=50) or (k[0]==8 and k[1]==1 and k[2] in [currency.VERSION,*[r[0] for r in v.RESOURCES.values()]]),k
            if t.startswith('SET'):self.save[k]=V(3)
            elif t.startswith('ADD'):self.save[k]=self.save.get(k,0)+V(3)
            else:self.save.pop(k,None)
            return
        if t.endswith('_TABLE_VAR_ND'):
            raw=tables[V(0)][str(V(1))][V(2)]
            return int(raw or 0)if 'INTEGER' in t or t=='GET_MODIFIER_TABLE_VAR_ND' else raw
        if t.startswith('SET_UI_COMP_'):
            a,b=(2,1)if t.endswith('VISIBLE')else (1,2)
            self.ui[(V(a),t)]=V(b);return
        if t=='STR_JOIN':return ''.join(E(a) for a in aa)+''.join(E(a) for a,on in zip(n.get('op_arg',[]),n.get('op_arg_enable',[])) if on)
        if t=='INT_TO_STR':return str(V(0))
        if t=='RANDOM_INT':return self.r.randint(V(0),V(1))
        if t in ('MATH_OPERATION','ARITHMETIC_OPERATION') or t.endswith('_COMPARE'):
            if V(1)=='/':return V(0)/V(2)
            return {'+':operator.add,'-':operator.sub,'*':operator.mul,'==':operator.eq,'!=':operator.ne,'>':operator.gt,'<':operator.lt,'>=':operator.ge,'<=':operator.le}[V(1)](V(0),V(2))
        raise ValueError(t)
    def get(self,i,k='进度'):
        if i in v.RESOURCES and k=='进度':
            name,key,_=v.RESOURCES[i]
            amount=self.save.get((8,1,name),0)
            assert self.role.get(key,0)==amount
            return int(amount)
        return self.save.get((20,i,k),0)
    def put(self,i,x,k='进度'):
        if i in v.RESOURCES and k=='进度':
            name,key,_=v.RESOURCES[i]
            self.role[key]=self.save[8,1,name]=x
        else:self.save[20,i,k]=x

class Replay(unittest.TestCase):
    def setUp(self):
        self.vm=m=VM()
        m.save[9,1,'奖励领取状态']=2
        m.click('入口')
        self.assertEqual(m.kv['军藏_开启'],1)
    def test_exact_gate(self):
        for stage,status,flag,opened in [(2,2,1,0),(15,2,0,0),(1,0,0,0),(1,1,0,1),(1,2,0,1),(1,0,2,1)]:
            m=VM();m.save[9,stage,'奖励领取状态']=status;m.put(6,flag)
            m.click('入口')
            self.assertEqual(m.kv.get('军藏_开启',0),opened)
        win=read(src/'global_trigger/trigger/UI/通关结算信息.json')['sub_trigger']['498086070']['action'][0]
        hook=win['args_list'][1]['args_list'][-1]
        for chapter,difficulty,formal,mirror,access in [('1',1,True,False,2),('1',2,True,False,0),('1',1,True,True,0),('2',1,True,False,0),('1',1,False,False,0)]:
            m=VM();m.chapter=chapter
            for _ in range(2):m.run([hook],{'玩家挑战难度':difficulty,'局内招募_正式关卡':formal,'镜像挑战模式':mirror})
            self.assertEqual(m.get(6),access)
            self.assertEqual(m.get(1),0)
    def test_gate_and_claim(self):
        from test_y3_vault_integration import Battle
        m=Battle();m.click('入口');self.assertFalse(m.save)
        for _ in range(2):m.call('结算发券',1,0,0,0)
        for _ in range(2):m.stage(1,True,1,True)
        self.assertEqual((m.get(1),m.get(2)),(10,2))
        m.call('结算发券',1,0,2,1);m.stage(1,True,2,True)
        self.assertEqual((m.get(1),m.get(2)),(12,2))
        for _ in range(4):
            m.call('结算发券',15,0,2,1);m.stage(15,True,2,True)
        self.assertEqual(m.get(2),3)
        self.assertEqual(m.get(5),1)
    def test_draw(self):
        m=self.vm;m.put(1,11);m.put(11,29);m.put(21,29)
        m.click('选池2');m.click('十连');self.assertEqual(m.get(1),11)
        m.click('选池1');m.click('十连');self.assertEqual(m.get(1),1)
        self.assertIn(m.kv['军藏_掉落1'],[11,12])
        self.assertEqual((m.get(11),m.get(3),m.get(4)),(39,220,0))
        m.click('单抽');self.assertEqual(m.get(1),1)
        m.click('返回');m.click('选池2');m.click('单抽')
        self.assertEqual((m.get(1),m.get(4),m.get(12),m.get(22)),(0,1,1,0))
        m.click('前往图鉴');m.click('加成');m.click('知道');m.click('关闭')
        self.assertEqual(m.kv['军藏_开启'],0)
    def test_refund_exchange(self):
        m=self.vm;m.put(1,10)
        for i in range(1,13):m.put(i,8,'藏品')
        m.click('十连');self.assertGreater(m.get(3),150)
        m.click('返回');m.click('切页2');m.click('兑换');self.assertEqual(m.kv['军藏_弹窗'],0)
        m.put(1,0,'藏品');m.put(3,40);m.click('格1');m.click('兑换')
        m.put(3,0);m.click('确定');self.assertEqual(m.get(1,'藏品'),0)
        m.put(3,40);m.click('兑换');m.click('确定');m.click('确定')
        self.assertEqual((m.get(1,'藏品'),m.get(3)),(1,0))
        m.call('战前快照');self.assertGreater(m.kv['军藏_快照0'],0)
    def test_relic(self):
        m=self.vm;m.put(2,42);m.click('切页3')
        for i in range(40):
            m.click('寻访')
            if '遗获返回' in events:
                self.assertEqual(m.kv['军藏_弹窗'],5)
                m.click('遗获返回')
        self.assertEqual(sum(m.get(j,'遗物') for j in range(1,41)),40)
        m.click('寻访');self.assertEqual(m.get(2),2)
        for i in [1,2,3]:
            m.click('槽'+str(i));m.click('遗选'+str(i));m.click('携带')
        m.click('槽1');m.click('遗选4');m.click('携带');m.click('取消')
        self.assertEqual(m.get(1,'携带'),1)
        m.click('携带');m.click('确定')
        self.assertEqual([m.get(i,'携带')for i in (1,2,3)],[4,2,3])
        m.click('携带');m.click('确定');self.assertEqual(m.get(1,'携带'),0)
        m.click('遗概率');m.click('知道');m.click('遗记录');m.click('下页')
    def test_failed_record_does_not_advance_or_repay(self):
        m=self.vm;m.put(1,10);m.put(7,50);m.put(8,50)
        m.put(1,'旧记录','记录')
        execute=m.execute
        def drop_write(n,L):
            if n.get('action_type')=='SET_PLAYER_SAVE_TABLE_VALUE' and L.get('字段')=='记录':return
            return execute(n,L)
        m.execute=drop_write
        m.click('十连')
        self.assertEqual((m.get(1),m.get(11),m.get(7),m.get(8)),(0,10,50,50))
        before={k:x for k,x in m.save.items() if k[2]!='记录' and k!=(20,7,'进度')}
        m.execute=execute;m.call('写入记录')
        self.assertEqual(m.get(7),1)
        self.assertEqual(m.get(1,'记录'),m.kv['军藏_本笔'])
        self.assertEqual(before,{k:x for k,x in m.save.items() if k[2]!='记录' and k!=(20,7,'进度')})
    def test_pages_and_cap(self):
        m=self.vm;m.put(11,100);m.put(1,600)
        for j in (1,2,3):
            m.click('选池'+str(j))
            for name in ['节点','概率']:m.click(name);m.click('知道')
            m.click('切页2')
            for i in range(1,13):
                m.click('格'+str(i));self.assertEqual(m.kv['军藏_藏品'],12*(j-1)+i)
            m.click('切页1')
        for j in range(55):m.click('十连');m.click('返回')
        self.assertEqual((m.get(8),m.get(7),m.get(13)),(50,5,550))
        self.assertLessEqual(m.get(23),19)
        m.click('记录')
        for i in range(10):m.click('下页')
        self.assertEqual(m.kv['军藏_记录页'],9)
        self.assertTrue(all(m.get(31+i)<=k for i,k in enumerate([8000,6000,200,4000])))
    def test_history(self):
        m=self.vm;m.put(11,100);m.put(1,200)
        names={i:r[1] for i,r in enumerate(read(v.M/'tables/军藏_藏品.json')['table_data']['data'][2:],1)}
        line=lambda i:m.ui[(v.uid('说明'+str(i)),'SET_UI_COMP_TEXT')]
        m.click('单抽');legacy=m.get(1,'记录');m.click('返回')
        for i in range(16):
            pool=i%3+1;m.click('选池'+str(pool))
            prev=m.get(3);m.click('十连')
            raw=m.get(m.get(7),'记录')
            drops=[m.kv['军藏_掉落'+str(j)] for j in range(1,11)]
            self.assertEqual([int(s) for s in raw.split('-')],[pool,*drops,m.get(3)-prev])
            self.assertLessEqual(len(raw.encode('ascii')),36)
            m.click('返回');before=m.save.copy();m.click('记录')
            self.assertEqual(line(0).split()[3:],[names[x] for x in drops])
            self.assertIn('+'+str(m.get(3)-prev)+'积分',line(0))
            if not i:self.assertEqual(line(1),legacy)
            m.click('知道');self.assertEqual(m.save,before)
        self.assertEqual(m.get(1),39)
        m.save.pop((20,16,'记录'));m.click('记录')
        self.assertIn('缺失',line(1))
        m.click('知道');m.put(7,15);m.click('十连')
        self.assertEqual(m.get(7),16);self.assertTrue(m.get(16,'记录'))
if __name__=='__main__':unittest.main()
