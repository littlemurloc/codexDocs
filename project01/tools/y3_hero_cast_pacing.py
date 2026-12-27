"""Build the automatic cast pacing pilot from unmodified, installed skill ECAs."""
import json
from copy import deepcopy
from pathlib import Path

from y3_diaochan import action, arg, branch, check, valid_unit, actor, assign
from y3_hero_repair_p1_shared import walk

PROJECT = Path("D:/littl/testTempFile/ProjectMonster02")
HEROES = {
    134232125: (134235613, 134244603, 134266021),
    134260498: (134283924, 134283926, 134283928),
}
DELAY = {key: wait for group in HEROES.values() for key, wait in zip(group, (0, 3, 6))}
OBTAIN, CAST = "1959489540", "893440004"
ROUND = "装备战斗场次序号"  # Incremented on entry to phase 2, including same-wave retries.
CONTACT, LAST = "自动施法_接敌场次", "自动施法_间隔场次"
OPENING, LOCK = "自动施法_接敌窗口", "自动施法_动作间隔"
HANDLE, OK, NEW = "节奏_短计时", "节奏_可下令", "节奏_新接敌"
RESERVE, INTERVAL = .5, 2.0


def need(ok, message):
    if not ok:
        raise ValueError(message)


def seq_of(doc, kind):
    path, = [path for path, n in walk(doc) if n.get("action_type") == kind and n["enable"]]
    for item in path[:-1]:
        doc = doc[item]
    return doc, path[-1]


def declare(doc, tid, typ, name, default):
    data, lens, order = doc["trigger_dict"][tid]["var_data"]
    local = doc["local_variable"][tid]
    need(name not in order and name not in local["variable_length_dict"], name)
    for values, lengths in [(data, lens), (local["variable_dict"], local["variable_length_dict"])]:
        values.setdefault(typ, {})[name] = default
        lengths[name] = 0
    order.append(name)


def variable(typ, name, local=True):
    return {"__tuple__": True, "items": [typ, name]+(["local"] if local else [])}


def flag(name, value):
    return action("SET_VARIABLE", 0, arg(100030, 1, variable("BOOLEAN", name)), arg(100001, 1, value))


def yes(name):
    return check("BOOL_COMPARE", arg(100001, "VARIABLE", variable("BOOLEAN", name)),
                 arg(100035, 1, "=="), arg(100001, 1, True))


def unit():
    return arg(100006, "ABILITY_OWNER")


def text(key):
    return arg(100003, 1, key)


def battle():
    return arg(100002, 6, variable("INTEGER", ROUND, False))


def same_round(key):
    return check("FLOAT_COMPARE", arg(100002, "GET_INTEGER_KV", unit(), text(key)),
                 arg(100015, 1, "=="), battle())


def has(key):
    return check("HAS_KV_ANY", unit(), text(key))


def start(key, epoch, seconds):
    # Empty, bounded timers: no delayed callback can clear the next cast's lock.
    handle = arg(100181, "VARIABLE", variable("NEW_TIMER", HANDLE))
    timer = action("RUN_ONCE_TIMER", 0, handle, arg(100000, 1, float(seconds)), arg(100022, 1))
    timer["local_var"] = {"__tuple__": True, "items": [{}, {}]}
    return [timer, action("SET_ENTITY_KV", 0, unit(), text(key), deepcopy(handle)),
            action("SET_ENTITY_KV", 0, unit(), text(epoch), battle())]


def block_while(key, limit):
    timer = arg(100181, "GET_NEW_TIMER_KV", unit(), text(key))
    running = check("FLOAT_COMPARE", arg(100000, "GET_TIMER_REMAINING_TIME", timer),
                    arg(100015, 1, ">"), arg(100000, 1, float(limit)))
    return branch([check("TYPE_IS_EXIST", timer)], [branch([running], [flag(OK, False)])])


def attempt(key, target, command):
    # First eligible enemy in any ready skill's range starts one window for this hero.
    steps = [
        flag(NEW, True),
        branch([has(CONTACT)], [branch([same_round(CONTACT)], [flag(NEW, False)])]),
        branch([yes(NEW)], start(OPENING, CONTACT, 6)),
        flag(OK, True),
    ]
    if DELAY[key]:
        steps.append(branch([has(OPENING)], [block_while(OPENING, 6-DELAY[key])]))
    steps.extend([
        branch([has(LAST), has(LOCK)], [branch([same_round(LAST)], [block_while(LOCK, 0)])]),
        # Reserve before issuing the order; the actual SP_END replaces this short lease.
        branch([yes(OK)], [*start(LOCK, LAST, RESERVE), command]),
    ])
    return valid_unit(unit(), [valid_unit(target, steps, enemy_of=unit())])


def patch(source, key):
    doc = deepcopy(source)
    auto, cast = [doc["trigger_dict"][tid] for tid in (OBTAIN, CAST)]
    for tid, event in [(OBTAIN, "ABILITY_OBTAIN"), (CAST, "ABILITY_SP_END")]:
        trigger = doc["trigger_dict"][tid]
        need(trigger["enabled"] and trigger["event"][0]["event_type"] == event, event)
        declare(doc, tid, "NEW_TIMER", HANDLE, -1)
    for name in (NEW, OK):
        declare(doc, OBTAIN, "BOOLEAN", name, False)
    need("ABILITY_CD_LEFT_TIME" in str(auto) and "自动施法" in str(auto), "auto checks")
    if key in HEROES[134232125]:
        # Gan Ning's old scan could retain an enemy after it left cast range.
        seq, i = seq_of(auto, "PICK_UNIT_DO_ACTION")
        seq.insert(i, assign("目标单位", arg(100006, "NONE_UNIT")))
    seq, i = seq_of(auto, "UNIT_RELEASE_COMMAND")
    command = seq[i]
    use = command["args_list"][1]
    target = arg(100006, 11, actor("目标单位"))
    if key == 134283926:
        need(use["op_arg_enable"][0] and use["op_arg"][0] == arg(100004, "UNIT_ENTITY_POINT", target),
             "Sun Ce casts the fan at a point")
    else:
        need(use["op_arg_enable"][2] and use["op_arg"][2] == target, "unit target required")
    seq[i] = attempt(key, target, command)

    # The original, valid execution path plays the animation once, not once per bullet.
    seq, i = seq_of(cast, "PLAY_ANIMATION")
    seq[i:i] = start(LOCK, LAST, INTERVAL)
    first = key*1000000+960000
    ids = iter(range(first, first+1000))
    for _, n in walk(doc):
        if n.get("element_id") == 0:
            n["element_id"] = next(ids)
    all_ids = [n["element_id"] for _, n in walk(doc) if "element_id" in n]
    need(len(set(all_ids)) == len(all_ids), "duplicate IDs")
    return doc


def dumps(doc):
    return json.dumps(doc, indent=4, separators=(", ", ": ")).replace("\n", "\r\n").encode()


def build(root):
    base = root/"maps/map3"
    rows = json.loads((base/"tables/单位技能配置表.json").read_bytes())["table_data"]["data"]
    need({r[1]: tuple(r[2:5]) for r in rows if r[1] in HEROES} == HEROES, "skill slots")
    need(ROUND in json.loads((base/"globaltriggervariable.json").read_bytes())["variable_dict"]["INTEGER"], ROUND)
    files = {}
    for key in DELAY:
        rel = f"maps/map3/ability/{key}.json"
        raw = (root/rel).read_bytes()
        doc = json.loads(raw)
        need(dumps(doc) == raw, rel)
        files[rel] = dumps(patch(doc, key))
    return files
