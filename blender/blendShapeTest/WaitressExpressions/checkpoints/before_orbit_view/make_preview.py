from pathlib import Path
import base64,json
root=Path(__file__).resolve().parents[1]
images={f.stem:'data:image/jpeg;base64,'+base64.b64encode(f.read_bytes()).decode() for f in (root/'checks'/'preview_frames').glob('*.jpg')}
required={f'pose_{i:04d}' for i in range(1,70)} | {f'{name}_{i}' for name in ('blink','jaw','smirk') for i in range(9)}
assert required==images.keys(),required-images.keys()
template=(root/'source'/'preview_template.html').read_text(encoding='utf-8-sig')
(root/'index.html').write_text(template.replace('__PICTURES__',json.dumps(images,separators=(',',':'))),encoding='utf-8')
