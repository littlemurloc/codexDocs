"""Run against the staged HUD or the published map with --live."""
from test_inkjade_followup import check,verify_layout,check_followup
import y3_inkjade_followup as followup
from y3_inkjade_details import *

def rect(o):
    x,y=o['pos_data']['items'][:2]
    sx,sy=o.get('scale',tup(1,1))['items']
    w,h=size(o)
    return x-w*sx/2,y-h*sy/2,x+w*sx/2,y+h*sy/2

def geometry(doc):
    hud,wb=doc[H],doc[W]
    host=n(hud,'英雄信息区')
    detail=n(host,'scroll_view_team2')
    assert rect(detail)==(18,22,550,262)
    assert len(detail['children'])==10
    assert rect(detail)[2]<rect(n(host,'英雄队伍头像'))[0]
    chat=n(wb,'chat_box')
    assert rect(detail)[3]+8<rect(chat)[1]-1
    assert not n(n(hud,'main'),'mini_map')['visible']
    for i in range(1,11):
        view=n(detail,'局内单位信息_'+str(i))
        assert rect(view)==rect(n(view,'武将信息底板'))==(0,0,532,240)
        portrait,stats,skills,items,auto=[n(view,k)for k in ('bgFrame','attr_list','skill','equits','自动战斗')]
        assert rect(portrait)[2]<rect(stats)[0]<rect(stats)[2]<rect(skills)[0]
        assert rect(auto)[3]<rect(items)[1]<rect(items)[3]<rect(skills)[1]
        assert rect(n(view,'道具标题'))[2]<rect(items)[0]
        assert rect(n(view,'技能标题'))[1]>rect(skills)[3]
        for j in range(1,4):
            slot=n(skills,'skill_btn_'+str(j))
            up=n(slot,'skill_upgrade_btn')
            assert slot['skill_upgrade_btn']==up['uid'] and skills['children'][j-1] is slot
            assert slot['skill_icon_img']==n(slot,'skill_icon_img')['uid']
            assert n(slot,'skill_icon_img')['event_list'][0]['name']==f'主HUD_{i}_技能悬停_{j}'
            assert rect(up)[1]>75 and rect(skills)[1]+rect(up)[3]*.71<rect(n(view,'技能标题'))[1]
        for j in (1,2):
            slot=n(items,'equip_slot_'+str(j))
            assert items['children'][j-1] is slot and n(slot,'equip_icon_img')['uid']==slot['equip_icon_img']
            assert n(slot,'equip_icon_img')['event_list'][0]['name']==f'主HUD_{i}_装备悬停_{j}'
        callbacks=[ev['name']for o in children(view)for ev in o.get('event_list',[])if ev['enabled'] and ev['name'].startswith('主HUD_')]
        assert len(callbacks)==14 and all(name in click_events for name in callbacks)
    top=n(n(hud,'main'),'time_bg')
    bar=n(top,'player_attr_list')
    assert bar['pos_data']==n(top,'image_25')['pos_data']
    assert size(bar)==[3*103+2*bar['margin'],36] and len(bar['children'])==13
    for i in range(1,14):
        row=n(bar,'player_attr_bg_'+str(i))
        assert not row['open_adapter'] and rect(row)[1::2]==(0,36)
        assert all(n(row,key)['pos_data']['items'][1]==18 for key in ('icon','value'))
    print('10 hero panels, 30 skills, 20 items, 140 event bindings and 13 resource rows checked')

def inventory(doc):
    group=n(doc[H],'卡牌按钮区域')
    legacy=n(group,'卡牌刷新按钮')
    entry=n(group,'装备背包')
    assert not legacy['visible'] and entry['visible'] and rect(entry)==rect(legacy)
    assert rect(entry)[2]<rect(n(group,'卡牌卡池按钮'))[0]
    assert all(entry[k+'_text']['items'][0].strip()=='装备背包' for k in ('normal','suspend','press','disabled'))
    ev=one(entry['event_list'])
    assert ev['type']==30 and ev['enabled'] and ev['name']==OPEN
    assert not n(entry,'入口图标')['swallow_touches']
    assert sum(a['name']==OPEN for o in children(doc[H])for a in o.get('event_list',[]))==1
    inv=n(doc[EQ],'equipment_inventory')
    offers=n(doc[EQ],'equipment_offers')
    bg=n(inv,'equipment_inventory_bg')
    left,bottom,right,top=rect(bg)
    assert left+910>465 and right+910<1856-290
    assert top+490<rect(n(doc[W],'单位选择信息展示'))[1]
    assert bottom+490>140 and n(inv,'equipment_inventory_blocker')['swallow_touches']
    bag=doc[BAG]
    assert bag['enabled'] and at(one(bag['event']),0,0)==at(one(doc[q.CLICK]['event']),0,0)==1866239406
    opening,back,close=[bag['sub_trigger'][str(k)]for k in (2099974006,2099974007,2099974008)]
    for t in (opening,back,close):
        assert t['call_enabled'] and t['valid'] and t['trigger_id'] in bag['action']
        assert t['p_trigger_id']==bag['trigger_id']
    assert [at(ev,0,0,0)for ev in opening['event']if ev['enable']]==['equipmentInventoryOpen_0',OPEN]
    def clean(o):
        c=cp(o)
        for i in q.walk(c):i.pop('element_id',None)
        return c
    guard=one(opening['action'])
    orig=at(doc[FKEY]['action'][0],2,0)
    assert clean(at(guard,0))==clean(at(orig,0)) and '首将招募_已入队' in str(at(guard,0))
    assert at(guard,1,0)['action_type']=='DISPLAY_INFO_TO_PLAYER'
    body=args(at(guard,2))
    def shows(items):
        return [(at(i,2,0),at(i,1,0)) for i in items if i['action_type']=='SET_UI_COMP_VISIBLE']
    assert shows(body)==[(offers['uid'],False),(inv['uid'],True)]
    assert shows(close['action'])==[(inv['uid'],False)]
    assert len(body)==18 and {i['action_type']for i in body}=={'SET_UI_COMP_VISIBLE','SET_UI_COMP_TEXT','SET_UI_COMP_ENABLE','SET_ENTITY_KV','CALL_TRIGGER_FUNC'}
    assert [at(i,0)['sub_type'] for i in body if i['action_type']=='CALL_TRIGGER_FUNC']==['8e0bcf12124d5eaab71bc54b1b497669']
    assert clean(back['action'])==clean(args(at(orig,2)))
    assert at(back['action'][2],0,0,0,1,0)=='装备报价ID_1' and at(back['action'][2],0,0,2,0)==0
    print('Inventory entry, click registration, recruit gate, inventory-only refresh, close and quote reuse passed')

if __name__=='__main__':
    keys=set(FILES)|set(followup.PATCH)|set(PATCH)|{FKEY}
    doc={k:json.loads(((WORK3/'stage' if k in PATCH and '--live' not in sys.argv else M)/k).read_bytes()) for k in keys}
    click_events={at(ev,0,0,0) for t in doc[q.CLICK]['sub_trigger'].values()for ev in t['event']if ev['enable']}
    check(doc)
    verify_layout(doc)
    check_followup(doc)
    geometry(doc)
    inventory(doc)
