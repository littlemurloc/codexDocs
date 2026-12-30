"""Stage the separated roster HUD and its event bindings, against the confirmed map."""
from copy import deepcopy
import re,sys,json
import y3_roster_rotation as q
import y3_roster_hotfix as prev
from y3_roster_rotation import (M,b,r,e,P,TP,NONE,one,at,args,walk,require,uid,tup,ex,lit,
    I,B,text,ref,unit,integer,tag,same,yes,kv,group,logic,live,sha)
W=q.ROOT/'tmp/roster-view'
ID=2101302300
DETAIL=b.FN+'返回主HUD详情对应英雄.json'
BOARD=b.FN+'刷新备战阶段刷新对阵9宫格单位信息.json'
SWAP=q.DO+q.SWAP+'.json'
FILES={b.HUD,q.HUD,q.CLICK,DETAIL,SWAP,BOARD}
VIEW='主HUD_待命预览'
ACTIVE='主HUD_选中英雄'
ENTER='主HUD_备战上阵'
def path(s):return e.path(P,q.PANEL,s)
def math(a,op,z):return ex(100002,'MATH_OPERATION',a,lit(100016,op),z)
def label(n,s,value):return n.act('SET_UI_COMP_TEXT',P,path(s),text(value) if isinstance(value,str) else value)
def name(u):return ex(100003,'GET_UNIT_NAME',u)
def member(n,u,p=P):return n.cond('UNIT_IN_GROUP',u,group(p))
def mainui(doc):
    host=b.named(doc,'英雄信息区')
    panel=b.named(host,'英雄队伍头像')
    # Extend the container to the left. Keep the detail scroll at world x=1190.
    e.place(host,845,0,980,600);host['anchor']=tup(.5,0)
    scroll=b.named(host,'scroll_view_team2')
    scroll['pos_data']=tup(835,0,835/980*100,0,0,0)
    e.place(panel,349,157,680,302,980,600)
    def pos(o,x,y,w,h):return e.place(o,x,y,w,h,680,302)
    def node(s):return b.named(panel,s)
    bg=node('背景')
    pos(bg,340,151,680,302)
    band=node('队伍标题底板')
    pos(band,340,265,614,38)
    title=node('标题')
    pos(title,201,265,276,31)
    title.update(font=tup('HKSongW9',18),alignment=tup(2,8),text=tup('英雄队伍',False))
    def add(template,k,x,y,w,h,s=None,fontsize=18):
        item=pos(deepcopy(template),x,y,w,h)
        item.update(uid=uid('双排'+k),name=k,swallow_touches=False)
        if s is not None:
            item.update(text=tup(s,False),font=tup('HKSongW9',fontsize),alignment=tup(2,8))
        panel['children'].append(item)
        return item
    add(title,'操作说明',430,265,214,30,'',17).update(font_color=tup(255,230,161,255))
    for key,y in [('上阵',192),('待命',81)]:
        add(band,key+'行底',89,y,100,34)
        add(title,key+'行',89,y,90,30,key,19).update(font_color=tup(255,225,154,255) if key=='上阵' else tup(193,218,212,255))
    add(title,'空位提示',392,81,452,36,'暂无待命武将',17).update(visible=False,font_color=tup(180,171,151,255))
    for j in range(10):
        btn=node(str(j+1))
        pos(btn,192+100*(j%5),192 if j<5 else 81,94,104)
        btn['children']=[o for o in btn['children'] if o['name'] not in ('待命','待命底板')]
        for k,y,w,h in [('头像',63,64,64),('头像边框',63,74,78),('选中框',63,80,82),('姓名',11,94,22),('阵亡',63,64,28)]:
            o=b.named(btn,k)
            e.place(o,47,y,w,h,94,104)
            if k in ('姓名','阵亡'):o['font']=tup('HKSongW9',18)
    out=node('下阵')
    pos(out,583,265,94,34)
    e.place(node('下阵底板'),47,17,94,34,94,34)
    e.place(node('下阵文字'),47,17,90,32,94,34)
    node('下阵文字')['font']=tup('HKSongW9',18)
    inc=deepcopy(out)
    inc.update(name='上阵',uid=uid(ENTER))
    inc['event_list'][0]['name']=ENTER
    for o in inc['children']:
        o['name']=o['name'].replace('下阵','上阵')
        o['uid']=uid('双排'+o['name'])
        if o['type']==3:o.update(text=tup('上阵',False),font_color=tup(174,245,211,255))
    panel['children'].append(inc)

def paint(t):
    n=e.Nodes(ID)
    first,second,third=t['action']
    head=args(at(first,1))
    scan=at(head[9],1,2,1,0)
    cur=unit('当前英雄');selected=unit('选中英雄');want=unit('请求英雄')
    preview=e.declare(t,'UNIT_ENTITY','待命预览')
    requested=e.declare(t,'UNIT_ENTITY','预览目标')
    detail=e.declare(t,'UI_COMP','待命详情')
    force=ref('BOOLEAN','强制重绘')
    # The existing selection stays an active captain, even while viewing a reserve.
    args(at(scan,2)).append(n.branch([tag(n,cur),same(n,cur,requested),q.own(n,cur),
        n.exists(ref('UI_COMP','当前详情'))],[n.set(preview,cur),n.set(detail,ref('UI_COMP','当前详情'))]))
    head[9:9]=[n.set(preview,NONE),n.set(requested,NONE),
        n.branch([n.exists(want)],[n.set(requested,want)],[
            n.branch([n.cond('HAS_KV_ANY',P,text(VIEW))],[n.set(requested,kv(P,VIEW))])])]
    active=e.declare(t,'UNIT_ENTITY','上阵目标')
    head.extend([n.set(active,selected),
        n.branch([n.exists(preview)],[n.set(selected,preview),n.set(ref('UI_COMP','选中详情'),detail)]),
        n.branch([n.cond('HAS_KV_ANY',P,text(VIEW))],[
            n.branch([n.cmp(kv(P,VIEW),'!=',preview,'UNIT_COMPARE')],[n.put(P,VIEW,preview)])],
            [n.branch([n.exists(preview)],[n.put(P,VIEW,preview)])])])
    seq=args(at(second,1))
    render=args(at(seq[3],1,2,1,0,1,0,1,0,1,0,1))
    args(at(render[10],0))[:]=[same(n,cur,selected)]
    tint=at(render[9],1,0)
    args(at(tint,0))[:]=[at(tint,0,0,0,0)]
    args(at(render[9],1)).pop()
    last=integer('当前出战人数');qty=integer('有效数量');idx=integer('本次绘制位置')
    bench=e.declare(t,'INTEGER','待命人数')
    slot=ref('UI_COMP','当前头像')
    def place(row,amount,y):
        # Normally 5 spacious columns. Only the overflowing row shrinks.
        def layout(step,scale):
            x=math(I(192),'+',math(math(row,'-',I(1)),'*',I(step)))
            return [n.act('SET_UI_COMP_POSITION_NO_TRANS',P,slot,ex(100000,'I2F',x),b.f(float(y))),
                    n.act('SET_UI_COMP_SCALE',P,slot,b.f(scale),b.f(scale))]
        actions=layout(55,0.57)
        for limit,step,scale in [(8,62,.64),(7,71,.73),(6,83,.86),(5,100,1.0)]:
            actions=[n.branch([n.cmp(amount,'<=',I(limit))],layout(step,scale),actions)]
        return actions
    args(at(render[5],1)).append(n.branch([tag(n,cur)],
        place(math(idx,'-',last),bench,81),place(idx,last,192)))
    # Count once before positioning. Portrait slots and sound bindings stay contiguous.
    seq.insert(3,n.set(bench,math(q.size(q.roster()),'-',last)))
    footer=seq[-1]
    guard=args(at(footer,0))
    oldtext=at(footer,1,0,1,0,2)
    visible=lambda s:ex(100001,'GET_UI_COMP_VISIBLE',P,path(s))
    def visible_set(s,v):return n.vis(P,path(s),v)
    def reserve_button(s,description):
        return [label(n,'上阵.上阵文字',s),label(n,'操作说明',description)]
    change=n.branch([n.exists(preview)],[
        visible_set('下阵',False),visible_set('上阵',True),
        n.branch([yes(n,q.full())],
            reserve_button('换将',e.join(name(preview),e.join(' 换下 ',name(active)))),
            reserve_button('上阵',e.join(name(preview),' 补入空位')))],
        [visible_set('上阵',False),visible_set('下阵',True),label(n,'操作说明',e.join('已选  ',name(active)))])
    repaint=logic(n,'OR',yes(n,force),n.exists(want),logic(n,'AND',yes(n,visible('上阵'),False),yes(n,visible('下阵'),False)))
    seq[-1]=n.branch(guard,[n.branch([repaint],[
        label(n,'标题',oldtext),change,
        n.branch([n.cmp(bench,'==',I(0))],[visible_set('空位提示',True)],[visible_set('空位提示',False)])])],
        [n.branch([logic(n,'OR',yes(n,visible('上阵')),yes(n,visible('下阵')))],[
          label(n,'标题','英雄队伍'),label(n,'操作说明',''),visible_set('下阵',False),
          visible_set('上阵',False),visible_set('空位提示',False)])])
    # Keep the original tooltip invalidation on preview changes.
    args(at(head[14],0))[:]=[logic(n,'OR',at(head[14],0,0),n.exists(want))]

def handlers(t,detail,swap):
    n=e.Nodes(ID+1)
    children=t['sub_trigger']
    click=children['2099947403']
    click['trigger_name']='头像列表：预览详情，在场武将仅定位镜头'
    branch=at(click['action'][0],1,1,1,1,1)
    req=unit('请求英雄')
    camera=at(branch,0,2,1,1,0,1,2)
    require(camera['action_type']=='NEW_CAMERA_LINEAR_MOVE_TIME','camera')
    args(branch)[:]=[n.call(q.REFRESH,TP,req,B(False)),
        n.branch([member(n,req,TP),q.own(n,req,TP)],[camera])]
    large=children['2099947404']
    large['trigger_name']='详情头像：只定位在场武将，不进入布阵'
    seq=args(at(large['action'][1],1))
    hero=unit('事件英雄')
    seq[:]=[n.branch([member(n,hero,TP)],[seq[4]])]
    # Bench equipment and ability hover read the same detail mapping as active units.
    test=at(detail['action'][1],1,0,1,0,1,1,1,0,0)
    args(test)[:]=[logic(n,'OR',at(test,0),tag(n,unit('记录英雄')))]
    # A reserve's toggle is remembered, but its skill card stays locked until deployment.
    write=at(children['2099947405']['action'][1],1,0,2,1,1,0,1)
    old=at(write,0)
    require(old['action_type']=='SET_TABLE_VALUE_ND','ability lock')
    args(write)[:]=[n.branch([tag(n,hero)],[n.act('SET_TABLE_VALUE_ND',*args(old)[:3],B(True))],[old])]
    out=children[str(q.BASE+14)]
    inc=deepcopy(out)
    inc.update(trigger_name='备战：确认上阵或换将',trigger_id=ID+2,
        event=[n.node('event_type','TRIGGER_COMPONENT_EVENT',ex(100067,'STR_TO_UI_EVENT',text(ENTER)))])
    def valid(k):return [*live(n),n.cmp(q.STAGE_ID,'==',I(1)),
        n.cmp(ex(100070,'GET_UI_COMP_FROM_EVENT'),'==',e.path(TP,q.PANEL,k),'ANY_COMPARE'),
        yes(n,ex(100001,'GET_UI_COMP_VISIBLE',TP,e.path(TP,q.PANEL,k)))]
    out['action']=[n.branch(valid('下阵'),[n.call(q.SWAP,TP,NONE,B(True))])]
    u=e.declare(inc,'UNIT_ENTITY','即将上阵')
    inc['action']=[n.branch([*valid('上阵'),n.cond('HAS_KV_ANY',TP,text(VIEW))],[
        n.set(u,kv(TP,VIEW)),n.branch([n.exists(u)],[n.branch([tag(n,u),q.own(n,u,TP)],
            [n.call(q.SWAP,TP,u,B(False))])])])]
    children[str(ID+2)]=inc
    t['action'].append(ID+2)
    # Clear any active drag before moving a unit. Never re-enter SELECT_UNIT_EVENT on success.
    success=at(swap['action'][0],1,2,1,0,1,1,1,0,1)
    enter=args(at(success,4,2))
    require(enter[1]['action_type']=='SELECT_UNIT','deploy selection')
    del enter[1]
    args(success).insert(0,n.put(P,VIEW,NONE))

def rebind(t):
    n=e.Nodes(ID+3)
    for side in (1,2):
        actions=args(at(t['action'][0],2,1,side,0,3))
        old,new=actions[2:4]
        require(old['action_type']=='DEL_UI_COMP_EVENT' and new['action_type']=='CREATE_UI_COMP_EVENT_EX_EX','grid')
        # Changing mode already removes the opposite binding. Also remove a stale
        # identical name when the formation is reopened/refreshed in the same mode.
        remove=n.act('DEL_UI_COMP_EVENT',*args(old),op_arg=[at(new,2)],op_arg_enable=[True])
        actions.insert(3,remove)

def build():
    src=json.loads((prev.WORK/'checksums.json').read_bytes())
    r.verify(src)
    before={k:(M/k).read_bytes() for k in FILES}
    docs={k:json.loads(v) for k,v in before.items()}
    for k,d in docs.items():require(q.encode(k,d)==before[k],k)
    mainui(docs[b.HUD])
    paint(docs[q.HUD])
    handlers(docs[q.CLICK],docs[DETAIL],docs[SWAP])
    rebind(docs[BOARD])
    keys=[x['uid']for x in walk(docs[b.HUD])if x.get('uid')]
    require(len(keys)==len(set(keys)),'UI ID')
    ids=[x['element_id']for d in docs.values()for x in walk(d)if ID<=x.get('element_id',0)//1000000<ID+4]
    require(len(ids)>30 and len(ids)==len(set(ids)),'ECA IDs')
    for p in (M/'global_trigger').rglob('*.json'):
        require(not re.search(rb'"(?:trigger_id|element_id)"\s*:\s*210130230[0-3]',p.read_bytes()),str(p))
    guards=dict(src['guards'])
    guards.update({'maps/map3/'+k:v for k,v in src['after'].items()})
    for k in FILES:guards.pop('maps/map3/'+k,None)
    return before,{k:q.encode(k,d) for k,d in docs.items()},guards

if __name__=='__main__':
    if sys.argv[1]=='stage':r.stage(build,W)
    elif sys.argv[1]=='apply':r.apply(sys.argv[2],builder=build,work=W,prefix='ProjectMonster02-roster-view-')
    elif sys.argv[1]=='verify':r.verify(json.loads((W/'checksums.json').read_bytes()))
