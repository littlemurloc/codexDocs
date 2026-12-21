"""Add a native, one-shot vault reveal to the already installed jade board."""
import copy, math, random, sys
import y3_military_vault as v
import y3_vault_jade_v2 as jade
from y3_military_vault import (uid,tup,load,walk,require,lit,I,field,vis,iff,eq,kv)
ANIM=uid('雪营开箱浮金')
REG=v.M/'uianim.json'
RESULT=v.FD/'军藏_展示结果.json'
DEST=v.WORK/'reveal-fx'
# Existing Y3 sequence resources in editor_table/editorsequence.
GRADES=(134258838,134237848,134238845,134253917,134222391)
FPS=30
END=60

def build():
    if list((v.P/'lock').glob('*.lock')) and '--install' in sys.argv:raise RuntimeError('编辑器已开启')
    manifest=load(jade.DEST/'manifest.json')
    for path in (RESULT,v.UI):
        require(v.sha(path.read_bytes())==manifest[path.relative_to(v.P).as_posix()][1],path)
    ui=load(v.UI);reg=load(REG);doc=load(RESULT)
    require(ANIM not in reg and ANIM not in ui['anim_data'],'重复注册')
    board,=[x for x in walk(ui)if x.get('uid')==uid('演出层')]
    old=board['children']
    require([x['name']for x in old]==['演出层拦截','演出层暗幕','演出场景','收暗','箱光','亮相','跳过'],'演出层已变更')
    controls=board['children']=old[:4]
    old[3]['color']=[7,13,22,181]
    sequence={};tracks=[]
    def track(key,scale=None,turn=None,alpha=None,pos=None,show=None):
        channels=[]
        for kind,keys in [(1,pos),(2,scale),(3,turn),(4,alpha),(5,show)]:
            if keys is None:continue
            require(0 in keys and max(keys)<=END,key)
            def value(x):
                if kind==1:return tup(x[0]*100/1920,x[1]*100/1080,*x)
                if kind==2:return tup(x,x)
                return x
            channels.append(dict(tp=kind,dt={str(frame):dict(val=value(val))for frame,val in keys.items()}))
        tracks.append(dict(name=uid(key),enabled=True,dt=channels))
    def sprite(key,fx,x,y,w,h,dt,**keys):
        require(load(v.P/'editor_table/editorsequence'/f'{fx}.json')['key']==fx,fx)
        b=v.s.node(key,38,key,x,y,w,h,fx_id=fx,space=dt,visible=True)
        b['uid']=uid(key);controls.append(b);sequence[key]=dt
        track(key,**keys)
    track('演出场景',scale={0:1.01,10:1.075,16:1.16,23:1.1,60:1.06})
    track('收暗',alpha={0:.21,11:.76,16:.39,23:.94,60:.99})
    # Two warm columns rise from the mouth and drift apart. No looping player effects.
    for side in (-1,1):
        sprite('余烬'+str(side),134274247,960+side*337,505,340,680,.056,
            alpha={0:0,9:.20,16:.85,36:.6,56:0},
            pos={0:(960+side*120,350),18:(960+side*280,463),56:(960+side*400,610)})
    sprite('虎口聚光',134230555,960,605,560,560,.030,
        scale={0:1.32,8:.83,12:.35,17:1.68},turn={0:0,17:97},
        alpha={0:0,6:.87,12:1,17:0},pos={0:(960,614),12:(960,596),17:(960,540)})
    # One selected rarity channel; combine with a separate burst, rays and sparks.
    sprite('品阶光轮',GRADES[0],960,540,880,880,.032,
        scale={0:.33,11:.38,20:1.1,27:.95,51:1.1,60:1.14},
        turn={0:-22,24:3,60:31},alpha={0:0,10:0,16:.94,31:.83,48:.66,60:0})
    sprite('浮金绽放',134227555,960,540,848,848,.029,
        scale={0:.16,11:.26,18:1.15,31:1.28,46:1.42},
        alpha={0:0,8:.08,13:.98,19:.8,26:.34,44:0},turn={0:0,44:42})
    sprite('金焰轮',134232558,960,540,970,970,.062,
        scale={0:.13,13:.37,22:1.04,40:1.21,53:1.29},
        alpha={0:0,11:0,17:.91,29:.68,49:0},turn={0:0,49:-79})
    sprite('云隙辉光',134243619,960,540,1060,1010,.111,
        alpha={0:0,10:0,15:.86,23:.44,45:.26,55:0},
        scale={0:.18,10:.22,17:1.02,27:.89,54:1.16},turn={0:-32,23:-9,56:11})
    sprite('逸散金砂',134281516,960,540,1380,1050,.032,
        scale={0:.12,10:.46,22:1.12,52:1.3},alpha={0:0,11:0,19:1,42:.87,56:0})
    # Short warm lens streak: individual bands taper outwards, no screen-wide whiteout.
    for i,(w,h,c) in enumerate(((1140,19,(246,132,26,62)),(914,8,(255,190,66,131)),(652,3,(255,253,201,245)))):
        k='箱口流金'+str(i)
        b=v.s.node(k,4,k,960,595,w,h,image=134226870,color=list(c))
        b['uid']=uid(k);controls.append(b)
        track(k,alpha={0:0,9:0,13:1,16:.69,21:0},scale={0:.06,9:.1,14:1,21:1.38})
    rng=random.Random(783)
    for i in range(24):
        key='金屑'+str(i+1)
        a=math.tau*(i+rng.uniform(-.44,.44))/24
        dx,dy=math.cos(a),math.sin(a)
        t=rng.randint(11,16);last=rng.randint(39,57)
        def point(rad,fall=0):return (round(960+rad*dx*1.37),round(548+rad*dy-fall))
        radius=rng.randrange(327,488);w=rng.randint(3,7)
        b=v.s.node(key,4,key,960,548,w,w*2,image=134226870,color=[255,rng.randint(182,240),114,240])
        b['uid']=uid(key);controls.append(b)
        track(key,pos={0:point(18),t:point(98),t+7:point(radius*.82),last:point(radius,73)},
              turn={0:i*17,last:i*17+175},scale={0:.2,t:.45,t+6:1,last:.19},
              alpha={0:0,t:0,t+4:.98,t+12:.67,last:0})
    # Art and plaque remain readable for the entire hold. Gilt edge sits over the art only.
    prize=old[5];prize['visible']=True
    controls.append(prize)
    beat={0:.25,14:.29,21:1.09,25:.98,29:1,52:1,60:1.015}
    path={0:(960,475),14:(960,474),21:(960,557),26:(960,540),52:(960,545),60:(960,551)}
    track('亮相',scale=beat,pos=path,alpha={0:0,14:0,19:1,53:1,60:.70},show={0:False,14:True})
    sprite('金边游光',134219046,960,540,620,620,.121,scale=beat,pos=path,
        alpha={0:0,19:0,23:.97,39:.87,56:0})
    controls.append(old[6])
    animation=dict(anim_name='军藏宝库_开箱浮金',dt=tracks,event_data={},f_rt=FPS,group=ui['uid'],
                   lp=False,max_frame=END,play_mode=0)
    ui['anim_data'][ANIM]=animation;ui['ui_anims'].append(ANIM);reg[ANIM]=copy.deepcopy(animation)
    nodes=[x['uid']for x in walk(board) if 'uid'in x]
    require(all(nodes.count(t['name'])==1 for t in tracks),'动画目标不唯一')
    v.n=v.Nodes(doc['trigger_id']);v.p=v.ref('PLAYER','执行玩家')
    acts=doc['action']
    require(len(acts)==25 and acts[18]['args_list'][2]==field('箱光') and acts[24]['action_type']=='RUN_ONCE_TIMER_NO_SAVE','展示函数已变化')
    end=acts[-1];end['args_list'][0]=lit(100000,END/FPS+.03)
    # Keep the payout, result setup, guard and end callback intact. The animation never changes a modal state.
    def play(k,interval):
        return v.n.act('PLAY_UI_COMP_SEQUENCE',v.p,field(k),op_arg=[v.boolean(False),lit(100000,interval),None,None],
                      op_arg_enable=[True,True,False,False])
    def tier(i):
        fx=GRADES[i-1]
        require(load(v.P/'editor_table/editorsequence'/f'{fx}.json')['key']==fx,fx)
        return [v.n.act('SET_UI_COMP_SEQUENCE',v.p,field('品阶光轮'),lit(100295,fx)),
                play('品阶光轮',.107 if i==1 else .032),vis('金焰轮',i==5)]
    doc['action']=acts[:18]+[acts[20],*v.bykey(kv('最高档'),[(i,tier(i))for i in range(1,6)]),
        *[play(k,dt)for k,dt in sequence.items() if k not in ('品阶光轮','金焰轮')],
        iff(eq(kv('最高档'),5),[play('金焰轮',sequence['金焰轮'])]),
        v.n.act('PLAY_UI_COMP_ANIM_NEW',v.p,lit(100239,ANIM),
           op_arg=[I(0),I(END),lit(100000,1.),lit(100340,0)],op_arg_enable=[True]*4),end]
    v.renumber(doc,v.Nodes(doc['trigger_id']))
    require(all(x['args_list'][0] in nodes for x in walk(doc['action'][18:-1]) if x.get('arg_type')==100070),'跨层控制')
    print('tracks',len(tracks),'sequences',len(sequence),'frames',END)
    return {v.UI:ui,REG:reg,RESULT:doc}

if __name__=='__main__':jade.publish('--install' in sys.argv,build,DEST)
