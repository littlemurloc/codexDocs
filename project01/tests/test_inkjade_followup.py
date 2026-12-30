"""HUD follow-up checks, using the staged UI with unchanged map3 triggers."""
from test_inkjade_hud import check
from y3_inkjade_followup import *

def verify_layout(doc):
    hud,wb=doc[H],doc[W]
    phase=n(n(hud,'阶段UI'),'阶段_1')
    cards=n(hud,'scroll_view_skill')
    assert cards['bg_image']==999 and cards['bg_color']['items'][-1]==0
    assert cards['children']==[]
    def edge(parent,key,width):
        v=n(parent,key)
        assert v['open_adapter'] and v['adapter_option'][:4]==[False,False,False,True]
        right=width-v['adapter_option'][-1]
        left=right-size(v)[0]
        assert right<=width-16 and left>=0
        return left,right
    for width in [1856,1536*1080/890,1920,2048,2560]:
        buttons=edge(hud,'战斗三选一快捷入口',width)
        assert edge(hud,'卡牌按钮区域',width)==buttons
        assert buttons[0]>max(960+size(cards)[0]/2,960+764/2)+8
        a=edge(phase,'布阵入口',width)
        bpair=edge(phase,'阶段确认按钮',width)
        assert 1342<a[0]<a[1]<bpair[0]<bpair[1]
        assert edge(wb,'战斗阶段队伍信息',width)[0]>width-300
        info=n(wb,'单位选择信息展示')
        if any(c['name']=='装备背包' for c in n(hud,'卡牌按钮区域')['children']):
            assert edge(wb,'单位选择信息展示',width)[0]>=width-434
            assert info['pos_data']['items'][1]-size(info)[1]/2>=775
            assert info['pos_data']['items'][1]+size(info)[1]/2<990
        else:
            assert info['adapter_option'][:4]==[False,True,True,False]
            assert info['pos_data']['items'][1]+size(info)[1]/2<214
        for item in n(n(hud,'main'),'time_bg')['children']:
            if item['name'] in ('菜单底板','exit_btn','setting_btn','暂停/恢复按钮'):
                x=item['pos_data']['items'][0]
                assert 1445<=x-size(item)[0]/2 and x+size(item)[0]/2<=width-15
    print('Right edges, panel spacing and empty card background passed')

def check_followup(doc):
    h,w=doc[H],doc[W]
    assert not n(n(h,'main'),'mini_map')['visible']
    team=n(w,'战斗阶段队伍信息')
    assert size(team)==[272,320]
    grid=n(n(team,'队伍信息展示'),'grid_view')
    assert size(doc[TEAM]['data'])==grid['grid_size']['items']==[248,50]
    assert 5*50+4*3+8<=size(grid)[1]
    assert size(n(n(doc[TEAM]['data'],'英雄队伍信息'),'自动开关'))==[36,36]
    t=doc[b.U1]['sub_trigger']
    x=at(t['1252758182']['action'][1],1,0,1,5,1,0,1,7)
    assert at(x,0,0,2)==I(1) and at(x,0,0,1,0)=='=='
    assert at(x,1,0,1,0,1,0,0)['sub_type']==q.BOARD
    assert q.BOARD not in str(at(x,2))
    assert at(x,2,0,1)==B(False) and at(x,2,0,2)==b.ui(q.GRID)
    assert at(x,2,1)['action_type']=='SET_UI_COMP_ANIM_SCALE'
    assert q.BOARD in str(t['2101304101']) and 'KEYBOARD_KEY_DOWN_EVENT' in str(t['2101304101'])
    star=n(h,'波次星级奖励')
    assert size(star)==[146,28]
    display=at(t['2114108012']['action'][1],1,0,1,3,1,7,1)
    for tier in (1,2,3):
        shown=[]
        for br in args(display)[1:4]:
            dest=at(br,1 if at(br,0,0,2,0)==tier else 2,0)
            if at(dest,1,0):shown.append(at(dest,2,0))
        assert shown==[n(star,str(tier)+'星当前档')['uid']]
    assert 'SET_UI_COMP_POSITION_NO_TRANS' not in str(display)
    rows=doc[TABLE]['table_data']['data'][2:]
    custom={i['items'][0]for i in json.loads((M/'attr.json').read_bytes())['c']}
    assert len(rows)==len(set(v[0] for v in rows))==22
    assert {v[2]for v in rows if len(v[2])==22}==custom
    trigger=doc[LOBBY]['sub_trigger']['119022116']
    assert {at(elem(trigger,119022116000000+i),2,0) for i in [10,19,28]}=={v[1]for v in rows}
    getters=[z for z in q.walk(trigger) if z.get('sub_type')=='GET_UNIT_ATTR']
    assert len(getters)==9 and all(at(z,0)==ref('UNIT_ENTITY','详情目标单位')for z in getters)
    assert '主HUD_选中英雄' in str(trigger) and '主HUD_待命预览' in str(trigger)
    ini=doc[INIT]
    events=[at(v,0,0,0) for v in ini['sub_trigger']['369320130']['event']]
    assert len(set(events))==2 and all(v in str(ini['action'][28])for v in events)
    assert 'hide_tips' not in str(ini['action'][21])
    slots=one(v for v in children(json.loads((M/'ui/互动栏.json').read_bytes()))if v['uid']==at(ini['action'][21],1,0))
    assert len(slots['children'])==3
    assert all(sum(ev['name']=='hide_tips' and ev['type']==25 and ev['enabled']for v in children(slot)for ev in v.get('event_list',[]))==1 for slot in slots['children'])
    z=doc[ZHANG]['trigger_dict']['58232837']['action'][2]
    assert at(z,0,0)['condition_type']=='TYPE_IS_EXIST' and at(z,0,0,0)==at(z,1,0,0,0,0,0)
    assert at(z,1,0,0,0)['element_id']==893440004974059
    print('Formation, active stars, team grid, 22 detail rows, event names, Zhang Fei guard passed')

if __name__=='__main__':
    doc={k:json.loads(((WORK2/'stage/maps/map3' if k in PATCH and '--live' not in sys.argv else M)/k).read_bytes()) for k in set(FILES)|set(PATCH)}
    check(doc)
    verify_layout(doc)
    check_followup(doc)
