"""Exercise installed battle and settlement ECA boundaries, without writing to Y3."""
from collections import defaultdict
import unittest
from test_y3_military_vault import VM,read,v,candidate,Break
import y3_vault_unify_rewards as u
from functools import lru_cache

def find_action(doc,kind,test):
    hits=[z for z in v.walk(doc) if z.get('action_type')==kind and test(z)]
    assert len(hits)==1,len(hits)
    return hits[0]

def cond(z):return z['args_list'][0]
hero=read(v.HERO)
apply_bonus=find_action(hero,'IF_THEN_ELSE',lambda x:'军藏_快照0' in str(cond(x)) and 'HAS_KV_ANY' in str(cond(x)))
freeze=find_action(read(v.START),'IF_THEN_ELSE',lambda x:v.fid('战前快照') in str(x))
win=read(v.WIN)
matches=[x['args_list'] for x in v.walk(win) if x.get('arg_type')==100022 and x.get('args_list')
         and isinstance(x['args_list'][0],dict) and x['args_list'][0].get('action_type')=='SET_VARIABLE'
         and '原始领奖状态' in str(x['args_list'][0])]
assert len(matches)==1
hook=matches[0][1]
assert v.fid('结算发券') in str(hook)
@lru_cache(None)
def reward_name(i):
    return read(candidate(u.LANG))[str(read(candidate(u.prop(i)))['name'])]
@lru_cache(None)
def modifier_actions(i):
    data=read(candidate(u.script(i)))
    return u.one(t['action'] for t in data['trigger_dict'].values() if t['event'][0]['event_type']=='OBTAIN_MODIFIER')
dispatch=read(candidate(u.EVENT))['sub_trigger'][u.CLAIM]
assemble=u.actions(u.identifier(dispatch,1150812736000042))
grant=u.actions(u.identifier(dispatch,1150812736000059))[:3]
def rows(k):
    if k=='通关发券':return read(v.WORK.parents[1]/'deliverables/军藏宝库-v01/tables/军藏_通关发券.json')['table_data']['data'][2:]
    return read(v.M/('tables/军藏_'+k+'.json'))['table_data']['data'][2:]
limits=rows('属性上限')
def expected(counts):
    return [min(int(cap),sum(int(row[4+i])*counts.get(j,0) for j,row in enumerate(rows('藏品'),1)))
            for i,(_,_,_,cap) in enumerate(limits)]

class Battle(VM):
    def __init__(self):
        super().__init__()
        self.players={};self.marks=defaultdict(dict);self.adds=[];self.owner={}
    def execute(self,n,L):
        t=n.get('action_type',n.get('condition_type',n.get('sub_type')))
        a=n['args_list']
        E=lambda i:self.execute(a[i],L)
        if t=='SET_VARIABLE' and a[0]['arg_type']==100028:
            var,index=a[0]['args_list']
            L[(var if isinstance(var,list)else var['items'])[1]][self.execute(index,L)]=E(1)
            return
        if t=='GET_NAME_OF_MODIFIER_KEY':return reward_name(E(0))
        if t=='NONE_MODIFIER_KEY':return 0
        if t in ('GET_CUS_EVENT_PARAM','9384d061198e11ef967be8c829c05699','MODIFIER_OWNER'):return 1
        if t=='REMOVE_BUFF_INS':return
        if t=='GET_LOOP_LIST_INDEX':return L['index']
        if t=='LIST_LOOP':
            for index in sorted(E(0)):
                L['index']=index
                self.run(a[1]['args_list'],L)
            return
        if t=='ADD_MODIFIER':
            key=E(1);self.loot.append(key)
            if u.MOD<key<=u.TOKEN:self.run(modifier_actions(key),{})
            return
        if t=='PRINT_MESSAGE_ACTION_TO_DIALOG':return
        if t=='PICK_PLAYER_DO_ACTION':
            assert a[0]['args_list'][0]['items']==['PLAYER_GROUP','playerList']
            for p in self.players:
                self.picked=p
                self.run(a[1]['args_list'],L)
            return
        if t=='PICKED_PLAYER':return self.picked
        if t==11:return L[a[0]['items'][1]]
        if t=='OWNER_PLAYER':return 1 if a[0].get('sub_type')=='MODIFIER_OWNER' else self.owner[E(0)]
        if t=='GET_PLAYER_SAVE_TABLE_VALUE_INTEGER' and self.players:
            return self.players[E(0)].get((E(1),E(2),self.execute(n['op_arg'][0],L)),0)
        if t in ('SET_ENTITY_KV','HAS_KV_ANY','GET_INTEGER_KV') and self.players:
            kv=self.marks[E(0)]
            if t=='SET_ENTITY_KV':kv[E(1)]=E(2);return
            if t=='HAS_KV_ANY':return E(1) in kv
            return kv[E(1)]
        if t=='ADD_ATTR':self.adds.append(tuple(E(i)for i in range(4)));return
        if t=='ARITHMETIC_OPERATION' and E(1)=='/':return E(0)/E(2)
        if t=='ITER_TABLE_KEY_INT':return L['row']
        return super().execute(n,L)
    def claim_rewards(self,row,stars):
        self.loot=[]
        L={'row':row,'奖励效果数组':{},**{f'是否首通{i}星关卡':{1:i<=stars} for i in (1,2,3)}}
        try:self.run(assemble,L)
        except Break:pass
        assert max(L['奖励效果数组'],default=0)<=dispatch['var_data'][1]['奖励效果数组']
        self.run(grant,L)
    def stage(self,level=1,claim=False,prev=0,third=False,chapter='1',formal=True,mirror=False,row=None):
        row=level if row is None else row
        if claim and chapter=='1' and row==level and 1<=level<=15 and formal and not mirror:
            self.claim_rewards(row,3 if third else 1)
        elif not claim:self.save[9,row,'3星奖励领取状态']=third
        self.execute(hook,{'执行玩家':1,'row':row,'关卡编号':chapter,'难度编号':str(level),
                     '原始领奖状态':prev,'领奖行为':claim,'局内招募_正式关卡':formal,'镜像挑战模式':mirror})
    def spawn(self,p,u,owner=None,formal=True,mirror=False):
        self.owner[u]=owner or p
        self.execute(apply_bonus,{'执行玩家':p,'玩家队伍单位':u,'局内招募_正式关卡':formal,'镜像挑战模式':mirror})
    def start(self,formal=True,mirror=False):
        self.execute(freeze,{'局内招募_正式关卡':formal,'镜像挑战模式':mirror})

class Integration(unittest.TestCase):
    def test_no_temporary_observation_actions(self):
        for path in (v.HERO, v.FD/'军藏_结算发券.json'):
            self.assertNotIn('[军藏验收]',str(read(path)),path.name)

    def test_settlement_event_order(self):
        # A victory registers the pending clear, then the shared claim event writes
        # the first-three-star flag before calling the same function in claim mode.
        finish=read(v.END)['sub_trigger']['498086070']
        claim=dispatch
        ordered=[z for z in v.walk(finish) if z.get('sub_type')==win['func_id'] or
                 (z.get('action_type')=='SEND_CUSTOM_EVENT' and z['args_list'][0]['args_list']==[1036803949])]
        self.assertEqual(len(ordered),2)
        self.assertEqual(ordered[0]['args_list'][-1],v.boolean(False))
        self.assertEqual(ordered[1]['args_list'][0],claim['event'][0]['args_list'][0])
        flag=find_action(claim,'SET_PLAYER_SAVE_TABLE_VALUE',lambda x:'3星奖励领取状态' in str(x))
        self.assertIn(flag,list(v.walk(claim['action'][2])))
        last=[x for x in v.walk(claim['action'][3])if x.get('sub_type')==win['func_id']]
        self.assertEqual(len(last),1)
        self.assertEqual(last[0]['args_list'][-1],v.boolean(True))
    def test_exchange_cancel_and_next_battle(self):
        m=Battle();m.put(6,2);m.put(3,29563);m.put(5,3,'藏品')
        m.call('汇总属性');original=[m.get(i)for i in range(31,35)]
        m.click('入口');m.click('切页2');m.click('格5');m.click('兑换');m.click('取消')
        self.assertEqual((m.get(5,'藏品'),m.get(3)),(3,29563))
        m.click('兑换');m.click('确定');m.click('确定')
        self.assertEqual((m.get(5,'藏品'),m.get(3)),(4,29473))
        self.assertEqual([m.get(i+31)-original[i] for i in range(4)],[60,0,2,0])
        m.players[1]=m.save;m.start();m.spawn(1,'captain')
        self.assertEqual([(a[2],a[3])for a in m.adds],[('hp_max',0.24),('defense_phy',0.08)])
    def test_fully_capped_exchange(self):
        m=Battle();m.put(6,2);m.put(3,1000);m.put(1,8,'藏品')
        m.click('入口');m.click('切页2');m.click('格1');m.click('兑换');m.click('确定')
        self.assertEqual((m.get(1,'藏品'),m.get(3),m.debits),(8,1000,[]))
    def test_all_items_and_caps(self):
        for i in range(1,38):
            counts={i:1} if i<=36 else {j:99 for j in range(1,37)}
            m=Battle()
            for j,count in counts.items():m.put(j,count,'藏品')
            m.call('汇总属性')
            self.assertEqual([m.get(31+j)for j in range(4)],expected(counts))
    def test_two_players_two_captains(self):
        m=Battle()
        for player,snapshot in [(1,[6370,4510,140,3075]),(2,[2000,1000,50,1000])]:
            m.players[player]={(20,31+i,'进度'):x for i,x in enumerate(snapshot)}
        m.spawn(1,'before')
        m.start(False);m.start(mirror=True)
        self.assertFalse(m.adds);self.assertFalse(any(m.marks.values()))
        m.start()
        m.players[1][20,31,'进度']=8000
        m.spawn(1,'foreign',owner=2);m.spawn(1,'mirror',mirror=True);m.spawn(1,'camp',formal=False)
        self.assertFalse(m.adds)
        for p,u in [(1,'first'),(1,'first'),(2,'other'),(1,'second')]:m.spawn(p,u)
        self.assertEqual(len(m.adds),12)
        for u,want in [('first',[6.37,4.51,1.4,3.075]),('second',[6.37,4.51,1.4,3.075]),('other',[2,1,0.5,1])]:
            self.assertEqual([(k,field,value)for unit,k,field,value in m.adds if unit==u],
                [('ATTR_BONUS' if i==2 else 'ATTR_ALL_RATIO',limits[i][0],x)for i,x in enumerate(want)])
        self.assertLess(next(i for i,a in enumerate(read(v.START)['action'][1]['args_list'][1]['args_list'])if a==freeze),
                        next(i for i,a in enumerate(read(v.START)['action'][1]['args_list'][1]['args_list'])if isinstance(a,dict) and a.get('action_type')=='SEND_CUSTOM_EVENT'))
    def test_every_stage(self):
        for r in rows('通关发券'):
            n,_,_,normal,first,token,stars,high=map(int,r)
            m=Battle()
            m.stage(n);m.stage(n)
            self.assertEqual(m.get(1),0)
            m.stage(n,True,1,True);m.stage(n,True,2,True)
            self.assertEqual((m.get(1),m.get(2),m.get(5),m.get(n,'待领')),(normal+first,token+stars,high,0))
            m.stage(n,False,2,True);m.stage(n,True,2,True)
            self.assertEqual((m.get(1),m.get(2)),(normal*2+first,token+stars))
    def test_first_three_stars_later(self):
        m=Battle()
        m.stage(3);m.stage(3,True,1)
        self.assertEqual((m.get(1),m.get(2)),(6,1))
        m.stage(3,False,2);m.stage(3,True,2,True)
        self.assertEqual((m.get(1),m.get(2)),(10,2))
        m.stage(3,True,2,True)
        self.assertEqual((m.get(1),m.get(2)),(10,2))
    def test_mixed_high_stages(self):
        m=Battle()
        for i,n in enumerate([11,15,12,14,13],1):
            m.stage(n,False,2,True);m.stage(n,True,2,True)
            self.assertEqual((m.get(2),m.get(5)),(i//3,i%3))
    def test_mismatch_and_failed_claim(self):
        for kwargs in [dict(chapter='2'),dict(level=16),dict(row=2),dict(formal=False),dict(mirror=True)]:
            m=Battle();m.stage(**kwargs);m.stage(claim=True,**kwargs)
            self.assertFalse([x for x in m.save if x[0] in (8,20)])
    def test_full_set_and_replacement(self):
        m=Battle();m.put(6,2);m.put(2,262)
        for i in range(1,41):m.put(i,1,'遗物')
        m.click('入口');m.click('切页3')
        for i in [1,2,3]:m.click('槽'+str(i));m.click('遗选'+str(i));m.click('携带')
        m.click('槽2');m.click('遗选4');m.click('携带');m.click('取消')
        self.assertEqual(m.get(2,'携带'),2)
        m.click('携带');m.click('确定')
        m.click('寻访')
        self.assertEqual([m.get(i,'携带')for i in [1,2,3]],[1,4,3])
        self.assertEqual(m.get(2),262);self.assertEqual(m.debits,[])
        m.click('槽3');m.click('遗选1');m.click('携带');m.click('取消')
        self.assertEqual([m.get(i,'携带')for i in [1,2,3]],[1,4,3])
        m.click('携带');m.click('确定')
        self.assertEqual([m.get(i,'携带')for i in [1,2,3]],[0,4,3])
if __name__=='__main__':unittest.main()
