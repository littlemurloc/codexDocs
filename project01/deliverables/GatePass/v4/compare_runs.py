"""Compare two real client logs. Do not extrapolate from path length alone."""
from pathlib import Path
import re,math,json
P=Path(__file__).resolve().parent
def check(ok,detail):
    if not ok:raise ValueError(detail)
def parse(name):
    s=(P/(name+'.log')).read_text(encoding='utf-8-sig')
    check('[Routes] finished' in s and '[Routes] error' not in s and '[GateWalk] inside true true' in s,name)
    checks={}
    profile=[list(map(float,row.split())) for row in re.findall(r'\[Profile\] (.*)',s)]
    check(len(profile)==64 and math.dist(profile[-1][1:3],[104,-153])<.1 and max(abs(p[1]-104) for p in profile)<.1,name)
    checks['straight']={'inside':True,'samples':len(profile)}
    for key,end in [('wall',(98,-151)),('slope',(116,-152)),('south',(100,-133)),('north',(99,-154)),('east',(117,-134))]:
        length=float(re.search(r'\[Routes\] '+key+r' length_m ([\d.]+)',s)[1])
        rows=[list(map(float,row.split())) for row in re.findall(r'\[Routes\] '+key+r' (\d+\.\d+ .*)',s)]
        check(len(rows)==36 and math.dist(rows[-1][1:3],end)<.1,key)
        checks[key]=dict(arrived=True,length_m=round(length,3))
        if key=='wall':
            gate=[r[1] for r in rows if -148.5<=r[2]<=-145.5]
            check(gate and all(101.75<=x<=106.25 for x in gate),key)
        if key in ('east','south','north'):
            start={'east':107,'south':96,'north':93}[key]
            pts=[(start,end[1])]+[tuple(r[1:3]) for r in rows]
            def offset(x):
                for (x0,z0),(x1,z1) in zip(pts,pts[1:]):
                    if x0<=x<=x1 and x1>x0:return round(abs(z0+(z1-z0)*(x-x0)/(x1-x0)-end[1]),3)
                raise ValueError(x)
            trunk={'east':110 if name=='example' else 114,'south':97,'north':96}[key]
            check(length>end[0]-start and offset(trunk)>.48,(name,key,offset(trunk)))
            checks[key].update(tree_x_m=trunk,estimated_lateral_at_tree_m=offset(trunk))
            if key=='east':
                vacant=114 if trunk==110 else 110
                checks[key].update(other_x_m=vacant,estimated_lateral_at_other_m=offset(vacant))
                check(offset(trunk)>offset(vacant)+.12,(name,checks[key]))
    return checks
result={name:parse(name) for name in ['example','baseline']}
(P/'routes.json').write_text(json.dumps(result,indent=2))
print(json.dumps(result,indent=2))
