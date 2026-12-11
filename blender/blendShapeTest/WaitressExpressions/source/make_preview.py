from pathlib import Path
import base64,json
root=Path(__file__).resolve().parents[1]
images={f.stem:'data:image/jpeg;base64,'+base64.b64encode(f.read_bytes()).decode() for f in (root/'checks'/'preview_frames').glob('*.jpg')}
required={f'pose_{i:04d}' for i in range(1,70)} | {f'{name}_{i}' for name in ('blink','jaw','smirk') for i in range(9)}
clips=json.loads((root/'source'/'nine_clips.json').read_text(encoding='utf8'))
required.update(f'pose_{f:04d}' for c in clips for f in range(c['start'],c['end']+1))
assert required==images.keys(),required-images.keys()
template=(root/'source'/'preview_template.html').read_text(encoding='utf-8-sig')
template=template.replace('__NINE_CLIPS__',json.dumps(clips,ensure_ascii=False)).replace('__ORBIT_CODE__',(root/'source'/'orbit_view.js').read_text(encoding='utf-8-sig')).replace('__SCENE__',(root/'checks'/'web_scene.json').read_text(encoding='utf-8'))
(root/'index.html').write_text(template.replace('__PICTURES__',json.dumps(images,separators=(',',':'))),encoding='utf-8')


