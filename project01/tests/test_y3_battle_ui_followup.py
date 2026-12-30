"""Use the staged/published JSON; compare only the intended edits against the backup."""
import json,sys,unittest,operator,zipfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import y3_battle_ui_followup as h
from y3_battle_ui_followup import r,b,walk,sub,named,at,args,one
live='--live' in sys.argv
kill_only='--kill-only' in sys.argv
manifest=None if kill_only else json.loads((h.WORK/'checksums.json').read_bytes())
if live and not kill_only:
    backups=Path('C:/Users/littl/Documents/Y3Backups')
    archive=zipfile.ZipFile(max(backups.glob('ProjectMonster02-battle-ui-followup-*.zip'),key=lambda f:f.stat().st_mtime))
    assert json.loads(archive.read('feedback-checksums.json'))==manifest
def before(k):
    raw=archive.read('maps/map3/'+k) if live else (h.M/k).read_bytes()
    assert r.sha(raw)==manifest['before'][k]
    return json.loads(raw)
def get(k):
    if kill_only:
        root=h.M if live or k!=b.U1 else h.ROOT/'tmp/kill-bubble/stage'
        return json.loads((root/k).read_bytes())
    raw=((h.M if live or k not in h.FILES else h.WORK/'stage')/k).read_bytes()
    if k in h.FILES:assert r.sha(raw)==manifest['after'][k]
    return json.loads(raw)
def cue():
    return sub(get(b.U1),'子触发器_225')['action'][1]
def run(s,killer,serial,phase=2):
    env={'当前游戏进程阶段':phase,'装备战斗场次序号':serial,'playerList':[1]}
    said=[]
    table=get(h.SPEECH)['table_data']['data']
    def ev(x):
        t=x.get('sub_type',x.get('condition_type'))
        a=args(x)
        if t==1:return a[0]
        if t in (2,6,14):
            if x['arg_type']==100003:assert t==2
            return env[a[0]['items'][1]]
        if t=='KILLER_UNIT':return killer
        v=[ev(y)for y in a]
        if t=='TYPE_IS_EXIST':return v[0] is not None
        if t=='IS_UNIT_ALIVE':return v[0]['alive']
        if t=='UNIT_HAS_TAG':return v[1] in v[0]['tags']
        if t=='OWNER_PLAYER':return v[0]['owner']
        if t=='ROLE_IN_GROUP':return v[0] in v[1]
        if t=='HAS_KV_ANY':return v[1] in v[0]
        if t=='GET_INTEGER_KV':return v[0][v[1]]
        if t.endswith('_COMPARE'):return {'==':operator.eq,'!=':operator.ne}[v[1]](v[0],v[2])
        assert t=='10de055d7b7b11f1aad7d51300c43100'
        return next((row[table[0].index(v[1])]for row in table[2:]if row[1]==v[0]['id']),'')
    def execute(seq):
        for x in seq:
            assert x['enable']
            t=x['action_type']
            if t=='STORAGE_BOX':execute(args(at(x,1)))
            elif t=='IF_THEN_ELSE':execute(args(at(x,1 if all(ev(c)for c in args(at(x,0)))else 2)))
            elif t=='SET_VARIABLE':env[at(x,0,0)['items'][1]]=ev(at(x,1))
            elif t=='SET_ENTITY_KV':ev(at(x,0))[ev(at(x,1))]=ev(at(x,2))
            elif t=='CALL_TRIGGER_FUNC':
                assert at(x,0)['sub_type']=='834136de47fa11efb719e8c829c05699'
                assert at(x,0)['op_arg_enable']==[False,True,False]
                said.append(ev(at(x,0,1)))
            else:raise AssertionError(t)
    execute([s])
    return said

class Cases(unittest.TestCase):
    def test_continue(self):
        d=get(b.U3)
        main=at(sub(d,'子触发器_249')['action'][0],1)
        add=args(main).pop()
        self.assertEqual(d,before(b.U3))
        self.assertTrue(add['enable'])
        self.assertEqual(add['action_type'],'SEND_CUSTOM_EVENT')
        self.assertEqual(at(add,0,0),h.DRAW)
        self.assertEqual(at(add,1)['sub_type'],'TRIGGER_PLAYER')
        self.assertFalse(any(x.get('enable') and x.get('action_type')=='SET_UI_COMP_VISIBLE'for x in args(main)))
        self.assertNotIn(str(h.DRAW),str(sub(get(b.U1),'阶段判定')))
        manual=sub(get(b.TR+'游戏业务/作弊.json'),'子触发器_250')
        self.assertEqual(at(manual['action'][0],1,0,1,0),False)
        self.assertEqual(at(manual['action'][0],2,1,0,0),h.DRAW)
    def test_gains_only(self):
        new,old=get(r.WAVE),before(r.WAVE)
        def numbers(d):
            return [z for z in walk(d)if z.get('action_type')=='SET_UI_COMP_TEXT' and '羁绊结算_'in str(z)]
        self.assertEqual(len(numbers(new)),3)
        for x,y in zip(numbers(new),numbers(old)):
            self.assertEqual(at(x,2,1)['sub_type'],'FLOAT_TO_STR_NEW')
            self.assertEqual(at(x,2,1,1,0),0)
            self.assertEqual(at(x,2,1,0),at(y,2,1,0))
            args(at(x,2))[1]=at(y,2,1)
        self.assertEqual(new,old)
    def test_badge(self):
        panel=get(b.SCENE)['children'][0]['children'][0]
        bg,disk,num=panel['children']
        self.assertEqual(bg,before(b.SCENE)['children'][0]['children'][0]['children'][0])
        self.assertFalse(disk['visible'])
        self.assertEqual(disk['pos_data'],num['pos_data'])
        self.assertGreater(disk['pos_data']['items'][0]-13,94)
        d=get(h.LEVEL)
        show,label=args(at(d['action'][0],1,0,1))
        self.assertEqual(at(show,2,1,0),'特殊能力循环机制面板.'+disk['name'])
        self.assertEqual(at(label,2,0)['sub_type'],'GET_UNIT_LEVEL')
        self.assertNotIn('Lv.',str(d))
    def test_hud(self):
        root=named(get(b.HUD),'战斗次数血量')
        for i,side in enumerate(root['children']):
            icon=named(side,'icon')
            self.assertEqual(named(icon,'head')['image'],h.JEWELS[i])
            self.assertEqual(named(icon,'阵线标识')['text']['items'][0],'我敌'[i])
            tag=side['children'][-1]
            pos=lambda t:t['pos_data']['items'][0]
            self.assertGreater(abs(pos(tag)-pos(icon)),93)
            self.assertGreater(abs(pos(tag)-250),132)
            self.assertEqual(named(side,'bar_progress'),named(before(b.HUD),side['name'])['children'][0])
    def test_icons(self):
        for key,(_,soldier,art) in h.CAPTAINS.items():
            k=h.unit(key)
            prev=before(k)
            prev.update(icon=art,mini_map_icon=art,enemy_mini_map_icon=art,separate_enemy_icon=True)
            self.assertEqual(prev,get(k))
            self.assertEqual(get(h.unit(soldier))['icon'],art)
    def test_kill_refs(self):
        u=get(b.U1)
        d=sub(u,'子触发器_225')
        self.assertTrue(u['valid'] and d['valid'] and u['enabled'] and d['call_enabled'])
        self.assertEqual([d['trigger_id']],args(at(u['action'][3],1)))
        self.assertTrue(u['action'][3]['enable'])
        self.assertEqual(at(d['event'][0],0,0),'ET_UNIT_DIE')
        self.assertEqual(at(d['condition'][0],0,0)['items'],['BOOLEAN','镜像挑战模式'])
        self.assertEqual(at(d['condition'][0],1,0),'==')
        self.assertIs(at(d['condition'][0],2,0),False)
        self.assertEqual(at(d['condition'][1],1,0),'AI单位')
        self.assertEqual(at(d['action'][2],3,0),'判断阶段变更')
        self.assertEqual(d['var_data'][0]['STRING']['本次击杀台词'],'')
        ref={'arg_type':100003,'sub_type':2,'args_list':[{'__tuple__':True,'items':['STRING','本次击杀台词','local']}]}
        def node(n):
            return one(x for x in walk(d['action'][1]) if x.get('element_id')==2101294702000000+n)
        self.assertEqual(at(node(4),0),ref)
        self.assertEqual(at(node(1),0,1),ref)
        self.assertEqual(at(node(3),0,0),ref['args_list'][0])
        self.assertEqual(at(node(3),1)['sub_type'],get(h.LINES)['func_id'])
        self.assertEqual(at(node(1),0)['sub_type'],get(h.TALK)['func_id'])
        self.assertEqual(at(node(1),0)['op_arg'][1]['args_list'],[2.2])
        self.assertFalse(any(None in x.get('args_list',[]) for x in walk(d['action'][1])))
    def test_empty_line(self):
        hero=dict(id=-1,owner=1,alive=True,tags=['仆从伙伴'])
        self.assertFalse(run(cue(),hero,1))
        self.assertNotIn(h.TRIGGER,hero)
    def test_27_kill_lines(self):
        s=cue()
        roster=get('tables/仆从列表.json')['table_data']['data'][2:]
        self.assertEqual(len(roster),27)
        for _,key,*_ in roster:
            hero=dict(id=key,owner=1,alive=True,tags=['仆从伙伴'])
            self.assertFalse(run(s,hero,1,1))
            line=run(s,hero,1)
            self.assertTrue(line and line[0])
            self.assertFalse(run(s,hero,1))
            self.assertEqual(run(s,hero,2),line)
    def test_exclusions(self):
        s=cue()
        for owner,alive,tags in [(31,True,['仆从伙伴']),(1,False,['仆从伙伴']),(1,True,['仆从伙伴','已死亡']),(1,True,[])]:
            self.assertFalse(run(s,dict(id=134235305,owner=owner,alive=alive,tags=tags),1))
        self.assertFalse(run(s,None,1))
    def test_preserved(self):
        new,old=get(b.U1),before(b.U1)
        death=sub(new,'子触发器_225')
        death['action'].pop(1)
        self.assertEqual(death['var_data'][2][-2:],['本次击杀台词','已说话场次'])
        death['var_data']=sub(old,'子触发器_225')['var_data']
        self.assertEqual(new,old)
        for k,v in manifest['guards'].items():self.assertEqual(r.sha((h.PROJECT/k).read_bytes()),v,k)
if __name__=='__main__':
    cases=['Cases.test_'+n for n in ('kill_refs','27_kill_lines','exclusions','empty_line')] if kill_only else []
    unittest.main(argv=[sys.argv[0],*cases],verbosity=2)
