import zipfile,json,subprocess
from pathlib import Path
P=Path(__file__).resolve().parent
D=json.loads((P/'verified.json').read_bytes())
s=(P/'preview.html').read_text(encoding='utf8')
script="""const live=layer('实测采样'),samples=TRACE;
for(const pt of samples.walk)dot(live,pt,.18,'#ff84bd','实测位置 · '+pt.join(', '));
dot(live,samples.entered[0],.5,'#ff84bd','触发位置 · '+samples.entered[0].join(', '));
"""
s=s.replace('</script>',script.replace('TRACE',json.dumps(D))+'</script>').replace('离线关卡预览','OutpostLab 实测对照').replace('>路线</span>','>规划路线</span><span style="--c:#ff84bd">实测采样</span>').replace('上方为','粉色点为客户端穿门时的采样位置及进区位置，点击可读坐标。上方为')
subprocess.run(['node','--check','-'],input=s.split('<script>')[1].split('</script>')[0].encode(),check=True)
(P/'walk.html').write_text(s,encoding='utf8')
addon=[f for f in (P/'gatewalk_y3').rglob('*') if f.is_file() and '__pycache__' not in f.parts and f.suffix not in ('.pyc','.bak')]
def pack(name,files):
    with zipfile.ZipFile(P/name,'w',zipfile.ZIP_DEFLATED) as z:
        for f in files:z.write(f,f.relative_to(P).as_posix())
    with zipfile.ZipFile(P/name) as z:
        assert z.testzip() is None
        assert z.read('gatewalk_y3/assets/OP_Land.fbx')==(P/'gatewalk_y3/assets/OP_Land.fbx').read_bytes()
        print(name,len(z.namelist()),(P/name).stat().st_size)
pack('gatewalk_y3.zip',addon)
pack('Y3-Importer-v7.zip',addon+[P/name for name in 'Frontier.blend Frontier.png Frontier-layout.zip layout.json preview.html walk.html gatewalk_y3.zip outpost-profile.json start_panel.py Open-Frontier.cmd verified.json probe.lua client.log README.md job.json test_pipeline.py offline.py check_sync.py'.split()])
