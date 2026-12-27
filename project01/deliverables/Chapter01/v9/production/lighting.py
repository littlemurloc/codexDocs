"""Build, validate, and install only Chapter 1's local lighting and its two package sections."""
import sys, json, subprocess, os, zipfile, uuid
from pathlib import Path
from deploy import root, chapter, style, route, closed, sha, dump, read, scene, check_scene, objects, existing
if not __debug__: raise RuntimeError('Run with validation enabled')
out=Path(__file__).resolve().parent/'lighting'
out.mkdir(exist_ok=True)
folder=root/chapter
tod='todtemplate.json'
fx=style.name
pkg='327119510227746885242211699620585690777.gmp'
before={tod:'a84b3360d3f5977fd15bc54a700c9cd6d79c1cbb73062978fd687c833dc329d4',
        fx:'d22ea21756bfb8ad34de4991900528d4c4fb79fcd9edfc3adc513938c37713ef',
        pkg:'f24bc59f34105758fbd76e3d991541308376842635fcaa63b28623f91e2c0ce0'}
backup=out/'EntryMap-before-lighting.zip'
report=out/'plan.json'
guarded=[root/'header.project',root/'maps/map2/todtemplate.json',*sorted((root/'maps/map3').glob('*.gmp')),
         root/'maps/map3'/fx,root/'maps/map3'/tod,root/objects,root/existing,folder/'envtime.json',
         folder/'logicres.json',folder/'script/main.lua',folder/pkg.replace('.gmp','trigger.gmp')]
def guards():
    route()
    check_scene((root/objects).read_bytes(),read(root/existing))
    return {p.relative_to(root).as_posix():sha(p.read_bytes()) for p in guarded}
def hashes(d):return {k:sha((d/k).read_bytes()) for k in before}
def run(mode):
    subprocess.run(['node',str(out.parent/'lighting.cjs'),mode],check=True)
def stage():
    assert hashes(folder)==before
    template=root/'maps/map2'/tod
    assert sha(template.read_bytes())=='25229cd84f327ff5f8677a0fe8216de5500a59ee0e01e422fecf8ba66544b174'
    # Reference data from map2 is read only. Preserve the old 300004 preset.
    local=read(folder/tod)
    assert list(local)==['300004']
    curve=read(template)['300002']
    # Sun intensity, sky intensity, sunlight RGB, ambient RGB. Preserve native
    # sparse keys, orientation, alpha, time, and interpolation across midnight.
    night=(2.15,2.35,[133,158,201],[211,228,246])
    values={0:night,1:night,2:night,4:night,20:night,22:night,23:night,24:night,
      6:(2.75,1.85,[190,196,205],[209,225,244]),
      8:(3.65,0.70,[243,235,210],[227,237,249]),
      10:(3.40,0.70,[246,232,206],[225,235,248]),
      12:(3.15,1.00,[247,230,200],[225,234,247]),
      13:(3.20,1.00,[248,228,197],[224,234,247]),
      14:(3.25,1.00,[249,224,191],[223,232,246]),
      16:(3.35,1.10,[250,214,171],[218,230,247]),
      18:(3.00,1.25,[221,202,183],[208,222,244])}
    assert set(values)=={int(i) for i,v in curve.items() if 'SunColorIntensity' in v}
    for hour,(sun,sky,rgb,ambient) in values.items():
        frame=curve[str(hour)]
        assert frame['time']==hour and sun<frame['SunColorIntensity'] and sky<frame['SkyLightIntensityScale']
        frame.update(SunColorIntensity=sun,SkyLightIntensityScale=sky)
        frame['SunColor']['items']=list(map(float,rgb))
        frame['SkyLightBaseColor']['items'][:3]=list(map(float,ambient))
    settings=read(folder/fx)
    assert settings['env_time_of_day']['time_of_day_template']==300002
    settings['color_grading']['total_control']=0.25
    settings['surface_highlight']['surface_highlight_intensity']=0.22
    (out/tod).write_bytes(dump({'300002':curve,**local}))
    (out/fx).write_bytes(dump(settings))
    run('stage')
    plan=dict(before=before,after=hashes(out),protected=guards())
    report.write_text(json.dumps(plan,indent=2),encoding='utf8')
    print('Stage OK',plan['after'])
def replace(key,data,expected):
    p=folder/key
    temp=p.with_name(p.name+'.'+uuid.uuid4().hex+'.tmp')
    with temp.open('xb') as f:f.write(data)
    try:
        assert sha(p.read_bytes())==expected and temp.read_bytes()==data
        os.replace(temp,p)
    finally:
        if temp.exists():temp.unlink()
def apply(mode):
    plan=read(report)
    assert plan['before']==before and hashes(out)==plan['after']
    assert guards()==plan['protected']
    if mode=='verify':
        assert hashes(folder)==plan['after']
        run('verify')
        return
    assert mode in ('apply','restore')
    rollback=mode=='restore'
    expected=plan['after'] if rollback else before
    goal=before if rollback else plan['after']
    assert hashes(folder)==expected
    closed()
    assert not list((root/'lock').glob('*.lock'))
    prior={k:(folder/k).read_bytes() for k in before}
    if not rollback:
        with zipfile.ZipFile(backup,'x',zipfile.ZIP_DEFLATED) as z:
            for k,v in prior.items():z.writestr(k,v)
    with zipfile.ZipFile(backup) as z:
        assert z.testzip() is None and all(sha(z.read(k))==h for k,h in before.items())
        data={k:z.read(k) if rollback else (out/k).read_bytes() for k in before}
    assert all(sha(v)==goal[k] for k,v in data.items())
    closed()
    written=[]
    try:
        for k in before:
            replace(k,data[k],expected[k])
            written.append(k)
        assert hashes(folder)==goal and guards()==plan['protected']
        if not rollback:run('verify')
    except BaseException:
        for k in reversed(written):replace(k,prior[k],goal[k])
        raise
    print(mode,'checked',len(plan['protected']),'protected files')
if __name__=='__main__':
    if sys.argv[1]=='stage':stage()
    else:apply(sys.argv[1])
