"""Move the ten bound detail views and expose the existing inventory in map3."""
from y3_inkjade_hud import *
from y3_inkjade_followup import pin_right

WORK3=ROOT/'tmp/ink-details'
BAG=b.TR+'UI/装备行囊_动态交互.json'
FKEY=b.TR+'UI/装备补给_F键打开.json'
PATCH=(H,W,EQ,BAG)
OPEN='战斗HUD_装备背包_0'

def details(h,w):
    host=n(h,'英雄信息区')
    panel=place(host,'scroll_view_team2',284,142,532,240)
    assert len(panel['children'])==10
    # All ten views retain their own native slot references and existing events.
    for d in panel['children']:
        place(panel,d,266,120,532,240)
        place(d,'武将信息底板',266,120,532,240)
        frame=place(d,'bgFrame',80,120,126,206)
        place(frame,'bg',63,90,128,230)
        place(d,'sequence_animation_select',80,120,124,200)
        attr=place(d,'attr_list',239,120,182,208)
        place(attr,'name',57,187,110,32)['font']=tup('HKSongW9',21)
        for i,key in enumerate(('attack','defence','attack_speed','move_speed')):
            row=place(attr,key,91,106-i*27,178,25)
            place(row,'attr_icon',12,12.5,17,17)
            place(row,'label_24',49,12.5,50,24)
            place(row,'attr_value',127,12.5,96,24)
        hp=place(d,'main_hp_bar',239,173,174,21)
        place(hp,'hp_value',68,10.5,136,21)
        place(hp,'hp_recover',154,10.5,39,19)
        xp=place(d,'exp',239,156,174,6)
        place(xp,'等级',143,50,60,28)
        mp=place(d,'main_mp_bar',239,145,174,9)
        place(mp,'mp_value',68,5,136,14)
        place(mp,'mp_recover',154,5,39,14)
        # Keep the upgrade hit targets outside both the stat rows and skill icons.
        place(d,'技能标题',425,209,96,24)
        skills=place(d,'skill',425,144,250,75)
        skills['scale']=tup(.71,.71)
        for i,slot in enumerate(skills['children']):
            place(skills,slot,45+80*i,37.5,75,75)
            place(slot,'skill_upgrade_btn',37.5,93,66,28)
        place(d,'道具标题',362,79,48,26)
        place(d,'equits',447,79,136,60)['scale']=tup(.86,.86)
        toggle=place(d,'自动战斗',398,32,30,30)
        place(toggle,'title',58,15,46,26)
    # The separate world selection popup shares neither the model nor its visibility.
    pin_right(w,'单位选择信息展示',1694,869,416,188)

def hud_controls(h):
    t=n(n(h,'main'),'time_bg')
    bar=place(t,'player_attr_list',243,140,329,36)
    assert len(bar['children'])==13 and bar['margin']==10
    for item in bar['children']:
        # The native list packs visible entries horizontally after resource filtering.
        idx=int(item['name'].split('_')[-1])-1
        place(bar,item,51.5+113*(idx%3),18,103,36)
        place(item,'icon',18,18,30,30)
        place(item,'value',67,18,72,30)
    g=n(h,'卡牌按钮区域')
    old=n(g,'卡牌刷新按钮')
    assert old.get('visible',True) and '刷新军略' in old['normal_text']['items'][0]
    entry=button(cp(old),'ink','     装备背包',20)
    old['visible']=False
    entry.update(name='装备背包',visible=True)
    for obj in children(entry):
        obj['uid']=str(uuid.uuid5(uuid.NAMESPACE_URL,'map3/inkjade/inventory/'+obj['uid']))
    one(entry['event_list'])['name']=OPEN
    source=n(n(n(h,'战斗三选一快捷入口'),'装备补给'),'装备补给图标')
    img(place(entry,'入口图标',36,27,34,34),source['image'])
    g['children'].append(entry)

def connect(bag,f):
    start,back=(bag['sub_trigger'][str(k)] for k in (2099974006,2099974007))
    event=cp(one(start['event']))
    assert at(event,0,0,0)=='equipmentInventoryOpen_0'
    args(at(event,0,0))[0]=OPEN
    start['event'].append(event)
    guard=cp(at(f['action'][0],2,0))
    quote=args(at(guard,2))[2]
    assert '装备报价ID_1' in str(quote) and '首将招募_已入队' in str(guard)
    args(at(guard,1,0,1))[0]='请先选择首位武将，再打开装备背包。'
    args(at(guard,2)).clear()
    serial=iter(range(2101307101000001,2101307101000100))
    for obj in q.walk([event,guard,quote]):
        if 'element_id' in obj:obj['element_id']=next(serial)
    args(at(guard,2)).extend(start['action'])
    start['action']=[guard]
    # A player can now enter without visiting the shop. Only Back may obtain a first quote.
    back['action'].insert(-1,quote)
    elements=[o['element_id'] for o in q.walk(bag) if 'element_id'in o]
    assert len(elements)==len(set(elements))

def build_details():
    guards={'header.project':r.sha((PROJECT/'header.project').read_bytes())}
    imports(guards)
    for k in ('ui/prefab/装备英雄行.json','ui/prefab/装备库存行.json',FKEY,q.CLICK,q.HUD,b.U1,U,b.TR+'UI/初始化更新事件.json',
              b.FN+'刷新装备行囊清单.json',b.FN+'购买装备_按物编ID.json',
              b.FN+'抽取装备三张报价.json',b.FN+'刷新装备三张报价.json'):
        guards['maps/map3/'+k]=r.sha((M/k).read_bytes())
    before={k:(M/k).read_bytes() for k in PATCH}
    old={k:json.loads(v) for k,v in before.items()}
    for k in before:assert encode(k,old[k])==before[k],k
    doc=cp(old)
    details(doc[H],doc[W])
    hud_controls(doc[H])
    # Move only the content within its existing 100x100 host, not the full-screen blocker.
    inv=n(doc[EQ],'equipment_inventory')
    assert 'size' not in inv and inv['pos_data']['items'][:2]==[960,540]
    sheet=n(inv,'equipment_inventory_bg')
    assert sheet['pos_data']['items'][:2]==[50,50]
    place(dict(size=tup(100,100)),sheet,108,-26,1400,790)['scale']=tup(.77,.77)
    connect(doc[BAG],json.loads((M/FKEY).read_bytes()))
    for k in (H,W,EQ):
        nodes={v['uid']:v for v in children(doc[k])}
        assert len(nodes)==len(list(children(doc[k])))
        for o in children(old[k]):
            for name in ('event_list','type','name'):
                assert o.get(name)==nodes[o['uid']].get(name)
    assert n(doc[W],'chat_box')==n(old[W],'chat_box')
    assert n(n(doc[H],'英雄信息区'),'英雄队伍头像')==n(n(old[H],'英雄信息区'),'英雄队伍头像')
    return before,{k:encode(k,v) for k,v in doc.items()},guards

if __name__=='__main__':
    assert __debug__
    if sys.argv[1]=='stage':r.stage(build_details,WORK3)
    elif sys.argv[1]=='apply':r.apply(sys.argv[2],builder=build_details,work=WORK3,prefix='ProjectMonster02-InkJade-details-')
    elif sys.argv[1]=='verify':
        receipt = WORK3/'checksums.json'
        if not receipt.exists():
            receipt = ROOT/'deliverables/InkJade-details-checksums.json'
        r.verify(json.loads(receipt.read_bytes()))
