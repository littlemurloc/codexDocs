"""Map3 preparation-only formation entry. Reuse the existing grid and its move state."""
from y3_roster_rotation import *
import y3_roster_jade as jade

W=ROOT/'tmp/formation-entry'
T=2101304101
SELECT,PLACE=1570808599,670442263
EVENT='战斗HUD_布阵_0'
EQUIP='75335536-3ea6-5ebf-a8f5-fa118cabc825'
PHASE='a746f5dd-dd13-4003-b96a-9ef75b60257e'
FILES=(b.U1,b.HUD)
def phase(ui):return one(x for x in walk(ui) if x.get('uid')==PHASE)
def reg(u):return args(one(x for x in walk(u['action']) if SELECT in x.get('args_list',[])))
def timer(u):return at(u['sub_trigger'][str(SELECT)]['action'][5],2)
def visible(k):return ex(100001,'GET_UI_COMP_VISIBLE',TP,b.ui(k))
def add_entry(ui,u):
    ph=phase(ui)
    require(ph['name']=='阶段_1' and ph['size']==tup(1920,1080),'phase')
    btn=deepcopy(b.named(jade.target(ui),'上阵'))
    e.place(btn,1514,141,176,60)
    btn.update(name='布阵入口',uid=uid(EVENT),children=[],visible=True,
        event_list=[dict(action_list=[],enabled=True,name=EVENT,not_wait_network=False,sound_id=None,type=30)],
        font=tup('HKSongW9',24),alignment=tup(2,8),swallow_touches=True)
    for key in ['normal','suspend','press','disabled']:
        btn[key+'_text']=tup('布阵  [B]',False)
        btn[key+'_font_color']=tup(255,242,202,255)
    ph['children'].append(btn)
    n=e.Nodes(T)
    child=deepcopy(u['sub_trigger'][str(PLACE)])
    # Copy the parent's local-array references verbatim, including the player index function.
    clear,reset=child['action'][1:3]
    require(clear['action_type']=='CLEAR_UI_COMP_IMAGE' and reset['action_type']=='SET_VARIABLE','selection')
    chosen=deepcopy(at(child['condition'][0],0))
    require(args(chosen)==args(at(reset,0)),'pick variable scope')
    child['condition']=[]
    def cleanup():return [n.act('CLEAR_UI_COMP_IMAGE',*args(clear)),n.act('SET_VARIABLE',*args(reset))]
    def prep():return [n.cmp(STAGE_ID,'==',I(1)),yes(n,visible(PHASE))]
    unobstructed=[yes(n,visible(k),False) for k in [b.named(ui,'cards3in1')['uid'],b.named(ui,'路线选择3in1')['uid'],EQUIP]]
    toggle=n.branch([yes(n,visible(GRID))],[n.vis(TP,GRID,False)],
        [n.branch([n.cmp(count(TP),'>',I(0))],[n.call(BOARD,TP,B(True))],
         [n.act('DISPLAY_INFO_TO_PLAYER',TP,text('请先招募首位武将'),B(False))])])
    child.update(trigger_id=T,trigger_name='备战：布阵按钮与B键开关',var_data=[{},{},[]],
        event=[n.node('event_type','KEYBOARD_KEY_DOWN_EVENT',lit(200220,48)),
               n.node('event_type','TRIGGER_COMPONENT_EVENT',lit(100067,EVENT))],
        action=[n.branch(prep()+unobstructed,[n.branch([n.exists(chosen)],cleanup()),toggle])])
    u['sub_trigger'][str(T)]=child
    a=reg(u)
    a.insert(a.index(PLACE)+1,T)
    # Never let a dismissed pick timer reopen the board or clear a later selection.
    loop=args(timer(u))
    require(len(loop)==2 and at(loop[0],1,2)['action_type']=='DELETE_TIMER','timer changed')
    loop[:]=[n.branch([*prep(),yes(n,visible(GRID)),n.exists(chosen)],list(loop),
       [n.branch([n.exists(chosen)],cleanup()),n.act('DELETE_TIMER',ex(100181,'CURRENT_EXPIRED_TIMER'))])]

def validate(ui,u,original=None):
    btn=b.named(phase(ui),'布阵入口')
    require(btn['normal_picture']==134221605 and btn['visible'] and btn['normal_text']==tup('布阵  [B]',False),'skin')
    require(sum(x.get('uid')==btn['uid'] for x in walk(ui))==1,'duplicate uid')
    require(btn['event_list'][0]['name']==EVENT and btn['event_list'][0]['type']==30,'button')
    x,y=btn['pos_data']['items'][:2];w,h=btn['size']['items']
    require(x-w/2>=1412 and x+w/2<=1652 and y-h/2>100 and y+h/2<318,'entry bounds')
    c=u['sub_trigger'][str(T)]
    require(reg(u).count(T)==1 and c['p_trigger_id']==u['trigger_id'] and c['call_enabled'] and not c['condition'],'registration')
    require([at(i,0) for i in c['event']]==[lit(200220,48),lit(100067,EVENT)],'key and click')
    top=c['action'][0]
    require(len(args(at(top,0)))==5 and at(top,0,0,0)==STAGE_ID,'preparation guards')
    toggle=at(top,1,1)
    require(at(toggle,1,0,1)==B(False) and at(toggle,1,0,2)==b.ui(GRID),'close')
    require(at(toggle,2,0,1,0,0)['sub_type']==BOARD and at(toggle,2,0,1,0,0,1)==B(True),'reopen')
    require(at(timer(u),0,2,1)['action_type']=='DELETE_TIMER','stop pick timer')
    ids=[x['element_id'] for x in walk(u) if x.get('element_id',0)//1000000==T]
    require(len(ids)==len(set(ids)) and len(ids)>15,'new ids')
    if original:
        small=deepcopy(ui);phase(small)['children'].pop()
        require(small==original[b.HUD],'unrelated UI')
        small=deepcopy(u);del small['sub_trigger'][str(T)];reg(small).remove(T)
        timer(small)['args_list']=args(at(timer(small),0,1))
        require(small==original[b.U1],'unrelated ECA')
    print('Verified button, click + B, registration, phase and modal guards, grid open/close, timer and IDs')

def build():
    src=json.loads((jade.W/'checksums.json').read_bytes())
    r.verify(src)
    before={k:(M/k).read_bytes() for k in FILES}
    old={k:json.loads(v) for k,v in before.items()}
    require(all(encode(k,old[k])==v for k,v in before.items()),'roundtrip')
    require(all(str(T).encode() not in f.read_bytes() for f in (M/'global_trigger').rglob('*.json')),'ID collision')
    docs=deepcopy(old)
    add_entry(docs[b.HUD],docs[b.U1])
    validate(docs[b.HUD],docs[b.U1],old)
    guards=dict(src['guards'])
    guards.update({'maps/map3/'+k:v for k,v in src['after'].items()})
    for k in FILES:guards.pop('maps/map3/'+k,None)
    for k in ['ui/装备三选一.json',b.FN+'刷新备战阶段刷新对阵9宫格单位信息.json']:
        guards['maps/map3/'+k]=sha((M/k).read_bytes())
    return before,{k:encode(k,v) for k,v in docs.items()},guards

if __name__=='__main__':
    if sys.argv[1]=='stage':r.stage(build,W)
    elif sys.argv[1]=='apply':r.apply(sys.argv[2],builder=build,work=W,prefix='ProjectMonster02-formation-entry-')
    elif sys.argv[1]=='verify':
        receipt=json.loads((W/'checksums.json').read_bytes())
        followup=ROOT/'tmp/formation-entry-final/checksums.json'
        if followup.exists():
            final=json.loads(followup.read_bytes())
            if final['before'].get(b.U1)==receipt['after'][b.U1]:
                receipt['after'][b.U1]=final['after'][b.U1]
        r.verify(receipt)
        validate(*(json.loads((M/k).read_bytes()) for k in (b.HUD,b.U1)))
