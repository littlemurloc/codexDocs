"""Offline audition checks. Run beside the generated checklist, no uploads."""
import csv
import math
from pathlib import Path
import re
import statistics
import sys
import wave


def inspect(path, ref):
    issues = []
    with wave.open(str(path), 'rb') as w:
        rate, width = w.getframerate(), w.getsampwidth()
        if w.getnchannels()!=1 or width not in (2,3) or rate!=48000:
            raise ValueError('需 48 kHz 单声道 PCM 16 或 24 位')
        frames = w.getnframes()
        if not 0 < frames <= rate*30:
            raise ValueError('空文件或超过30秒')
        data = w.readframes(frames)
        if len(data)!=frames*width:
            raise ValueError('数据不完整')
    duration = frames/rate
    full = 1 << (width*8-1)
    peak, clips, levels = 0, 0, []
    for start in range(0,len(data),width*480):
        part = data[start:start+width*480]
        samples = [abs(int.from_bytes(part[i:i+width],'little',signed=True)) for i in range(0,len(part),width)]
        peak = max(peak,max(samples))
        clips += sum(v>=full-1 for v in samples)
        levels.append(10*math.log10(max(1,sum(v*v for v in samples)/len(samples))/full**2))
    db = 20*math.log10(max(1,peak)/full)
    if clips:
        issues.append('疑似削波')
    elif db>-3:
        issues.append('峰值偏高')
    elif db<-20:
        issues.append('录音偏轻')
    if ref and not 6<=duration<=15:
        issues.append('参考段建议6至15秒')
    if not ref and not .45<=duration<=6:
        issues.append('短句时长需复听')
    active = [i for i,v in enumerate(levels) if v>max(-48,db-35)]
    if not active or len(active)<12:
        issues.append('有效人声过短或静音')
    elif active[0]<6 or len(levels)-active[-1]<8:
        issues.append('首尾留白不足')
    elif statistics.median(levels[:5]+levels[-5:])>-45:
        issues.append('首尾底噪偏高')
    return round(duration,2),round(db,1),'；'.join(issues) or '通过技术初检，需人工核听'


def run(root):
    with (root/'录音清单.csv').open(encoding='utf-8-sig',newline='') as f:
        entries = {r['文件基名']:r['试音优先级'] for r in csv.DictReader(f)}
    folder = root/'收到的录音'
    folder.mkdir(exist_ok=True)
    results,seen = [],set()
    for path in sorted(folder.rglob('*')):
        if not path.is_file() or path.is_symlink() or not path.resolve().is_relative_to(folder.resolve()):
            continue
        match = re.fullmatch(r'(V\d{2}_(?:REF|DEP|PAS|ACT|KILL|S[123]))_([A-Z]\d{2})_(\d{2})\.wav',path.name,re.I)
        name = str(path.relative_to(folder))
        if name.startswith(('=','+','-','@')):
            name = "'"+name
        if not match or match[1].upper() not in entries or '00' in (match[2][1:],match[3]):
            results.append([name,'','','命名不符或非 WAV'])
            continue
        if path.name.upper() in seen:
            results.append([name,'','','文件名重复'])
            continue
        seen.add(path.name.upper())
        try:
            results.append([name,*inspect(path,match[1].upper().endswith('_REF'))])
        except (EOFError,ValueError,wave.Error,OSError) as e:
            results.append([name,'','',f'无法读取：{str(e) or "文件损坏"}'])
    with (root/'技术初检结果.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['文件','秒数','峰值 dBFS','技术初检（不判断台词、身份或授权）'])
        writer.writerows(results)
    print(f'共检查 {len(results)} 个文件。报告：技术初检结果.csv')
    if not results:
        print('请先把录音放入“收到的录音”目录。')


if __name__=='__main__':
    run(Path(__file__).resolve().parent)
