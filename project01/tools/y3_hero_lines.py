"""ProjectMonster02 单位台词表。build(doc) 返回副本；直接运行只读验证两图。"""

import argparse
import json
from copy import deepcopy
from pathlib import Path


MAPS = Path("D:/littl/testTempFile/ProjectMonster02/maps")
TID = "56ff0049-ccea-4672-bd79-e416002cfc96"
HEADER = ["key", "单位类型", "特写背景图", "出战台词", "被动军略台词",
          "主动军略台词", "击杀台词", "主动技能1台词", "主动技能2台词", "主动技能3台词"]
TYPES = ["int", "unit_type", "image"] + ["string"] * 7
TEMPLATES = {3: "冲啊~", 4: "队伍又强大了~", 5: "恭喜主公获一良计~"}

# 仅缺行的三人需要新背景：沿用本表近战、灵动、射手的现有特写资源。
NEW_BACKGROUNDS = {134264969: 134232859, 134219460: 134257470, 134276481: 134257392}

# 以单位类型关联，不用仆从编号或行号。姓名、出战、被动军略、主动军略、击杀、主动 1/2/3。
LINES = {
    134235305: ("吕布", "杀他个片甲不留~", "这才配随我出战！", "好计！头功归我！",
                "也敢称雄？", "一戟扫平！", "领头的，来战！", "取你首级！"),
    134230636: ("黄忠", "老夫还能冲", "这弓，又能多开一石！", "好眼力，正中要害！",
                "谁说老眼昏花？", "稳住，放！", "一箭穿到底！", "百步，也不饶你！"),
    134235416: ("吕蒙", "混在人群别露脸", "弟兄们，脚步轻多了。", "好，就照此瞒过他们。",
                "别惊动旁人。", "嘘，身后。", "还有第二刀。", "渡江，取将！"),
    134270097: ("张飞", "俺要冲第一个！", "这回可都跟得上俺了！", "哈哈，俺这就去办！",
                "还有哪个不服？", "来跟俺打！", "吃俺一矛，退！", "桥在俺脚下！"),
    134229701: ("赵云", "速速保护好主公~", "前后有应，进退无忧。", "云愿为此计开路！",
                "去路已清！", "枪出如龙！", "再杀个来回！", "莫慌，云来护你！"),
    134236938: ("夏侯惇", "首级当是我的", "这身骨头，越打越硬！", "诱他先动手？好！",
                "这笔血债，清了。", "迎面来，怕你不成！", "拔了箭，照样斩你！", "连本带利，还你！"),
    134245859: ("刘备", "照顾好大部队", "人心齐了，我便安心。", "此计能少折些弟兄。",
                "唉，何苦。", "撑住，握紧我的手。", "这一下，我替你挡。", "弟兄们，一个都不能少！"),
    134268516: ("诸葛亮", "三思而后行", "阵脚已稳，甚好。", "主公也算到了这一步？",
                "果不出所料。", "阵起，挫其锋芒。", "东风，借我一程！", "八门皆闭，定！"),
    134262145: ("司马懿", "急什么？让他先走。", "多一分胜算，再等。", "妙，留条活路给他看。",
                "等的就是你。", "我看见你了。", "心一乱，手便慢了。", "这局，到此为止。"),
    134232125: ("甘宁", "铃一响，锦帆到！", "弟兄们，胆儿肥了啊！", "好买卖，算我一份！",
                "这面旗，归我喽！", "听响，连着来！", "手抖了吧？", "最后一铳，送你！"),
    134267035: ("曹仁", "我在此处，便是城关。", "营垒又固一重。", "依计行事，后路我守。",
                "阵前已清。", "破阵？先过我！", "横戈，压住两翼！", "全军，合盾！"),
    134249908: ("典韦", "主公身前，给我留个位！", "两杆戟，越抡越顺！", "你们用计，我守门。",
                "谁还要往里闯？", "拿稳你的兵刃！", "双戟抡开了！", "拼了这条命！"),
    134235822: ("张辽", "八百人，随我出营！", "军威已振，敌胆先寒。", "好，趁他立足未稳！",
                "可还有人敢应声？", "突入中军！", "看谁还敢接应！", "胆已破，斩！"),
    134268301: ("马超", "西凉铁骑，跟紧我！", "马蹄越踏越齐了！", "好！正合骑军之利！",
                "尘土还没落呢。", "领兵的，看枪！", "一枪贯阵！", "追上你了！"),
    134260324: ("荀彧", "军中诸事，彧已理妥。", "令行如一，军心自安。", "此策可行，容彧拟令。",
                "祸患已除。", "先制其强。", "拨兵，护住伤将。", "同心除弊，进！"),
    134264969: ("太史慈", "战书已下，岂能失约！", "有诸君作证，我更无惧。", "计既定，慈必践诺！",
                "胜负已分，承让。", "接我双戟！", "甲破了，还战否？", "一招定胜负！"),
    134219460: ("孙尚香", "谁说我得守在后头？", "这下，哥哥也得让招！", "好主意，我来试头阵！",
                "这回看清了吧？", "看我飞剑！", "悬剑，齐落！", "三剑，归一！"),
    134276481: ("夏侯渊", "等军报？我先到了！", "又能多赶一程了。", "趁令未传，先他一步！",
                "慢了一步吧。", "盯紧此人！", "循印，贯阵！", "逃得过这一箭？"),
    134242131: ("许褚", "主公走哪，俺跟哪。", "嘿，这下更推不动俺了。", "计俺记下了，人俺护着。",
                "叫你别靠近！", "瞅哪儿？打俺！", "都给俺退开！", "一起上，俺扛得住！"),
    134260498: ("孙策", "这大江，容得下我！", "好儿郎，敢踏浪了！", "妙！就借这股浪头！",
                "江东又多一寸！", "迎浪劈开！", "横江，断流！", "接我霸王一击！"),
    134255426: ("孟获", "山里的弟兄，跟大王走！", "好气力，山都抬得动！", "这计好，回山摆酒！",
                "还敢来我山头？", "手上没劲了吧！", "儿郎们，使把劲！", "砸你个眼冒金星！"),
    134230459: ("大乔", "伞下还有地方，来吧。", "风再大，也站得稳了。", "听雨声，正是时候。",
                "雨声，轻了。", "细雨润伤，莫怕。", "骤雨，压低兵刃！", "伞下，护诸君平安！"),
    134249677: ("张郃", "阵无常形，听我调度。", "两翼已能互为掩护。", "此计留有变招，好。",
                "缺口在此。", "钉住他的脚！", "雁翼收拢，护弓手！", "一矢破阵心！"),
    134255270: ("祝融", "让路，火可不认人！", "这火，养得正旺！", "好呀，我来添把火。",
                "灰都留不住。", "送你一粒火种。", "挨这么近？正好！", "火起，烧个痛快！"),
    134256942: ("韩当", "老卒随我，新兵居中。", "听，弦声齐了。", "领命，老夫来照应后队。",
                "不必补箭了。", "射他持兵的手！", "齐射，截住来路！", "我来放箭，你们隐蔽！"),
    134274301: ("关羽", "关某请战！", "整军再战。", "此计甚妙。",
                "刀下休走！", "青龙回旋！", "抬头，看刀！", "连盾一并斩开！"),
    134287001: ("貂蝉", "且听妾身一曲。", "暗香已至。", "此计，正合我意。",
                "曲终人散。", "一线相牵。", "莫再向前。", "满城花开！"),
}


def _blank(value):
    return value is None or (isinstance(value, str) and not value.strip())


def _index(doc):
    table = doc.get("table_data", {})
    rows = table.get("data", [])
    if (doc.get("tid") != TID or table.get("key") != [0] or len(rows) < 2
            or rows[0][:10] != HEADER or rows[1][:10] != TYPES):
        raise ValueError("不是预期的单位台词表，或表结构已变")
    keys, units, empty = set(), {}, []
    for i, row in enumerate(rows[2:], 3):
        if not isinstance(row, list) or len(row) != len(rows[0]):
            raise ValueError(f"第 {i} 行宽度异常")
        if all(_blank(v) for v in row):
            empty.append(row)
            continue
        key, uid = row[:2]
        if not str(key).isdecimal() or int(key) in keys:
            raise ValueError(f"第 {i} 行 key 非法或重复: {key}")
        if type(uid) is not int or uid <= 0 or uid in units:
            raise ValueError(f"第 {i} 行单位类型非法或重复: {uid}")
        keys.add(int(key))
        units[uid] = row
    return units, empty, keys


def build(doc):
    """补齐已知英雄，保留自定义台词、额外行列、元数据和原始对象。"""
    result = deepcopy(doc)
    units, empty, keys = _index(result)
    missing = LINES.keys() - units.keys() - NEW_BACKGROUNDS.keys()
    if missing:
        raise ValueError(f"原有英雄行缺失，拒绝猜测背景图或重分配键: {sorted(missing)}")
    rows = result["table_data"]["data"]
    next_key = max(keys) + 1
    for uid, (name, *lines) in LINES.items():
        if uid not in units:
            if empty:
                row = empty.pop(0)
            else:
                row = [None] * len(rows[0])
                rows.append(row)
            row[:3] = [str(next_key), uid, NEW_BACKGROUNDS[uid]]
            next_key += 1
            units[uid] = row
        row = units[uid]
        for col, line in enumerate(lines, 3):
            value = row[col]
            if value is not None and not isinstance(value, str):
                raise ValueError(f"{name} 的 {HEADER[col]} 不是文本")
            if _blank(value) or value.strip() == TEMPLATES.get(col):
                row[col] = line
    return result


def _verify(folder):
    def read(name):
        return json.loads((folder / f"{name}.json").read_text(encoding="utf-8-sig"))

    roster = {r[1]: r[2] for r in read("仆从列表")["table_data"]["data"][2:] if r[1]}
    skills = {r[1]: r[2:5] for r in read("单位技能配置表")["table_data"]["data"][2:]
              if r[1] and r[0] != "玩家"}
    active = {r[1] for r in read("技能作用描述表")["table_data"]["data"][2:]
              if r[2] == "主动" and r[3]}
    if roster != {uid: data[0] for uid, data in LINES.items()} or skills.keys() != roster.keys():
        raise ValueError(f"{folder}: 英雄名单不符，请复核")
    for uid, ids in skills.items():
        if len(ids) != 3 or not active.issuperset(ids):
            raise ValueError(f"{roster[uid]} 主动技能配置或说明缺失")

    original = read("单位台词表")
    doc = deepcopy(original)
    result = build(doc)
    if doc != original or build(result) != result:
        raise ValueError("原表被修改或二次构建不一致")
    before = _index(original)[0]
    after = _index(result)[0]
    blanks = templates = kept = 0
    for uid, old in before.items():
        new = after[uid]
        if old[:3] != new[:3] or old[10:] != new[10:] or (uid not in LINES and old != new):
            raise ValueError(f"{uid} 非目标数据发生变化")
        if uid not in LINES:
            continue
        for col in range(3, 10):
            if _blank(old[col]):
                blanks += 1
            elif old[col].strip() == TEMPLATES.get(col):
                templates += 1
            elif new[col] == old[col]:
                kept += 1
            else:
                raise ValueError(f"{uid} 原句被改写: {old[col]}")
    lines = [after[uid][col] for uid in roster for col in range(3, 10)]
    if any(_blank(v) or v.strip() in TEMPLATES.values() for v in lines):
        raise ValueError("仍有空白或模板")
    added = len(roster.keys() - before.keys())
    print(f"{folder}: {len(roster)} 人，补空 {blanks}，替换模板 {templates}，保留 {kept}，"
          f"新增 {added} 行/{added * 7} 句，共 {len(lines)} 句，"
          f"重复 {len(lines) - len(set(lines))}，最长 {max(map(len, lines))} 字符")
    return {uid: after[uid][3:10] for uid in roster}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="只读验证 map3 与 EntryMap 单位台词表")
    parser.add_argument("--maps", type=Path, default=MAPS, help="项目 maps 目录")
    root = parser.parse_args().maps
    if _verify(root / "map3/tables") != _verify(root / "EntryMap/tables"):
        raise SystemExit("两图补齐后的台词不同，请分别审阅")
