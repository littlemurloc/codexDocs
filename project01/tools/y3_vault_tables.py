"""Build offline map3 table candidates from the reviewed military vault workbook.

Only writes to the candidate directory in the workspace. Never installs tables,
registers groups, or writes to a live project. Excel must save formula caches.
"""
from collections import Counter
from decimal import Decimal
import argparse
import json
from pathlib import Path
from uuid import uuid5, NAMESPACE_URL

from openpyxl import load_workbook

BASE = Path(__file__).resolve().parents[1]
DEFAULT = BASE / "outputs/01a01c7f-a501-7090-89e1-19817902c1de/三国斗阵_军藏宝库数值配置策划案_v0.1.xlsx"
TARGET = BASE / "deliverables/军藏宝库-v01/tables"
GRADES = ["N", "R", "SR", "SSR", "UR"]


def require(ok, message):
    if not ok:
        raise ValueError(message)


def integer(x, scale=1):
    n = Decimal(str(x)) * scale
    require(n >= 0 and abs(n - round(n)) < Decimal("0.000001"), f"不支持的数值精度 {x}")
    return int(round(n))


def build(path):
    wb = load_workbook(path, read_only=True, data_only=True)
    sheets = {s.title: list(s.values) for s in wb}
    wb.close()
    tables = {}

    def row(name, number):
        return sheets[name][number - 1][1:]

    def table(name, fields, rows):
        spec = fields.split()
        headers = [x.split(":")[0] for x in spec]
        types = ["string" if x.endswith(":s") else "int" for x in spec]
        require(headers[0] == "key" and len(headers) == len(set(headers)), name)
        require(len({r[0] for r in rows}) == len(rows) and rows, name)
        data = [headers, types]
        for values in rows:
            require(len(values) == len(headers) and all(v is not None for v in values), name)
            data.append([str(integer(v)) if k == "int" else str(v) for v,k in zip(values,types)])
        name = "军藏_" + name
        tables[name] = dict(column_width={}, table_type=0,
                            tid=str(uuid5(NAMESPACE_URL, "ProjectMonster02/map3/tables/" + name)),
                            table_data=dict(column_desc={}, data=data, key=[0]))

    pools = []
    for i in range(3):
        p = row("宝箱概率", 6+i)
        rates = [integer(v, 10000) for v in row("宝箱概率",13+i)[1:6]]
        require(sum(rates)==10000 and p[11]=="有效" and p[3]==10*p[2], p)
        pools.append([i+1, p[0], p[1], p[2], p[3], p[4], p[5], integer(p[7],10000), *rates])
    require(pools[0][2]==0 and pools[1][2]<pools[2][2], "解锁顺序")
    table("宝箱池","key 名称:s 解锁总抽数 单抽券 十连券 每抽积分 保底抽数 保底UR万分比 N R SR SSR UR",pools)
    settings = [[g,*row("积分与节点",i+6)[1:4]] for i,g in enumerate(GRADES)]
    for i,(g,cap,price,refund) in enumerate(settings):
        require(row("积分与节点",i+6)[0]==g and cap>0 and price>refund, g)
    table("品质兑换","key:s 持有上限 兑换价 满级折算",settings)
    nodes=[]
    for i in range(4):
        n=row("积分与节点",i+16)
        require(n[6]=="有效",n)
        nodes.append([n[0],n[1],*n[3:6]])
    table("单池累计奖励","key 奖励积分 军需徽记:s 战功徽记:s 镇军徽记:s",nodes)

    scales=[100000,100000,100,100000]
    attrs=["hp_max","attack_phy","defense_phy","attack_speed"]
    caps=[[a,row("收藏加成",6+j)[0],scales[j],integer(row("收藏加成",6+j)[1],scales[j])] for j,a in enumerate(attrs)]
    table("属性上限","key:s 属性名:s 换算分母 上限整数",caps)
    items=[]
    index={p[1]:p[0] for p in pools}
    for i in range(36):
        c=row("藏品清单",6+i)
        require(c[0]==f"COL{i+1:03}" and c[3] in GRADES and c[1],c)
        fields=[integer(v,s) for v,s in zip(c[7:11],scales)]
        require(any(fields),c)
        items.append([c[0],c[1],index[c[2]],c[3],*fields])
    for p in pools:
        counts=Counter(c[3] for c in items if c[2]==p[0])
        require(sum(counts.values())==12 and counts["SSR"]>0 and bool(counts["UR"])==(p[0]==3),p)
        require(all(w==0 or counts[g] for g,w in zip(GRADES,p[8:])),p)
    table("藏品","key:s 名称:s 宝箱编号 品质:s 生命增量 物攻增量 护甲增量 攻速增量",items)

    weights=[list(row("遗物配置",6+i)[:2]) for i in range(4)]
    require([w[0] for w in weights]==GRADES[1:] and min(w[1] for w in weights)>0,"遗物分档")
    table("遗物品质","key:s 基础权重",weights)
    relics=[list(row("遗物名录",6+i)[:5]) for i in range(40)]
    require(Counter(r[2] for r in relics)=={g:10 for g in GRADES[1:]}, "遗物品质数量")
    require(all(r[0]==f"REL{i+1:03}" and r[4]>0 for i,r in enumerate(relics)), "遗物权重或编号")
    table("遗物","key:s 名称:s 品质:s 定位:s 档内权重",relics)
    slots=row("遗物配置",13)[1]
    divisor=row("关卡发券",24)[1]
    wins=row("关卡发券",25)[1]
    # The shipped v0.1 workbook predates the approved high-difficulty pacing change.
    if Path(path).resolve()==DEFAULT.resolve() and wins==4:
        wins=3
    require(1<=slots<=3 and divisor>=1 and wins>=1,"参数范围")
    table("规则","key:s 数值",[["携带槽数",slots],["高难每券胜场",wins],["遗物单抽券",1],["遗物效果开放",0],["历史记录笔数",50]])
    stages=[]
    for i in range(15):
        t=row("关卡发券",6+i)
        require(t[0]==f"N{i+1}" and t[9]=="有效" and t[2]==(t[1]+divisor-1)//divisor,t)
        stages.append([i+1,1,i+1,*t[2:7]])
    table("通关发券","key 关卡编号 难度 常规寻宝券 首通寻宝券 首通遗物券 三星遗物券 高难计次",stages)
    return tables


if __name__ == "__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("workbook",type=Path,nargs="?",default=DEFAULT)
    args=cli.parse_args()
    docs=build(args.workbook)
    TARGET.mkdir(parents=True,exist_ok=True)
    for name,doc in docs.items():
        f=TARGET/(name+".json")
        f.write_text(json.dumps(doc,ensure_ascii=False,indent=4)+"\n",encoding="utf8")
        print(name,len(doc["table_data"]["data"])-2)
