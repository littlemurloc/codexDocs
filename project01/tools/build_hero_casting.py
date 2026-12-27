"""Generate the printable actor sides and a private, unfilled casting kit."""
import csv
import json
from pathlib import Path
import shutil
from zipfile import ZipFile, ZIP_DEFLATED

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from pypdf import PdfReader

from y3_hero_lines import MAPS, HEADER, _index

BASE = Path(__file__).resolve().parents[1]
DEST = BASE/'exports/三国斗阵-武将试音包'
W,H=A4
INK='#192e2b'
RED='#a03425'
GRAY='#475e5e'
LINE='#cbd4cf'
PAPER='#fbfaf6'


def read(path):
    with path.open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))


def write(name, fields, rows):
    with (DEST/name).open('x',encoding='utf-8-sig',newline='') as f:
        out=csv.writer(f)
        out.writerow(fields)
        out.writerows(rows)


def roster():
    table=read(BASE/'deliverables/英雄行为台词.csv')
    profile=read(BASE/'tools/hero_casting.csv')
    by_name={r['英雄']:r for r in table}
    assert len(by_name)==len(profile)==27 and set(by_name)=={p['武将'] for p in profile}
    for name in ('map3','EntryMap'):
        live=_index(json.loads((MAPS/name/'tables/单位台词表.json').read_bytes()))[0]
        assert set(live)=={int(r['单位类型']) for r in table}
        for r in table:
            row=live[int(r['单位类型'])]
            assert str(row[0])==r['key'] and row[3:10]==[r[h] for h in HEADER[3:10]],r['英雄']
    for i,p in enumerate(profile):
        r=by_name[p['武将']]
        p.update(r)
        p['id']='V'+r['key'].zfill(2)
        p['batch']='首批' if i<6 else '后备'
        p['trial']=['DEP','S'+p['试音技能'],'KILL']
        p['lines']={k:(r[f'主动技能{j-3}'] if j>=4 else h[:-2],r[h])
                    for j,(k,h) in enumerate(zip(('DEP','PAS','ACT','KILL','S1','S2','S3'),HEADER[3:10]))}
        p['notes']=dict(zip(p['trial'],[p[k] for k in ('出战提示','技能提示','击杀提示')]))
        p['avatar']=sorted((BASE/'assets/art/characters'/p['头像']).glob('*/*-avatar-square-256.png'))[-1]
    return profile


def pdf(path,actors):
    c=Canvas(str(path),pagesize=A4,pageCompression=1)
    c.setTitle('三国斗阵 | 武将试音 · '+('、'.join(p['英雄'] for p in actors) if len(actors)==1 else f'{len(actors)} 将'))
    def box(x,y,w,h,color):
        c.setFillColor(HexColor(color))
        c.rect(x,H-y-h,w,h,stroke=0,fill=1)
    def text(x,y,s,size=11,color=INK,font='body',width=None):
        width=W-36-x if width is None else width
        needed=pdfmetrics.stringWidth(s,font,size)
        if needed>width:
            size*=width/needed
        assert size>=8.4,(s,size)
        c.setFont(font,size)
        c.setFillColor(HexColor(color))
        c.drawString(x,H-y,s)
    def wrap(s,size,width):
        line=''
        for ch in s:
            if line and pdfmetrics.stringWidth(line+ch,'kai',size)>width:
                if ch in '。？！；，、':
                    yield line[:-1]
                    line=line[-1]
                else:
                    yield line
                    line=''
            line+=ch
        if line: yield line
    for pos,p in enumerate(actors,1):
        name,key=p['英雄'],p['id']
        c.bookmarkPage(key)
        c.addOutlineEntry(key+'  '+name,key)
        box(0,0,W,H,PAPER)
        box(0,0,W,156,INK)
        box(36,26,3,18,'#cf785c')
        text(49,40,'三国斗阵     /     角色试音',12,'#f0d6aa','bold')
        text(36,94,name,43,'#ffffff','kai')
        text(39,128,p['声线'],14,'#f6ebda')
        c.drawImage(str(p['avatar']),W-197,H-156,width=153,height=153,mask='auto')
        text(528,36,key,12,'#edd39f','bold')
        text(36,184,'入戏',12,RED,'bold')
        text(90,184,p['对白情境'],12)
        text(36,211,'咬字',12,RED,'bold')
        text(90,211,p['咬字'],11,GRAY)
        box(36,231,W-72,113,'#e8ede7')
        text(51,255,'参考段    /    REF',12,INK,'bold')
        text(230,255,'仅获准采集后录制 · 角色本声 · 平稳叙述 8 至 12 秒',10,GRAY)
        prose=list(wrap(p['参考段'],16.5,W-108))
        assert len(prose)==2
        for j,line in enumerate(prose):
            text(51,289+j*26,line,16.5,INK,'kai')
        text(36,376,'试音三句',16,INK,'bold')
        text(153,375,'每句单独录制，只读大字台词。不要念标签、提示或文件名。',10,GRAY)
        for j,code in enumerate(p['trial']):
            y=394+j*86
            label,words=p['lines'][code]
            box(36,y,W-72,.75,LINE)
            text(36,y+27,f'0{j+1}   {label}',11,RED,'bold',120)
            text(36,y+55,key+'_'+code,10,GRAY)
            text(169,y+35,words.rstrip('~'),23,INK,'kai')
            text(170,y+62,p['notes'][code],11,GRAY)
        box(36,652,W-72,.75,LINE)
        text(36,678,'交付录音',12,RED,'bold')
        text(36,701,'WAV · 48 kHz · 单声道 · PCM 16 或 24 位。保留自然气口，头尾各留约 0.2 秒。',10.5)
        text(36,723,'关闭音乐、混响、变声和自动增益。峰值建议 -12 至 -6 dBFS，强声不要贴麦。',10.5)
        text(36,745,f'命名：{key}_DEP_A01_01.wav。A01 换成分配的演员编号，末两位为录次。',10.5)
        box(36,770,W-72,.75,LINE)
        text(36,796,'仅供内部选角。AI 音色复刻及商业使用须另行明确授权。',10,GRAY)
        text(495,796,f'{pos:02}  /  {len(actors):02}',10,GRAY)
        c.showPage()
    c.save()
    pages=PdfReader(path).pages
    assert len(pages)==len(actors)
    for p,page in zip(actors,pages):
        s=page.extract_text()
        assert p['英雄'] in s and all(p['lines'][k][1].rstrip('~') in s for k in p['trial'])


def build():
    people=roster()
    if DEST.exists() or DEST.with_suffix('.zip').exists():
        raise FileExistsError('禁止覆盖已有的录音、评分或授权登记，请使用新的输出目录')
    for font,path in [('body','msyh.ttc'),('bold','msyhbd.ttc'),('kai','simkai.ttf')]:
        pdfmetrics.registerFont(TTFont(font,'C:/Windows/Fonts/'+path))
    sides=DEST/'演员分发'
    sides.mkdir(parents=True)
    (DEST/'收到的录音').mkdir()
    pdf(DEST/'首批六将.pdf',people[:6])
    pdf(DEST/'武将试音全册.pdf',people)
    for p in people:
        pdf(sides/(p['id']+'_'+p['英雄']+'.pdf'),[p])
    plan=[]
    for p in people:
        prefix=[p['id'],p['英雄'],p['单位类型']]
        plan.append([*prefix,'参考','参考段',p['参考段'],'另行获准后采集，仅作音色参考',p['id']+'_REF'])
        for code,(label,line) in p['lines'].items():
            stage=p['batch'] if code in p['trial'] else '定角后'
            plan.append([*prefix,stage,label,line,p['notes'].get(code,''),p['id']+'_'+code])
    write('录音清单.csv',['角色码','英雄','单位类型','试音优先级','触发场景','原文','提示（不读）','文件基名'],plan)
    write('选角评分.csv',['批次','角色码','英雄','声线方向','演员编号','咬字 1-5','辨识度 1-5','表演 1-5','三句一致性 1-5','建议录次','复听备注','定角结论'],
          [[p['batch'],p['id'],p['英雄'],p['声线']]+['']*7+['未试听'] for p in people])
    write('授权登记.csv',['角色码','英雄','演员编号','文件名与录次','内部试听','参考录音采集','AI音色复刻','合成结果游戏商用','原声游戏商用','宣传片使用','授权期限与地区','留存及删除要求','凭证位置','复核人','复核日期','状态'],
          [[p['id'],p['英雄'],'','']+['未确认']*6+['']*5+['待核对'] for p in people])
    shutil.copyfile(BASE/'tools/hero_recording_notes.md',DEST/'先读我.md')
    shutil.copyfile(BASE/'tools/check_hero_wav.py',DEST/'check_wav.py')
    (DEST/'检查录音.cmd').write_text(
        '@echo off\nsetlocal\nchcp 65001 >nul\n'
        'set "PY=D:\\tools\\IndexTTS2\\index-tts\\.venv\\Scripts\\python.exe"\n'
        'if not exist "%PY%" set "PY=python"\n'
        '"%PY%" -B -X utf8 "%~dp0check_wav.py"\npause\n',encoding='ascii')
    with ZipFile(DEST.with_suffix('.zip'),'x',ZIP_DEFLATED) as archive:
        for path in sorted(DEST.rglob('*')):
            if path.is_file() and path.parent in (sides,DEST) or path.name=='收到的录音':
                archive.write(path,path.relative_to(DEST.parent))
    print(DEST,len(people),len(plan))


if __name__=='__main__':
    build()
