"""Read actual candidate graphs and execute their pure display branches offline."""
import sys,itertools,operator,unittest,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import y3_battle_feedback as y
from y3_battle_feedback import walk, named, args, at, uid, sub, M, STAGE, FN

source=M if '--live' in sys.argv else STAGE
def load(path):return json.loads(path.read_bytes())
def doc(k):return load(source/k)
def fn(name):return doc(FN+name+'.json')
def public(name):return load(next((M/'global_trigger').rglob(name+'.json')))
tables={}
for k in [y.HERO,y.BOND,y.GEAR]:
    d=load(M/'tables'/(k+'.json'))
    rows=d['table_data']['data']
    tables[d['tid']]={int(r[0]):dict(zip(rows[0],r)) for r in rows[2:]}
funcs={}
for k in ['13_返回羁绊牌实际金币价格','14_返回英雄招募折后徽章']:
    d=public(k)
    funcs[d['func_id']]=d
resources={r['items'][1]['name']:r['items'][1] for r in load(y.PROJECT/'campinfo.json')['role_res_types']}
class Returned(Exception):pass
def simulate(d,env,ui):
    def val(x):
        if not isinstance(x,dict):return x
        t=x.get('sub_type',x.get('condition_type'))
        a=args(x)
        if t==1:return a[0]
        if t in ('VARIABLE',2,6,11,14):return env[a[0]['items'][1]]
        if t=='GET_INTEGER_KV':return env.get(val(a[1]),0)
        if t=='GET_ROLE_RES':return env[val(a[1])]
        if t=='UNIT_HAS_TAG':return val(a[1]) in env['tags']
        if t in ('TYPE_IS_EXIST','ROLE_IN_GROUP','HAS_KV_ANY'):return env.get(t,True)
        if t=='GET_UI_COMP_IN_SCENE_UI':return val(a[1])
        if t=='OWNER_PLAYER':return 1
        if t=='GET_UNIT_LEVEL':return env['level']
        vs=[val(z) for z in a]
        if t in ('INTEGER_COMPARE','FLOAT_COMPARE','BOOL_COMPARE','STRING_COMPARE','ARITHMETIC_OPERATION'):
            return {'==':operator.eq,'>':operator.gt,'>=':operator.ge,'<':operator.lt,'<=':operator.le,'*':operator.mul}[vs[1]](vs[0],vs[2])
        if t in funcs:
            f=funcs[t]
            return simulate(f,{**env,**dict(zip([s['items'][0] for s in f['func_param_list']],vs))},ui)
        if t.endswith('_TABLE_VAR_ND'):
            v=tables[vs[0]][vs[1]][vs[2]]
            return {100002:int,100003:str,100000:float}[x['arg_type']](v)
        if t=='ROUND_DEC':return round(*vs)
        if t=='F2I':return int(vs[0])
        if t=='I2F':return float(vs[0])
        if t=='STR_JOIN':return ''.join(vs)
        if t=='INT_TO_STR':return str(vs[0])
        raise AssertionError(t)
    def run(body):
        for x in body:
            assert x['enable']
            t=x['action_type']
            a=args(x)
            if t=='IF_THEN_ELSE':run(args(a[1 if all(map(val,args(a[0]))) else 2]))
            elif t=='STORAGE_BOX':run(args(a[1]))
            elif t=='SET_VARIABLE':env[args(a[0])[0]['items'][1]]=val(a[1])
            elif t==400342:raise Returned(val(a[0]))
            elif t=='SET_UI_COMP_FONT_COLOR_NORM':ui[val(a[1])+'color']=tuple(map(val,a[2:]))
            elif t in ['SET_UI_COMP_TEXT','SET_UI_COMP_IMAGE_NEW']:ui[val(a[1])]=val(a[2])
            else:raise AssertionError(t)
    try:run(d['action'])
    except Returned as r:return r.args[0]

class Checks(unittest.TestCase):
    def test_prices(self):
        graph=fn(y.PRICE)
        cases=0
        for joined,discount,half,bond,bal,pool,mode,quote in itertools.product([0,1],[0,1],[0,1],[0,1],[0,95,100],[1,7],['normal','mirror','legacy'],[None,0,87]):
            env={'执行玩家':1,'局内招募_正式关卡':mode!='legacy','镜像挑战模式':mode=='mirror',
                 '首将招募_已入队':joined,'首将招募_报价状态':2 if quote!=None else 0,'首将招募_报价徽章':quote,
                 '局内-仆从召唤随机池等级':pool,'实验羁绊_招募折扣':discount,'实验羁绊_羁绊折扣':bond,
                 '实验羁绊_备战半价':half,'装备报价ID_1':134283201 if joined else 0}
            for r in y.RES:env[resources[r]['key']]=bal
            ui={}
            simulate(graph,env,ui)
            g=(quote if quote!=None else 100-10*discount) if joined else 0
            prices=[g if mode=='normal' else 100,None if mode=='mirror' else (100-10*bond)//(1+half),100]
            for key,cost in zip(y.KEYS,prices):
                k=uid(key+'消耗')
                self.assertEqual(ui[k],'—' if cost==None else '免费' if not cost else str(cost))
                self.assertEqual(ui[k+'color'][1]==104,cost!=None and bal<cost)
            self.assertEqual(ui[uid('招募武将货币')],resources[y.RES[0 if mode=='normal' else 2]]['icon_id'])
            cases+=1
        self.assertEqual(cases,864)

    def test_factions(self):
        d=fn(y.FACTION)
        for row in load(M/'tables/仆从列表.json')['table_data']['data'][2:]:
            tags=load(M/'editor_table/editorunit'/(str(row[1])+'.json'))['tags']['items']
            self.assertEqual(simulate(d,{'tags':tags},{}),y.one(set(tags)&set(y.FAC)))
        self.assertEqual(simulate(d,{'tags':[]},{}),'未分类')
        pick=doc(y.PICK)
        for row in named(pick,'人物选择')['children']:
            self.assertFalse(named(named(row,'阵营'),'所属阵营')['swallow_touches'])
        actions=[x for x in walk(sub(doc(y.U4),'子触发器_261')) if x.get('action_type')=='SET_UI_COMP_TEXT' and '阵营.所属阵营' in str(x)]
        self.assertEqual(len(actions),2)
        for x in actions:self.assertEqual(at(x,2)['sub_type'],d['func_id'])

    def test_level(self):
        d=fn(y.LEVEL)
        scene=doc(y.SCENE)['children'][0]['children'][0]
        self.assertEqual([i['name'] for i in scene['children']],['bg','武将等级'])
        for hero,alive,owner,panel,level in itertools.product([True,False],[True,False],[True,False],[True,False],[1,3,6,12]):
            ui={}
            simulate(d,{'tags':['仆从伙伴'] if hero else [],'TYPE_IS_EXIST':alive,'ROLE_IN_GROUP':owner,'HAS_KV_ANY':panel,'level':level},ui)
            self.assertEqual(ui,{'特殊能力循环机制面板.武将等级':f'Lv.{level}'} if all([hero,alive,owner,panel]) else {})
        u4=doc(y.U4)
        listener=sub(u4,'武将升级时刷新场上等级')
        self.assertTrue(listener['enabled'] and listener['call_enabled'] and listener['valid'])
        self.assertEqual(listener['p_trigger_id'],u4['trigger_id'])
        self.assertEqual(args(at(u4['action'][2],1)).count(listener['trigger_id']),1)
        self.assertEqual(args(at(listener['event'][0],0)),['ET_UPGRADE_UNIT'])
        for graph in [doc(y.CYCLE),doc(y.SETUP),listener]:
            self.assertEqual(str(graph).count(d['func_id']),1)
        for k in [y.CYCLE,y.SETUP]:
            for x in walk(doc(k)):
                if x.get('action_type')=='SET_UI_COMP_VISIBLE' and '特殊能力循环机制面板' in str(x):
                    self.assertEqual(args(at(x,2,1)),['特殊能力循环机制面板.bg'])

    def test_buttons(self):
        h=doc(y.HUD)
        for key in y.KEYS:
            b=named(h,key)
            self.assertEqual(len(b['children']),4)
            boxes=[]
            for c in b['children']:
                x,yy=c['pos_data']['items'][:2]
                w,height=c['size']['items']
                l,r,low,hi=x-w/2,x+w/2,yy-height/2,yy+height/2
                self.assertTrue(0<=l<r<=96 and 0<=low<hi<=96)
                for a,bb,cc,dd in boxes:self.assertTrue(r<=a or l>=bb or hi<=cc or low>=dd)
                boxes.append((l,r,low,hi))
        self.assertEqual(str(sub(doc(y.U1),'每秒显示波次星级奖励')).count(fn(y.PRICE)['func_id']),1)
        for x in walk(fn(y.PRICE)):
            if x.get('action_type','').startswith('SET_UI_COMP_'):
                self.assertEqual(sum(c.get('uid')==args(at(x,1))[0] for c in walk(h)),1)

    def test_openers(self):
        def opens(graph):return [x for x in walk(graph) if x.get('action_type')=='SEND_CUSTOM_EVENT' and args(at(x,0))==[1691204224]]
        u3=doc(y.U3)
        self.assertFalse(opens(sub(doc(y.U1),'阶段判定')))
        selected=sub(u3,'子触发器_249')
        self.assertFalse(opens(selected))
        self.assertEqual(args(at(selected['action'][0],1,-1,1)),[False])
        self.assertEqual(args(at(selected['action'][0],1,-1,2)),[y.CARDS])
        for path in [sub(u3,'子触发器_256'),sub(public('作弊'),'子触发器_250')]:
            self.assertEqual(len(opens(path)),1)
        self.assertFalse(doc(y.INIT)['action'][1]['enable'])
        draw=sub(doc(y.U4),'子触发器_261')
        self.assertFalse(draw['var_data'][0]['BOOLEAN']['开发版_指定免费首将_上线关闭'])
        self.assertIn('RANDOM_INT',str(draw))

    def test_scope(self):
        manifest=load(y.WORK/'checksums.json')
        self.assertEqual(set(manifest['after']),y.OLD|y.NEW)
        for k,v in manifest['after'].items():self.assertEqual(y.sha((source/k).read_bytes()),v)
        for k,v in manifest['guards'].items():self.assertEqual(y.sha((y.PROJECT/k).read_bytes()),v)
        self.assertTrue(all(name+'.json' in doc(y.INDEX) for name in y.NAMES))
        if source==M:return
        for k in y.OLD:self.assertEqual(y.sha((M/k).read_bytes()),manifest['before'][k])
        orig=load(M/y.U3)
        args(at(sub(orig,'子触发器_249')['action'][0],1)).pop()
        self.assertEqual(orig,doc(y.U3))
        orig=load(M/y.INIT)
        orig['action'][1]['enable']=False
        self.assertEqual(orig,doc(y.INIT))
        for k in [y.U1,y.U4]:
            old,new=load(M/k),doc(k)
            for i,s in old['sub_trigger'].items():
                if s['trigger_name'] not in ['阶段判定','每秒显示波次星级奖励','子触发器_261']:
                    self.assertEqual(s,new['sub_trigger'][i])
        for key in y.KEYS:self.assertEqual(named(load(M/y.HUD),key)['event_list'],named(doc(y.HUD),key)['event_list'])

if __name__=='__main__':unittest.main(argv=[sys.argv[0]],verbosity=2)

