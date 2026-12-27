"""Plot positions from paired game-client traces in a local HTML file."""
from pathlib import Path
import json,re
P=Path(__file__).resolve().parent
result=json.loads((P/'routes.json').read_bytes())
html="""<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>山门 · 松树绕行实测</title>
<style>body{max-width:900px;margin:5vh auto;padding:0 4vw;background:#f6f5ef;color:#183936;font:16px/1.65 "Microsoft YaHei",sans-serif}header{color:#436760;letter-spacing:.13em}h1{font-size:clamp(24px,4vw,36px);margin:.3em 0}section{background:white;border:1px solid #dce5df;border-radius:16px;margin:18px 0;padding:16px 24px}h2{margin:0;font-size:18px}b{color:#007d78}svg{width:100%}text{font-size:15px;fill:#48645b}small{color:#47645c}p{margin:.45em 0}button{background:#155c53;color:white;border:none;border-radius:6px;padding:8px 14px;cursor:pointer}.hide circle.sample{display:none}</style>
<header>山门关卡　/　Y3 游戏轨迹对照</header><h1>松树移了 4 米，单位在哪里绕行？</h1>
<p>两轮的起点、终点和移动命令相同。橙色标记代表树干中心，绿线连接游戏客户端采集的位置。横轴为地图 X 坐标，单位为米。</p>
<button onclick="document.body.classList.toggle('hide')">显示或隐藏采样点</button>"""
for key,title in [('baseline','原布局 · 已恢复'),('example','示例布局 · 东侧松树向左移 4 米')]:
    rows=[list(map(float,r.split())) for r in re.findall(r'\[Routes\] east (\d+\.\d+ .*)',(P/(key+'.log')).read_text(encoding='utf8'))]
    points=[(107.,-134.)]
    for t,x,z,h,g in rows:
        points.append((x,z))
        if x>=116.999:break
    def X(x):return 45+(x-107)*72
    def Y(z):return 123-(z+134)*72
    r=result[key]['east']
    tx=X(r['tree_x_m'])
    html+=f'<section><h2>{title}</h2><svg viewBox="0 0 810 183" role="img" aria-label="{title}，树在 {r["tree_x_m"]} 米处">'
    for x in range(107,118):
        html+=f'<path d="M{X(x)} 28V152" stroke="#e6ebe8"/><text x="{X(x)}" y="175" text-anchor="middle">{x}</text>'
    html+=f'<path d="M45 123H765" stroke="#98a6a1" stroke-dasharray="6 6"/><circle cx="{tx}" cy="123" r="21" fill="#f4dfc7"/><circle cx="{tx}" cy="123" r="7" fill="#bd6421"/>'
    html+='<polyline fill="none" stroke="#007d78" stroke-width="3" points="'+' '.join(f'{X(x):.2f},{Y(z):.2f}' for x,z in points)+'"/>'
    for x,z in points:
        html+=f'<circle class="sample" cx="{X(x)}" cy="{Y(z)}" r="4.6" fill="#007d78" stroke="white"><title>X {x:.3f} m，Z {z:.3f} m</title></circle>'
    html+=f'</svg><p>在树干位置 X = {r["tree_x_m"]} 米，单位偏离直线约 <b>{r["estimated_lateral_at_tree_m"]:.2f} 米</b>。在另一处 X = {r["other_x_m"]} 米，偏离约 {r["estimated_lateral_at_other_m"]:.2f} 米。</p></section>'
html+='<small>路线长均为 11.121 米。游戏每 0.25 秒采样一次，横向偏移按相邻位置线性插值。橙色图标仅标示树的位置。两轮各有六条路线，均抵达目标。</small></html>'
(P/'routes.html').write_text(html,encoding='utf8')
