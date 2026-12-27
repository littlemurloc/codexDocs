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
# GateWalk coordinates are cm. The dense Profile and Routes traces are in metres.
profile=[list(map(float,line.split('[Profile] ')[1].split())) for line in s.splitlines() if '[Profile] ' in line]
assert len(profile)==64
bridge=min(profile,key=lambda p:abs(p[2]+139))
assert abs(bridge[2]+139)<.65
rows=json.loads((P/'test_manifest.json').read_bytes())['placements']
origin={o['name']:o['pos_m'][1] for o in rows}
flat=origin['G3_Bank']
deck=origin['G3_Bridge']+.1
top=flat+1.30
def sample(measured,surface):
    return dict(unit_m=round(measured,3),mesh_m=round(surface,3),difference_cm=round(100*(measured-surface),1))
result={'entered_area':True,'first_arrival_sample_s':min(i for i,p in straight.items() if math.dist(p[:2],[104,-153])<.1),
        'wall_direct_m':7.5,'wall_path_m':round(float(re.search(r'wall length_m ([.\d]+)',s)[1]),3),
        'wall_crossing_x_m':[p[1] for p in cross],'wall_arrived':True,'slope_arrived':True,
        'bridge':sample(bridge[3],deck),'slope_top':sample(slope[-1][3],top),'flat':sample(straight[12][2],flat)}
for name,diffs in [('straight_profile',[abs(h-(deck if -143<=z<=-135 else flat)) for _,x,z,h in profile]),
                   ('slope_moving',[abs(h-flat-1.30*min(1,max(0,(x-112)/4))) for _,x,z,h,g in slope if x<115.999])]:
    if diffs:
        result[name]=dict(n=len(diffs),max_abs_cm=round(100*max(diffs),2),mean_abs_cm=round(100*sum(diffs)/len(diffs),2))
result['slope_samples']=[dict(x_m=x,z_m=z,**sample(h,flat+1.30*min(1,max(0,(x-112)/4))))
                         for _,x,z,h,g in slope if x<115.999]
print(json.dumps(result,indent=2))
(P/'results.json').write_text(json.dumps(result,indent=2),encoding='utf8')
