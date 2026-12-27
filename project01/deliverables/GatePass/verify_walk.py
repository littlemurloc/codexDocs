"""Summarize the final in-game trace. Positions returned by GateWalk are centimetres."""
from pathlib import Path
import json,re,math
P=Path(__file__).resolve().parent
s=(P/'final.log').read_text(encoding='utf8')
assert '[Routes] finished' in s and '[GateWalk] inside true true' in s
assert '[Routes] error' not in s
straight={int(i):[float(a)/100 for a in xyz.split(',')] for i,xyz in re.findall(r'\[GateWalk\] step(\d+) true ([-\d.,]+)',s)}
assert len(straight)==12 and all(len(p)==3 for p in straight.values())
assert math.dist(straight[12][:2],[104,-153])<.1
def route(label):
    rows=[list(map(float,line.split('] '+label+' ')[-1].split())) for line in s.splitlines()
          if '] '+label+' ' in line and 'length_m' not in line]
    assert len(rows)==36
    return rows
wall,slope=route('wall'),route('slope')
cross=[p for p in wall if -148.5<=p[2]<=-145.5]
assert cross and all(101.75<=p[1]<=106.25 for p in cross)
assert math.dist(wall[-1][1:3],[98,-151])<.1 and math.dist(slope[-1][1:3],[116,-152])<.1
bridge=next(p for p in straight.values() if -141<=p[1]<=-137)
def sample(measured,surface):
    return dict(unit_m=round(measured,3),mesh_m=surface,difference_cm=round(100*(measured-surface),1))
result={'entered_area':True,'first_arrival_sample_s':min(i for i,p in straight.items() if math.dist(p[:2],[104,-153])<.1),
        'wall_direct_m':7.5,'wall_path_m':round(float(re.search(r'wall length_m ([.\d]+)',s)[1]),3),
        'wall_crossing_x_m':[p[1] for p in cross],'wall_arrived':True,'slope_arrived':True,
        'bridge':sample(bridge[2],.32),'slope_top':sample(slope[-1][3],1.55),'flat':sample(straight[12][2],.19)}
print(json.dumps(result,indent=2))
(P/'results.json').write_text(json.dumps(result,indent=2),encoding='utf8')
