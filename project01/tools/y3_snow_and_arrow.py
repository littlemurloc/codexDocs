"""Targeted map3 changes: Han Dang's impact callback and the snow-camp UI."""
from copy import deepcopy
from math import sin, tau
from random import Random
from uuid import NAMESPACE_URL, uuid5

from y3_sunshangxiang_orbit_fix import Builder, CAST, PHASE, WAVE, alive, ex, global_int, lit, ref, walk
from y3_suspend_special import require

ARROW = 'maps/map3/ability/134284010.json'
HUD = 'maps/map3/ui/安全区主界面.json'
REG = 'maps/map3/uianim.json'
INIT = 'maps/map3/global_trigger/function/new/UI/初始化安全区界面风格.json'
VAULT = 'maps/map3/global_trigger/function/new/UI/军藏_展示结果.json'


def arrow(doc):
    b = Builder(doc)
    cast = doc['trigger_dict'][CAST]
    local = doc['local_variable'][CAST]

    def snapshot(kind, name):
        name = '定弦_' + name
        require(name not in local['variable_length_dict'],name)
        for values, lengths in [(local['variable_dict'],local['variable_length_dict']),cast['var_data'][:2]]:
            values.setdefault(kind,{})[name] = None if kind=='ABILITY' else 0
            lengths[name] = 0
        cast['var_data'][2].append(name)
        return ref(kind,name)

    source = snapshot('UNIT_ENTITY','施法者')
    target = snapshot('UNIT_ENTITY','箭靶')
    skill = snapshot('ABILITY','技能')
    wave = snapshot('INTEGER','波次')
    phase = snapshot('INTEGER','阶段')
    launch = cast['action'][2]
    mover = launch['args_list'][1]['args_list'][3]
    callback = mover['args_list'][5]['args_list']
    fx, _, damage, _, _, debuff, _, cleanup = callback
    require([a['element_id'] for a in (fx,damage,debuff)] ==
            [893440004880003,893440004880004,893440004880005], 'Unexpected impact')
    require(cleanup['action_type']=='PROJECTILE_DELETE' and mover['action_type']=='CREATE_CHASING_MOVER',
            'Unexpected projectile')
    actor = ref('UNIT_ENTITY','目标单位','actor')
    require(mover['args_list'][1]==actor,'Unexpected target')
    mover['args_list'][1] = deepcopy(target)
    # Do not read the actor's mutable target or cast context from the delayed callback.
    for action in (fx,damage,debuff):
        for n in list(walk(action)):
            value = None
            if n==actor:
                value = target
            elif n.get('sub_type')=='ABILITY_OWNER':
                value = source
            elif n.get('sub_type')=='CUR_ABILITY':
                value = skill
            if value:
                n.clear()
                n.update(deepcopy(value))

    def on_hit(actions):
        valid = b.branch([*alive(b,source),*alive(b,target),b.cond('IS_ENEMY',target,source),
                          b.cmp(global_int(WAVE),'==',wave),b.cmp(global_int(PHASE),'==',phase)],actions)
        return b.exists(skill,[b.exists(source,[b.exists(target,[valid])])])

    # Damage can remove the target, or even settle the entire wave synchronously.
    after = on_hit(callback[5:7])
    projectile = deepcopy(mover['args_list'][0])
    cleanup['args_list'][0] = deepcopy(projectile)
    callback[:] = [on_hit([*callback[:5],after]),b.exists(projectile,[cleanup])]
    reset = launch['args_list'][2]['args_list'][0]
    require(reset['action_type']=='IMMEDIATELY_CLEAR_CD','Cooldown branch')
    launch['args_list'][0]['args_list'] = alive(b,target)
    check_target = b.exists(target,[launch])
    check_target['args_list'][2]['args_list'] = [b.fresh(reset)]
    cast['action'][2:] = [b.set(source,ex(100006,'ABILITY_OWNER')),b.set(skill,ex(100014,'CUR_ABILITY')),
                          b.set(target,actor),b.set(wave,global_int(WAVE)),b.set(phase,global_int(PHASE)),
                          check_target]
    return doc


def uid(suffix):
    return str(uuid5(NAMESPACE_URL,'sanguo/camp/winter/'+str(suffix)))


ANIM = uid('snow')
END = 540


def tup(*values):
    return {'__tuple__':True,'items':list(values)}


def snow(ui, registry, init, template):
    scene, = [n for n in walk(ui) if n.get('uid')=='c67ddfd9-53b9-5028-9d60-260f9fd30436']
    require(scene['image']==134263779 and scene['size']==tup(1920,1080),'Not the snow camp')
    require(ANIM not in registry and ANIM not in ui['anim_data'],'Duplicate snow')
    flakes, tracks = [], []
    rng = Random(10127)
    # The parent already follows skin changes and the switch to inner pages.
    layer = dict(name='雪营飘雪',type=7,uid=uid('layer'),children=flakes,event_list=[],
                 size=tup(1920,1080),pos_data=tup(960,540,50.,50.,0,0),swallow_touches=False,
                 scene_ui_name=None,prefab_sub_key=None)
    scene['children'].insert(0,layer)
    for i in range(84):
        near = i>=60
        size = rng.choice([3,4,5]) if near else rng.choice([1.6,2,2.5])
        strength = rng.uniform(.38,.68) if near else rng.uniform(.24,.47)
        period = END//(2 if near else 1)
        shift = rng.randrange(period)
        start = rng.uniform(90,1860)
        fall = rng.uniform(785,980) if near else rng.uniform(640,950)
        top = rng.uniform(fall+24,1055)
        drift = rng.uniform(65,155) if near else rng.uniform(25,100)
        phase = rng.random()*tau
        sway = rng.uniform(12,36)
        frames = {0,END}
        for origin in range(-shift,END,period):
            frames.update(origin+round(period*j/18) for j in range(19))
            frames.add(origin+period-1)
        position, opacity = {}, {}
        for frame in sorted(f for f in frames if 0<=f<=END):
            t = ((frame+shift)%period)/period
            x = round(start-drift*t+sway*sin(phase+tau*t*1.6),2)
            y = round(top-fall*t,2)
            position[str(frame)] = dict(val=tup(round(x/19.2,4),round(y/10.8,4),x,y))
            # Invisible on both sides of each wrap, independent of other flakes.
            opacity[str(frame)] = dict(val=round(strength*max(0,min(1,10*t,10*(1-t-1/period))),3))
        px,py,x,y = position['0']['val']['items']
        flakes.append(dict(uid=uid(i),name=f'飞雪{i+1:02}',type=4,children=[],event_list=[],
                           scene_ui_name=None,prefab_sub_key=None,swallow_touches=False,
                           image=134226870,is_scale9_enable=False,cap_insets=tup(0,0,0,0),
                           size=tup(size,round(size*rng.uniform(.72,1.08),2)),
                           rotation=rng.randrange(10,80),color=[238,247,255,255],
                           pos_data=tup(x,y,px,py,0,0),opacity=0.0))
        tracks.append(dict(name=uid(i),enabled=True,dt=[dict(tp=1,dt=position),dict(tp=4,dt=opacity)]))
    anim = dict(anim_name='雪营_风中细雪',dt=tracks,event_data={},f_rt=30,group=ui['uid'],
                lp=True,max_frame=END,play_mode=3)
    ui['ui_anims'].append(ANIM)
    ui['anim_data'][ANIM] = registry[ANIM] = anim
    actions = init['action'][0]['args_list'][1]['args_list'][7]['args_list'][1]['args_list']
    require(actions[1]['element_id']==2101119004000052,'Camp navigation')
    play = deepcopy(template['action'][33])
    require(play['action_type']=='PLAY_UI_COMP_ANIM_NEW' and all(play['op_arg_enable'])
            and play['args_list'][0]==actions[1]['args_list'][0]['args_list'][0], 'Timeline template')
    play['element_id'] = 2101119004900084
    play['args_list'][1]['args_list'] = [ANIM]
    play['op_arg'][1]['args_list'] = [END]
    play['op_arg'][3]['args_list'] = [3]
    actions.insert(2,play)
