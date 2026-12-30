"""Exercise the actual generated bench visibility branches and geometry without Y3."""
import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from y3_inkjade_hud import *
def check(data):
    hud,wb=data[H],data[W]
    seq=args(at(data[q.HUD]['action'][1],1))
    render=args(at(seq[7],1,2,1,0,1,0,1,0,1,0,1))
    def run(o):
        if isinstance(o, (str,int,float)):return o
        if 'items' in o:return env[o['items'][1]]
        a=args(o);typ=o.get('condition_type') or o.get('action_type') or o.get('sub_type')
        if typ in (1,6,11,'VARIABLE','I2F'):return run(a[0])
        if typ=='SET_VARIABLE':env[at(o,0,0)['items'][1]]=run(a[1]);return
        if typ=='GET_UI_COMP_BY_PATH':return run(a[2])
        if typ=='GET_UI_COMP_VISIBLE':return state[run(a[1])]
        if typ=='SET_UI_COMP_VISIBLE':state[run(a[2])]=run(a[1]);return
        if typ=='IF_THEN_ELSE':
            for z in args(a[1 if all(run(i) for i in args(a[0])) else 2]):run(z)
            return
        if typ in ('BOOL_COMPARE','FLOAT_COMPARE','MATH_OPERATION'):
            x,op,y=map(run,a)
            return {'==':x==y,'!=':x!=y,'<=':x<=y,'>':x>y,'-':x-y,'+':x+y,'*':x*y}[op]
        if typ=='UNIT_HAS_TAG':return env['reserve']
        if typ=='OR':return any(run(v)for v in args(a[0]))
        if typ=='AND':return all(run(v)for v in args(a[0]))
        if typ=='SET_UI_COMP_POSITION_NO_TRANS':env['xy']=(run(a[2]),run(a[3]));return
        if typ=='SET_UI_COMP_SCALE':return
        raise AssertionError(typ)
    checks=0
    for active in range(1,6):
        for qty in range(11-active):
            for expanded,page in [(False,False),(True,False),(True,True)]:
                state={'待命收起':expanded,'待命上页':page,'待命下页':False,'空位提示':not qty}
                env={'当前出战人数':active,'待命人数':qty,'当前头像':'slot'}
                for o in seq[4:7]:run(o)
                for i in range(1,active+qty+1):
                    env.update(本次绘制位置=i,reserve=i>active)
                    for prior in [True,False]:
                        state['slot']=prior
                        for o in render[4:7]:run(o)
                        start=5 if page and qty>5 else 0
                        want=i<=active or expanded and start<i-active<=start+5
                        assert state['slot']==want,(active,qty,expanded,page,i,state)
                        run(at(render[7],1,3))
                        if want:
                            x,y=env['xy']
                            assert 130<=x-53<x+53<=750 and (y==207 if i<=active else y==82)
                            assert (y+(202 if expanded else 82)-180)-59>=20
                        checks+=1
                for o in seq[-2:]:run(o)
                assert state['待命上页']==(expanded and qty>5 and page)
                assert state['待命下页']==(expanded and qty>5 and not page)
                assert state['空位提示']==(expanded and not qty)
    print('Simulated slot states:',checks)
    chat=n(wb,'chat_box')
    x,y=chat['pos_data']['items'][:2]
    left=x-218;bottom=y-162.75
    top=bottom+212.0834+162.75
    inputbottom=bottom-86-50+160-25
    right=left+341-577.7778/2+336.128+50
    assert top<659 and inputbottom>214 and right<480
    for k in ('cards3in1','路线选择3in1'):
        panel=n(hud,k)
        assert panel['pos_data']['items'][0]-(550 if k=='cards3in1' else 500)*panel['scale']['items'][0]>right
    assert 960-540*n(n(data[EQ],'equipment_offers'),'bg')['scale']['items'][0]>right
    cut=n(wb,'插画特写')
    for item in data[A][AN]['dt']:
        props={i['tp']:i['dt'] for i in item['dt']}
        x,y=props[1]['0']['val'][2:];w,h=props[9]['0']['val']['items']
        for v in props[2].values():
            sx,sy=v['val']['items']
            assert x-w*sx/2>=-10 and y-h*sy/2>=0 and y+h*sy/2<=296
    assert n(hud,'scroll_view_skill')['visible']==False
    for i in range(3):
        step=at(data[b.U1]['sub_trigger']['1252758182']['action'][4],1,0,1,i,1)
        assert at(args(step)[-1],1,0)==(i==1)
    print('Native chat, pickers, cut-in and phase checks passed')
if __name__=='__main__':
    root=M if '--live' in sys.argv else WORK/'stage'
    check({k:json.loads((root/k).read_bytes()) for k in FILES})
