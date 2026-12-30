"""Restyle only the double-row GameHUD roster using the map's safe-zone assets."""
import json,sys
from copy import deepcopy
import y3_roster_view as view
from y3_roster_rotation import M,PROJECT,ROOT,b,e,r,walk,one,require,tup,sha,uid,encode,PANEL

W=ROOT/'tmp/roster-jade'
SAFE='ui/安全区主界面.json'
PALETTE='tables/安全区界面风格配置表.json'
GREEN=(18,65,52,255)
INK=(35,50,43,255)
BRONZE=(118,76,32,255)
LINE=134226870

def target(ui):return one(x for x in walk(ui) if x.get('uid')==PANEL)
def box(o,x,y,w,h):return e.place(o,x,y,w,h,694,310)
def style(o,size,color):
    o.update(font=tup('HKSongW9',size),alignment=tup(2,8),font_color=tup(*color),
        shadow=False,border=False,gradient=False,label_effect=tup(*([False]*6)),swallow_touches=False)
def line(o,x,y,w,h,rgba):
    box(o,x,y,w,h)
    o.update(image=LINE,cap_insets=tup(0,0,0,0),is_scale9_enable=False,
        color=tup(*rgba),size_adaptive=False,swallow_touches=False)

def restyle(ui,safe):
    panel=target(ui)
    e.place(panel,356,161,694,310,980,600)
    node=lambda key:b.named(panel,key)
    bg=node('背景')
    paper=one(o for o in walk(safe) if o.get('name')=='bg' and o.get('image')==134232249 and o.get('size')==tup(540,660))
    box(bg,347,155,694,310)
    bg.update(image=paper['image'],cap_insets=deepcopy(paper['cap_insets']),
        is_scale9_enable=True,swallow_touches=False,size_adaptive=False)
    # The old ornamental title bar is now a fine line. Keep the original text paths.
    line(node('队伍标题底板'),266,242,456,1,(168,132,70,190))
    def rule(key,*spec):
        o=deepcopy(node('队伍标题底板'))
        o.update(name=key,uid=uid('青玉队伍'+key))
        line(o,*spec)
        panel['children'].insert(1,o)
    rule('队伍分隔',347,136,610,1,(131,124,81,130))
    rule('统计分隔',303,266,1,21,(169,127,64,175))
    style(box(node('标题'),168,266,262,32),19,GREEN)
    style(box(node('操作说明'),405,266,196,32),18,BRONZE)
    style(box(node('空位提示'),392,81,452,36),18,(86,101,88,255))
    for row,y,c in [('上阵',192,GREEN),('待命',81,BRONZE)]:
        line(node(row+'行底'),133,y,2,56,(*c[:3],140))
        style(box(node(row+'行'),85,y,80,36),23,c)
    for j in range(1,11):
        slot=node(str(j))
        box(slot,192+100*((j-1)%5),192 if j<=5 else 81,94,104)
        for k,y,w,h in [('头像',60,64,64),('头像边框',60,74,78),('选中框',59,80,80),
                        ('姓名',10,90,20),('阵亡',60,62,26)]:
            child=b.named(slot,k)
            e.place(child,47,y,w,h,94,104)
            child['swallow_touches']=False
            if k=='姓名':style(child,18,INK)
    green=b.named(b.named(safe,'皮肤6'),'开战入口')
    red=one(o for o in walk(safe) if o.get('normal_picture')==134233071 and o.get('normal_text')==tup('确认挑战',False))
    require(green['normal_picture']==134221605,'lobby primary')
    for key,src,cap in [('上阵',green,(52,24,52,24)),('下阵',red,(26,22,26,22))]:
        button=box(node(key),582,266,146,54)
        # The button owns the state images. ECA updates 上阵.上阵文字 to 换将.
        for state in ('normal','suspend','press','disabled'):
            for prop in ['picture','color']:
                k=state+'_'+prop
                button[k]=deepcopy(src.get(k,tup(255,255,255,255)) if prop=='color' else src[k])
            button[state+'_cap_insets']=tup(*cap) if state!='disabled' or key=='上阵' else src['disabled_cap_insets']
            button[state+'_text']=tup('',False)
        button.update(is_scale9_enable=True,swallow_touches=True,hover_status_added=True,
            pressed_status_added=True,disabled_status_added=True,touch_scale=tup(.97,.97))
        back=b.named(button,key+'底板')
        # Keep the old child UID dormant. The button supplies its own background.
        e.place(back,73,26,86,2,146,54)
        back.update(image=LINE,color=tup(255,255,255,0),cap_insets=tup(0,0,0,0),
                    is_scale9_enable=False,visible=False,swallow_touches=False)
        caption=b.named(button,key+'文字')
        e.place(caption,73,28,114,38,146,54)
        style(caption,26,(255,247,213,255))

def verify_ui(old,new):
    p=target(new)
    restore=deepcopy(new)
    restored=target(restore)
    restored.clear()
    restored.update(target(old))
    require(restore==old,'changed outside roster')
    byid=lambda doc:{x['uid']:x for x in walk(doc) if x.get('uid')}
    original,updated=byid(old),byid(new)
    require(len(updated)==sum(bool(x.get('uid'))for x in walk(new)),'duplicate UID')
    for k,o in original.items():
        for field in ('event_list','name','type','text'):
            require(updated[k].get(field)==o.get(field),'binding '+o['name'])
    for j in range(1,11):
        btn=b.named(p,str(j))
        for child in btn['children']:
            x,y=child['pos_data']['items'][:2]; w,h=child['size']['items']
            require(w/2<=x<=94-w/2 and h/2<=y<=104-h/2,child['name'])
    for key in ('上阵','下阵'):
        btn=b.named(p,key)
        require(btn['size']==tup(146,54) and btn['visible']==False and btn['event_list'][0]['enabled'],key)
        require(all(btn[s+'_picture'] for s in ('normal','press','suspend','disabled')),key+' state')
    for o in p['children']:
        if o['name']=='背景':continue
        x,y=o['pos_data']['items'][:2];w,h=o['size']['items']
        require(x-w/2>=24 and x+w/2<=656 and y-h/2>=24 and y+h/2<=294,o['name'])
    print('HUD checks: original UIDs, events, inner bounds and all non-roster controls intact')

def build():
    source=json.loads((view.W/'checksums.json').read_bytes())
    r.verify(source)
    raw=(M/b.HUD).read_bytes()
    old=json.loads(raw)
    require(encode(b.HUD,old)==raw,'format drift')
    safe=json.loads((M/SAFE).read_bytes())
    data=one(x['data']for x in walk(json.loads((M/PALETTE).read_bytes()))if 'data'in x)
    require([v[1] for v in data[2:] if v[4]=='1']==['青玉璧环'],'theme changed')
    ui=deepcopy(old)
    restyle(ui,safe)
    verify_ui(old,ui)
    guards=dict(source['guards'])
    guards.update({'maps/map3/'+k:v for k,v in source['after'].items() if k!=b.HUD})
    for k in [SAFE,PALETTE]:guards['maps/map3/'+k]=sha((M/k).read_bytes())
    for i in (134232249,134221605,134233071,134226870,134270376):
        k=f'editor_table/editoricon/{i}.json'
        icon=(PROJECT/k).read_bytes()
        require(str(json.loads(icon)['key'])==str(i),k)
        guards[k]=sha(icon)
    return {b.HUD:raw},{b.HUD:encode(b.HUD,ui)},guards

if __name__=='__main__':
    if sys.argv[1]=='stage':r.stage(build,W)
    elif sys.argv[1]=='apply':r.apply(sys.argv[2],builder=build,work=W,prefix='ProjectMonster02-roster-jade-')
    elif sys.argv[1]=='verify':
        r.verify(json.loads((W/'checksums.json').read_bytes()))
        verify_ui(json.loads((view.W/'stage'/b.HUD).read_bytes()),json.loads((M/b.HUD).read_bytes()))
