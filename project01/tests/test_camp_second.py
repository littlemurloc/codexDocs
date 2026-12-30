"""Read the candidate or published files and exercise their real UI and ECA data."""
import json,sys,unittest,itertools
from pathlib import Path
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import y3_camp_second as c
from y3_camp_second import M,walk,sub,named,focus,args,at,one,uid
base=M if '--live' in sys.argv else c.STAGE
def read(path):return json.loads(path.read_bytes())
def doc(k):return read(base/k)
ui=doc(c.UI)
main=doc(c.MAIN)
roster=sub(main,'子切页按钮-角色')
vault=focus(ui,'35d7e6f8')
tiers=sub(doc(c.INIT),'challengeIndex_2')
loop=at(tiers['action'][3],1,1,1,0,1,0,3,0)
valid=args(at(loop,3,0,1))
def rect(x):
    a,b=x['pos_data']['items'][:2]
    w,h=x['size']['items']
    return a-w/2,b-h/2,a+w/2,b+h/2
def inside(x,l,b,r,t):
    a,y,u,v=rect(x)
    return l<=a<u<=r and b<=y<v<=t
def overlap(x,y):
    a,b,r,t=rect(x)
    j,k,l,m=rect(y)
    return a<l and j<r and b<m and k<t
class Camp(unittest.TestCase):
    def test_batch_manifest(self):
        h=read(c.WORK/'checksums.json')
        self.assertEqual(set(h['after']),c.NEW|c.OLD)
        for k,v in h['after'].items():self.assertEqual(c.sha((base/k).read_bytes()),v,k)
        for k,v in h['guards'].items():self.assertEqual(c.sha((c.PROJECT/k).read_bytes()),v,k)
    def test_unique_ids_and_events(self):
        ids=[x['uid'] for x in walk(ui) if x.get('uid')]
        self.assertEqual(len(ids),len(set(ids)))
        self.assertEqual(len(roster['event']),6)
        self.assertEqual(sum(args(x).count(roster['trigger_id']) for x in walk(main['action']) if 'args_list' in x),1)
        for ev in roster['event']:
            self.assertTrue(ev['enable'])
            buttons=[z for z in walk(ui) if any(t.get('name')==at(ev,0,0) for t in z.get('event_list',[]))]
            if ev==roster['event'][0]:
                self.assertEqual({z['uid'] for z in buttons},{at(t,2,0) for t in args(at(roster['action'][0],0,0,0))})
            else:self.assertEqual(len(buttons),1)
            for btn in buttons:
                self.assertEqual(btn['event_list'][0]['type'],30)
                self.assertTrue(btn['event_list'][0]['enabled'])
    def test_vault(self):
        for i in '123':
            for pat,keys,bounds in [('切页',['常页','页签底','亮页','军藏导航底'],(52,290,460,910)),
                                    ('选池',['池底','已选池底'],(420,938,1165,1044)),
                                    ('槽',['槽底','亮槽底'],(476,710,1236,850))]:
                btn=named(vault,pat+i)
                self.assertTrue(inside(btn,*bounds))
                self.assertEqual(btn['event_list'][0]['type'],30)
                for key in keys:self.assertEqual(rect(btn),rect(named(vault,key+i)))
            for key in ['宝箱名称','池状态','已选池名','已选状态','缩略图','池红点']:
                self.assertTrue(inside(named(vault,key+i),*rect(named(vault,'选池'+i))),key)
            for key in ['槽名','亮槽名','槽图','槽号底','槽号']:
                self.assertTrue(inside(named(vault,key+i),*rect(named(vault,'槽'+i))),key)
        for k in ['切页','选池','槽']:
            self.assertFalse(any(overlap(named(vault,k+i),named(vault,k+j)) for i,j in itertools.combinations('123',2)))
    def test_relic_ids(self):
        cells=[]
        for i in range(1,41):
            btn=named(vault,'遗选'+str(i))
            self.assertIn('遗选'+str(i)+'__',btn['event_list'][0]['name'])
            self.assertTrue(inside(btn,542,200,1250,605))
            cells.append(btn)
            for key in ['遗选框','遗图','遗暗']:
                self.assertEqual(btn['pos_data'],named(vault,key+str(i))['pos_data'])
            self.assertTrue(inside(named(vault,'编号'+str(i)),*rect(btn)))
        self.assertFalse(any(overlap(a,b) for a,b in itertools.combinations(cells,2)))
        self.assertEqual(sorted(Counter(t['pos_data']['items'][1] for t in cells).values()),[10]*4)
    def test_filter(self):
        heroes=read(M/'tables/仆从列表.json')['table_data']['data'][2:]
        tags={r[1]:one(set(read(M/f'editor_table/editorunit/{r[1]}.json')['tags']['items'])&set(c.TAB)) for r in heroes}
        faction=read(M/c.b.FN/'返回武将所属阵营.json')['func_id']
        first,highlight,clear,box,iteration,finish=roster['action']
        self.assertEqual([x['action_type'] for x in args(at(first,2))[-2:]],['SET_UI_COMP_VISIBLE','SET_UI_COMP_PARENT'])
        self.assertEqual(clear['action_type'],'ITER_UI_COMP_DO')
        self.assertEqual(at(finish,1,0,0)['sub_type'],read(M/c.b.FN/'刷新安全区武将选择.json')['func_id'])
        self.assertEqual(at(iteration,1,0,1,0)['action_type'],'IF_THEN_ELSE')
        create=at(iteration,1,1)
        self.assertEqual(at(create,1,1,2)['sub_type'],'ITER_TABLE_KEY_INT')
        self.assertEqual([at(z,2,0) for z in args(at(create,1))[-4:]],['upgradePartner','showHeroSkillDetails','joinBattle','pickAPartner'])
        for label,num in zip(c.TAB,[27,9,7,7,4]):
            btn=named(ui,'选择阵营'+label)
            self.assertFalse(overlap(btn,focus(ui,'de1f3e01')))
            self.assertTrue(inside(btn,28,789,420,854))
            event=btn['uid']
            state={}
            def val(x):
                t=x.get('condition_type',x.get('sub_type'))
                a=args(x)
                if t==1:return a[0]
                if t=='GET_UI_COMP_FROM_EVENT':return event
                if t in ['ANY_COMPARE','STRING_COMPARE']:
                    self.assertEqual(val(a[1]),'==')
                    return val(a[0])==val(a[2])
                if t=='GET_STRING_KV':return state[val(a[1])]
                if t=='GET_UNIT_NAME_TABLE_VAR_ND':return row[1]
                if t==faction:return tags[val(a[0])]
                if t=='OR':return any(val(v) for v in args(a[0]))
                raise ValueError(t)
            self.assertFalse(val(at(first,0,0)))
            action=one(at(z,1,0) for z in args(at(first,2))[:5] if val(at(z,0,0)))
            state[val(at(action,1))]=val(at(action,2))
            active=[]
            for z in args(at(highlight,1)):
                a=at(z,1 if val(at(z,0,0)) else 2,0)
                if val(at(a,1)):active.append(val(at(a,2)))
            self.assertEqual(active,[uid('阵营选中'+label)])
            found=[]
            for row in heroes:
                if val(at(create,0,0)):found.append(row[0])
            self.assertEqual(found,[r[0] for r in heroes if label=='全部' or tags[r[1]]==label])
            self.assertEqual(len(found),num)
    def test_detail(self):
        detail=doc(c.DETAIL)
        unit=at(detail['action'][2],1,1,2)
        self.assertEqual(unit['sub_type'],read(M/c.b.FN/'返回武将所属阵营.json')['func_id'])
        self.assertEqual(at(unit,0,0)['items'],['UNIT_NAME','伙伴单位类型','local'])
        self.assertFalse(at(detail['action'][2],1,2,1,0))
        skills=doc(c.SKILLS)
        for i in range(1,7):
            key=named(named(ui,f'{i}星技能入口'),'解锁状态')['uid']
            role='主动' if i%2 else '被动'
            self.assertEqual({at(x,2,0) for x in walk(skills) if x.get('action_type')=='SET_UI_COMP_TEXT' and at(x,1,0)==key},
                {role+'技能',role+' · 已解锁',f'{role} · 升至{i}星解锁'})
    def test_prefab(self):
        row=doc(one(c.NEW))
        self.assertEqual(sum(x.get('items')==[row['key'],c.ROW] for x in walk(doc(c.TREE))),1)
        self.assertEqual(row['key'],row['data']['prefab_key'])
        self.assertNotEqual(row['key'],read(M/c.PRE)['key'])
        panel=one(row['data']['children'])
        self.assertEqual(panel['name'],'关卡奖励')
        for z in panel['children']:self.assertTrue(inside(z,0,0,204,32))
        self.assertTrue(named(panel,'text')['visible'])
        self.assertFalse(overlap(named(panel,'text'),named(panel,'image')))
        self.assertEqual([x['action_type'] for x in valid[4:]],['SET_UI_COMP_IMAGE_NEW','SET_UI_COMP_TEXT','CREATE_UI_COMP_EVENT_EX_EX','CREATE_UI_COMP_EVENT_EX_EX'])
        self.assertEqual([at(x,2,0) for x in valid[-2:]],['showRewardTips','hideRewardTips'])
        self.assertEqual(at(valid[5],2)['sub_type'],'GET_NAME_OF_MODIFIER_KEY')
        self.assertEqual(at(valid[4],2)['sub_type'],'GET_ICON_BY_BUFF_TYPE')
        for i in range(1,4):
            col=named(ui,f'{i}星奖励')
            self.assertTrue(inside(col,*rect(named(ui,'首通奖励纸匣'))))
            grid=named(col,'通关奖励列表')
            self.assertTrue(inside(grid,0,0,216,134))
            self.assertEqual(grid['grid_size'],row['data']['size'])
            self.assertEqual(grid['grid_count']['items'],[0,1])
            acts=args(at(valid[i-1],1))
            self.assertEqual(at(acts[0],1,1,0),row['key'])
            self.assertEqual(at(acts[0],1,2,0),grid['uid'])
            self.assertFalse(at(acts[1],1,0))
            self.assertEqual(at(acts[1],2,0),named(col,'首通空档'+str(i))['uid'])
            self.assertTrue(any(x.get('action_type')=='SET_UI_COMP_VISIBLE' and at(x,2,0)==at(acts[1],2,0) and at(x,1,0) for x in args(at(tiers['action'][2],1))))
    def test_every_reward(self):
        rows=read(M/'tables/关卡介绍星级奖励表.json')['table_data']['data']
        self.assertEqual(len(rows)-2,180)
        self.assertEqual(at(loop,3,0,0,0,0),at(valid[3],1))
        lang=read(M/'zhlanguage.json')
        ids=set()
        for r in rows[2:]:
            fields=dict(zip(rows[0],r))
            for i in (1,2,3):
                def val(x):
                    t=x['sub_type']
                    a=args(x)
                    if t==1:return a[0]
                    if t==6:return i if a[0]['items'][1]=='i' else j
                    if t=='STR_JOIN':return ''.join(val(v) for v in a+[v for v,k in zip(x['op_arg'],x['op_arg_enable']) if k])
                    if t=='INT_TO_STR':return str(val(a[0]))
                    if t=='FLOAT_COMPARE':return val(a[0])==val(a[2])
                    if t=='TERNARY_OPERATOR_INTEGER':return val(a[1] if val(a[0]) else a[2])
                    raise ValueError(t)
                found=[]
                for j in range(1,val(at(loop,2))+1):
                    key=val(at(valid[3],1,2))
                    if fields[key]:found.append(fields[key])
                self.assertEqual(found,[fields[k] for k in sorted(fields) if k.startswith(str(i)+'星奖励') and fields[k]])
                self.assertLessEqual(len(found)*34,102)
                ids.update(found)
        self.assertEqual(len(ids),37)
        for k in ids:
            name=lang[str(read(M/f'editor_table/modifierall/{k}.json')['name'])]
            self.assertTrue(name)
            self.assertLessEqual(len(name)*16,164)
if __name__=='__main__':unittest.main(argv=[sys.argv[0]],verbosity=2)
