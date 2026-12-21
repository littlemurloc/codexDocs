"""Add the three vault balances to the existing authorized numpad-8 branch only."""
import json
import sys
import y3_military_vault as v

TARGET = v.D / "trigger/游戏业务/作弊.json"
WORK = v.WORK / "numpad8"
SUB = 890282238
GRANTS = ((1, "寻宝券", 1000), (2, "遗物券", 100), (3, "军藏积分", 10000))


def branch(doc):
    sub = doc["sub_trigger"][str(SUB)]
    assert sub["trigger_name"] == "子触发器_33" and sub["condition"]
    action = sub["action"][0]
    assert action["action_type"] == "IF_THEN_ELSE" and action["enable"]
    cond, yes, _ = action["args_list"]
    [key] = cond["args_list"]
    assert key["condition_type"] == "PLAYER_KEY_IS_PRESSED"
    assert key["args_list"][1] == v.lit(200220, 72)
    return yes["args_list"]


def additions(doc):
    for name in ("刷新界面", "藏品兑换"):
        assert v.load(v.FD / f"军藏_{name}.json")["func_id"] == v.fid(name)
    v.p = v.ex(100025, "TRIGGER_PLAYER")
    v.n = v.Nodes(SUB)
    v.n.serial = max(o["element_id"] for o in v.walk(doc) if o.get("element_id", 0)//1000000 == SUB)
    steps = [v.grant(row, amount) for row, _, amount in GRANTS]
    preview = v.iff([v.eq(v.kv("弹窗"), 1), v.eq(v.kv("确认"), 1), v.eq(v.kv("页"), 2)],
                    [v.call("藏品兑换", 0)])
    steps.append(v.iff(v.n.cond("HAS_KV_ANY", v.p, v.T("军藏_开启")), [
        v.iff(v.eq(v.kv("开启"), 1), [v.call("刷新界面"), preview])]))
    steps.append(v.msg("军藏补给    " + "    ".join(f"{name} +{amount}" for _, name, amount in GRANTS)))
    assert v.n.serial < (SUB+1)*1000000
    return steps


def main():
    original = TARGET.read_bytes()
    doc = json.loads(original)
    actions = branch(doc)
    if v.fid("保存数值") in str(actions) or "军藏补给" in str(actions):
        raise ValueError("已有军藏发放动作，停止重复写入")
    assert v.encode(doc) == original
    actions.extend(additions(doc))
    result = v.encode(doc)
    before, after = WORK / "before.json", WORK / "after.json"
    if "--install" in sys.argv:
        if before.read_bytes() != original or after.read_bytes() != result:
            raise ValueError("工程内容或候选已变化")
        if list((v.P / "lock").glob("*.lock")):
            raise RuntimeError("请先保存并关闭 Y3")
        tmp = TARGET.with_suffix(".vault8.tmp")
        with tmp.open("xb") as stream:
            stream.write(result)
        if TARGET.read_bytes() != original or list((v.P / "lock").glob("*.lock")):
            raise RuntimeError("目标正在变化，未写入")
        tmp.replace(TARGET)
        assert TARGET.read_bytes() == result
    else:
        WORK.mkdir(parents=True, exist_ok=True)
        before.write_bytes(original)
        after.write_bytes(result)
        entry = {TARGET.relative_to(v.P).as_posix(): [v.sha(original), v.sha(result)]}
        (WORK / 'manifest.json').write_bytes(v.s.encode(entry))
    print(TARGET.name, v.sha(original), "->", v.sha(result))


if __name__ == "__main__":
    main()
