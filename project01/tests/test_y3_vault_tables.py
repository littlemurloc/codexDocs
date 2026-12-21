"""Offline acceptance cases for the vault configuration. These do not launch Y3."""
from collections import Counter
from pathlib import Path
import json
import unittest

DIR = Path(__file__).resolve().parents[1] / "deliverables" / "军藏宝库-v01" / "tables"


def table(name):
    obj = json.loads((DIR / ("军藏_" + name + ".json")).read_text(encoding="utf8"))
    fields, types, *rows = obj["table_data"]["data"]
    result = {}
    for row in rows:
        values = [int(x) if t == "int" else x for t, x in zip(types, row, strict=True)]
        if values[0] in result:
            raise ValueError("duplicate key")
        result[values[0]] = dict(zip(fields, values, strict=True))
    return result


pools = table("宝箱池")
quality = table("品质兑换")
items = table("藏品")
relics = table("遗物")
weights = table("遗物品质")
milestones = table("单池累计奖励")
rules = {k:r["数值"] for k,r in table("规则").items()}


def draw(pool, tickets, counts, bag, picks):
    # Replay preselected drops so boundary conditions are deterministic.
    cost = pools[pool]["单抽券" if len(picks)==1 else "十连券"]
    if len(picks) not in (1,10) or tickets < cost or sum(counts.values()) < pools[pool]["解锁总抽数"]:
        raise ValueError("unavailable")
    seen,owned=counts.copy(),bag.copy()
    score=0
    for item in picks:
        if items[item]["宝箱编号"]!=pool:
            raise ValueError("wrong pool")
        rule=quality[items[item]["品质"]]
        if owned[item] >= rule["持有上限"]:
            score += rule["满级折算"]
        else:
            owned[item]+=1
        score += pools[pool]["每抽积分"]
        seen[pool]+=1
        if seen[pool] in milestones:
            score += milestones[seen[pool]]["奖励积分"]
    return tickets-cost,seen,owned,score


def rates(owned):
    available = Counter()
    for k,r in relics.items():
        if k not in owned:
            available[r["品质"]]+=r["档内权重"]
    total=sum(weights[g]["基础权重"] for g in available)
    return {k:weights[r["品质"]]["基础权重"]/total*r["档内权重"]/available[r["品质"]]
            for k,r in relics.items() if k not in owned}


def valid_slots(slots,owned):
    ids=[i for i in slots if i]
    return len(slots)==rules["携带槽数"] and len(ids)==len(set(ids)) and set(ids)<=set(relics)&owned


class VaultCases(unittest.TestCase):
    def test_first_chapter(self):
        rows=table("通关发券").values()
        self.assertEqual(sum(x["常规寻宝券"]+x["首通寻宝券"] for x in rows),134)
        wins=sum(x["高难计次"] for x in rows)
        per=rules["高难每券胜场"]
        fixed=sum(x["首通遗物券"]+x["三星遗物券"] for x in rows)
        self.assertEqual((fixed+wins//per,(len(relics)-fixed)*per-wins),(24,46))

    def test_valid_pools(self):
        for k,p in pools.items():
            self.assertEqual(sum(p[g] for g in quality),10000)
            grades=Counter(i["品质"] for i in items.values() if i["宝箱编号"]==k)
            self.assertEqual(sum(grades.values()),12)
            self.assertTrue(all(grades[g] or not p[g] for g in quality))
            self.assertTrue(grades["SSR"] and (not p["保底UR万分比"] or grades["UR"]))
            self.assertEqual(bool(grades["UR"]),k==3)

    def test_ten(self):
        first=Counter({1:29})
        tickets,counts,_,pts=draw(1,10,first,Counter(),["COL001"]*8+["COL011"]*2)
        self.assertEqual((tickets,counts[1],counts[2],pts),(0,39,0,220))
        self.assertEqual([k for k,p in pools.items() if p["解锁总抽数"]<=sum(counts.values())],[1,2])

    def test_result_panel(self):
        batch=[f"COL{i:03}" for i in (11,2,1,3,4,5,2,6,1,8)]
        _,_,owned,score=draw(1,16,Counter({1:42}),Counter(COL001=8),batch)
        self.assertEqual((owned["COL001"],score),(8,106))

    def test_failing_transaction(self):
        counts,bag=Counter({1:29}),Counter()
        for pool,tickets,picks in [(1,9,["COL001"]*10),(2,1,["COL013"]),(1,10,["COL001"]*9+["COL013"])]:
            with self.assertRaises(ValueError):
                draw(pool,tickets,counts,bag,picks)
        self.assertEqual((counts[1],sum(bag.values())),(29,0))

    def test_exchange(self):
        pts=sum(count*pools[k]["每抽积分"]+sum(r["奖励积分"] for n,r in milestones.items() if n<=count)
                for k,count in [(1,30),(2,70)])
        seal=items["COL035"]
        self.assertEqual((pts,pts-quality[seal["品质"]]["兑换价"]),(1520,320))
        self.assertEqual([seal[a+"增量"] for a in ["生命","物攻","护甲","攻速"]],[240,180,6,120])

    def test_full(self):
        caps=table("属性上限")
        for a,key in zip(["生命","物攻","护甲","攻速"],["hp_max","attack_phy","defense_phy","attack_speed"]):
            v=sum(i[a+"增量"]*quality[i["品质"]]["持有上限"] for i in items.values())
            self.assertGreaterEqual(v,caps[key]["上限整数"])

    def test_relic_draw(self):
        left=rates({k for k,r in relics.items() if r["品质"]=="R"})
        self.assertAlmostEqual(sum(left.values()),1)
        self.assertEqual(len(left),30)
        self.assertEqual(rates(set(relics)-{"REL018"}),{"REL018":1})
        self.assertEqual(rates(set(relics)),{})
        self.assertEqual(rules["遗物效果开放"],0)

    def test_three_slots(self):
        ids={"REL001","REL015","REL018"}
        self.assertTrue(valid_slots(["REL001","REL015",None],ids))
        self.assertTrue(valid_slots(["REL001","REL015","REL018"],ids))
        self.assertFalse(valid_slots(["REL001","REL015","REL001"],ids))
        self.assertFalse(valid_slots(["REL001","REL015","REL019"],ids))


if __name__=="__main__":
    unittest.main()
