"""Diaochan skill definitions and original pre-VFX ECA builder; not a release installer."""

from __future__ import annotations

import hashlib
import itertools
import json
from copy import deepcopy
from dataclasses import dataclass
from pathlib import Path

from y3_core_batch import action, arg, condition, find_action, new_language_key, read_json
from y3_xuchu_six import add_description


ROOT = Path(__file__).resolve().parents[1]
HERO, MATERIAL, CORE = 134287001, 134287002, 134287003
THREAD = 134287004
WEAK, HASTE, CHARM = 134287005, 134287006, 134287007
DISARM, CONTROL_IMMUNITY = 201362637, 134256597
RED_LINE, GOLD_PULSE, IMPACT = 134219714, 134222803, 102619
STATUS_FX = {WEAK: 134270808, HASTE: 134275793, CHARM: 134244360}
SKILLS = tuple(range(134287011, 134287017))
EMPTY, ARCHER, RANGED = 134255698, 134281982, 134270652
BASE, BASE_ITEM = 134230459, 134243609
ID = "27"
ARCHIVE = "archive/init_tables/configPlayerPartnerRecord.json"
MAP = "maps/map3/"



@dataclass(frozen=True)
class Skill:
    name: str
    description: str
    icon: int
    cooldown: int
    reach: int
    kv: dict[str, float]


DESIGN = (
    Skill("牵丝引", "攻击600内敌人及其450内另一敌人，各造成120%攻击的法术伤害。2星起结线6秒，单敌自缚。冷却8秒。",
          107037, 8, 600, {"伤害系数": 1.2, "副目标半径": 450, "连线时长": 6}),
    Skill("离间计", "连线一端普攻击中，另一端受60%攻击的法术伤害。每端间隔0.5秒，共4次。自缚时反噬自身。",
          107038, 0, 0, {"反噬系数": 0.6, "每端间隔": 0.5, "反噬上限": 4}),
    Skill("闭月羞花", "900内生命比例最低的友方队长低于半血时，使其350内最多3名敌人禁攻1.5秒、攻击降低20%持续4秒。首领免疫禁攻。冷却12秒。",
          107039, 12, 900, {"触发血线": 0.5, "范围半径": 350, "目标上限": 3, "禁攻时长": 1.5,
                            "减攻比例": 20, "减攻时长": 4}),
    Skill("暗香浮动", "反噬触发时，自身和本队存活弓兵攻速提高20%，持续3秒，重复触发刷新时间。",
          107041, 0, 0, {"攻速提升": 20, "增益时长": 3}),
    Skill("倾城之舞", "选择800内敌人更密集的离心端点，对其350内最多5名敌人造成180%攻击的法术伤害，使其受到的反噬提高50%，持续6秒。冷却16秒。",
          107040, 16, 800, {"伤害系数": 1.8, "范围半径": 350, "目标上限": 5,
                            "反噬加成": 0.5, "倾城时长": 6}),
    Skill("红颜祸水", "第4次反噬后断弦，对存活的连接目标造成150%攻击的法术伤害，每端250内最多2名其他敌人受到80%攻击的法术伤害。每人只受一次。",
          107042, 0, 0, {"断弦系数": 1.5, "溅射系数": 0.8, "范围半径": 250, "每端附带上限": 2}),
)


def rekey(eca, key):
    """Element IDs are global; local subtrigger references are scoped to this object."""
    group = eca["trigger_group_info"][0]
    group.update(key=key, name=str(key))
    seq = itertools.count(key * 1000000 + 1)

    def visit(obj):
        if isinstance(obj, list):
            for item in obj:
                visit(item)
        elif isinstance(obj, dict):
            if "element_id" in obj:
                obj["element_id"] = next(seq)
            for item in obj.values():
                visit(item)

    for trigger in eca["trigger_dict"].values():
        trigger["group_id"] = key
        visit(trigger)
    return eca


def skill_events(source, key, spec, fx):
    """Keep only native level/obtain structure; never inherit a different hero's handlers."""
    data = deepcopy(source)
    triggers = data["trigger_dict"]
    group, = data["trigger_group_info"]
    for tid, trig in list(triggers.items()):
        event = trig["event"][0]["event_type"]
        if event not in ("ABILITY_OBTAIN", "ABILITY_LEVEL_CHANGED"):
            del triggers[tid]
            del data["local_variable"][tid]
    group["group"] = [g for g in group["group"] if str(g["items"][0]) in triggers]
    data.update(variable_dict={}, variable_group_info=[], variable_length_dict={})
    events = {t["event"][0]["event_type"]: t for t in triggers.values()}
    obtain = events["ABILITY_OBTAIN"]
    proto = next(a for a in obtain["action"] if isinstance(a, dict) and a.get("action_type") == "SET_ENTITY_KV")
    if proto["args_list"][0]["sub_type"] != "CUR_ABILITY":
        raise ValueError("unexpected KV owner")
    obtain["action"] = []
    for name, value in spec.kv.items():
        setter = deepcopy(proto)
        setter["args_list"][1]["args_list"] = [name]
        setter["args_list"][2]["args_list"] = [float(value)]
        obtain["action"].append(setter)
    level = events["ABILITY_LEVEL_CHANGED"]
    switch, = [a for a in level["action"] if a.get("action_type") == "SWITCH"]
    level["action"] = [switch]
    for case in switch["args_list"][1]["args_list"]:
        actions = case["args_list"][1]["args_list"]
        if actions[-1]["action_type"] != "BREAK_LOOP":
            raise ValueError("unexpected level branch")
        actions[:] = deepcopy(obtain["action"]) + [actions[-1]]
    if key in SKILLS[::2]:
        attach_active(data, source, SKILLS.index(key)+1, fx)
    return rekey(json.loads(json.dumps(data)), key)


def branch(checks, yes, no=()):
    # A shared expression can appear in several branches; each node needs its own ID.
    return deepcopy(action("IF_THEN_ELSE", 0, arg(100021, 1, *checks),
                           arg(100022, 1, *yes), arg(100022, 1, *no)))


def check(kind, *args):
    return condition(kind, 0, *args)


def num(value):
    return arg(100000, 1, float(value))


def compare(a, op, b):
    return check("FLOAT_COMPARE", a, arg(100015, 1, op), b)


def calc(a, op, b):
    return arg(100000, "ARITHMETIC_OPERATION", a, arg(100017, 1, op), b)


def unit_var(name):
    return arg(100006, 11, actor(name))


def unit_check(a, op, b):
    return check("UNIT_COMPARE", a, arg(100035, 1, op), b)


def in_reach(owner, unit):
    reach = arg(100000, "GET_ABILITY_FLOAT_ATTR", arg(100014, "CUR_ABILITY"), arg(100078, 1, "ability_cast_range"))
    return compare(arg(100000, "GET_POINTS_DIS", point(owner), point(unit)), "<=", reach)


def get(entity, name):
    return arg(100000, "GET_FLOAT_KV", entity, arg(100003, 1, name))


def apply_buff(unit, key, owner, skill, duration):
    node = action("ADD_MODIFIER", 0, unit, arg(100046, 1, key))
    node.update(op_arg=[owner, skill, duration, None, None, None],
                op_arg_enable=[True, True, True, False, False, False])
    return node


def declare_units(data, names):
    for name in names:
        data["variable_dict"]["UNIT_ENTITY"][name] = 0
        data["variable_length_dict"][name] = 0
        data["variable_group_info"].append({"__tuple__": True, "items": [name, name]})


def point(unit):
    return arg(100004, "UNIT_ENTITY_POINT", unit)


def tag(unit, name):
    return check("UNIT_HAS_TAG", unit, arg(100003, 1, name))


def valid_unit(unit, yes, no=(), *, enemy_of=None):
    available = [check("IS_UNIT_ALIVE", unit)]
    if enemy_of:
        available.append(check("IS_ENEMY", unit, enemy_of))
    live = branch(available, [branch([tag(unit, "已死亡")], no, yes)], no)
    return branch([check("TYPE_IS_EXIST", unit)], [live], no)


def actor(name, kind="UNIT_ENTITY"):
    return {"__tuple__": True, "items": [kind, name, "actor"]}


def assign(name, unit):
    return action("SET_VARIABLE", 0, arg(100030, 1, actor(name)), unit)


def kv(name):
    return arg(100000, "GET_FLOAT_KV", arg(100014, "CUR_ABILITY"), arg(100003, 1, name))


def modifier(owner, key):
    return arg(100076, "GET_LAST_MODIFIER_INSTANCE", owner, arg(100046, 1, key))


def passive(owner, star):
    return arg(100014, "GET_ABILITY_BY_AID", owner, arg(100182, 1, 2), arg(100039, 1, SKILLS[star-1]))


def put(entity, key, value):
    return action("SET_ENTITY_KV", 0, entity, arg(100003, 1, key), value)


def remove_thread(owner):
    old = modifier(owner, THREAD)
    return branch([check("TYPE_IS_EXIST", old)], [action("REMOVE_BUFF_INS", 0, old)])


def core_events(template):
    """The wave reset removes the core. A late loss must not erase a newer core's link."""
    data = deepcopy(template)
    ids = {t["event"][0]["event_type"]: k for k, t in data["trigger_dict"].items()}
    keep = [ids["LOSS_MODIFIER"], ids["MODIFIER_LAYER_CHANGE"]]
    data["trigger_dict"] = {k: data["trigger_dict"][k] for k in keep}
    data["local_variable"] = {k: data["local_variable"][k] for k in keep}
    group = data["trigger_group_info"][0]
    group["group"] = [g for g in group["group"] if str(g["items"][0]) in keep]
    data.update(trigger_group_info=[group], variable_dict={}, variable_group_info=[], variable_length_dict={})
    change = data["trigger_dict"][ids["MODIFIER_LAYER_CHANGE"]]
    refresh = find_action(change, "CALL_TRIGGER_FUNC")
    if refresh["args_list"][0]["sub_type"] != "4dfeaa39752111f1851e19023354d96d":
        raise ValueError("unexpected stack UI callback")
    change["action"] = [refresh]
    t = data["trigger_dict"][ids["LOSS_MODIFIER"]]
    owner = arg(100006, "MODIFIER_OWNER")
    active = modifier(owner, CORE)
    same = check("MODIFIER_COMPARE", active, arg(100035, 1, "=="), arg(100076, "CUR_MODIFIER"))
    t["condition"] = []
    t["action"] = [branch([check("TYPE_IS_EXIST", owner)], [
        branch([check("TYPE_IS_EXIST", active)], [branch([same], [remove_thread(owner)])],
               [remove_thread(owner)])
    ])]
    return rekey(data, CORE)


def open_thread(template, owner, primary, extra):
    # Hand off endpoints on the caster, never on the enemies shared with other casters.
    attach = deepcopy(template)
    attach["args_list"] = [owner, arg(100046, 1, THREAD)]
    attach["op_arg"][:3] = [owner, arg(100014, "CUR_ABILITY"), kv("连线时长")]
    # Never write NONE_UNIT into an entity KV. An absent end must not reuse an old one.
    handoff = []
    for name, unit in (("主端", primary), ("副端", extra)):
        handoff.append(valid_unit(unit, [
            put(owner, "离心"+name, unit), put(owner, name+"有效", arg(100000, 1, 1.0))
        ], [put(owner, name+"有效", arg(100000, 1, 0.0))], enemy_of=owner))
    return branch([check("TYPE_IS_EXIST", passive(owner, 2))], [
        branch([check("TYPE_IS_EXIST", modifier(owner, CORE))], [
            remove_thread(owner),
            *handoff, valid_unit(primary, [attach], [valid_unit(extra, [attach], enemy_of=owner)], enemy_of=owner)
        ])
    ])


def area(template, center, radius, actions, owner, friendly=False):
    scan = deepcopy(template)
    group = scan["args_list"][0]
    group["args_list"] = [point(center), arg(100211, "CONST_CIRCULAR_SHAPE", radius)]
    player = arg(100025, "OWNER_PLAYER", owner)
    group["op_arg"][0] = player if friendly else arg(100027, "PLAYER_ENEMY", player)
    scan["args_list"][1] = arg(100022, 1, *actions)
    return scan


def select_target(template, center, radius, name, exclude=(), *, caster=None, storage=None):
    selected = arg(100006, "FOR_EACH_SELECTED_UNIT")
    owner = caster or arg(100006, "ABILITY_OWNER")
    store = storage or arg(100014, "CUR_ABILITY")
    distance = arg(100000, "GET_POINTS_DIS", point(center), point(selected))

    def remember(value):
        return put(store, "候选距离", value)

    def accept(score):
        better = compare(score, "<", get(store, "候选距离"))
        return branch([better], [assign(name, selected), remember(score)])

    # The penalty exceeds both search radii. Within a class keep the nearest unit.
    priority = check("OR", arg(100021, 1, *(tag(selected, t) for t in ("仆从伙伴", "阵型队长", "BOSS"))))
    # Both regular archer templates also carry JY单位. Bow captains match priority above.
    elite = [tag(selected, "JY单位"), check("BOOL_NOT", arg(100001, "UNIT_HAS_TAG", selected, arg(100003, 1, "弓兵")))]
    score = calc(distance, "+", num(1000))
    pick = branch([priority], [accept(distance)], [branch(elite, [accept(distance)], [accept(score)])])
    if exclude:
        pick = branch([unit_check(selected, "!=", u) for u in exclude], [pick])
    scan = area(template, center, radius, [valid_unit(selected, [pick], enemy_of=owner)], owner)
    return [assign(name, arg(100006, "NONE_UNIT")), remember(num(99999)), scan]


class Effects:
    """Build visuals from native map3 nodes. No combat decision reads a visual handle."""

    def __init__(self, load, proto):
        source = load(MAP + "modifier/134254363.json")
        self.link = find_action(source, "SET_VARIABLE")
        self.remove = find_action(source, "REMOVE_LINK_SFX")
        if self.link["args_list"][1]["sub_type"] != "CREATE_LINK_SFX_FROM_UNIT_TO_UNIT":
            raise ValueError("link template changed")
        self.pulse = find_action(load(MAP + "ability/134231070.json"), "CREATE_LINK_SFX_FROM_UNIT_TO_UNIT1")
        self.point = find_action(proto, "CREATE_SFX_ON_POINT_NEW")
        self.status = {}
        for key, template in ((WEAK, 134256265), (HASTE, 134254769), (CHARM, 134226507)):
            node = find_action(load(MAP + f"modifier/{template}.json"), "CREATE_SFX_ON_UNIT_3")
            if not node["enable"] or node["args_list"][0]["args_list"] != [STATUS_FX[key]]:
                raise ValueError("map3 status template changed")
            self.status[key] = node

    @staticmethod
    def handle():
        return arg(100202, 4, actor("离心红线", "LINK_SFX_ENTITY"))

    @staticmethod
    def ends(key, a, b):
        return [arg(100191, 1, key), a, arg(100003, 1, "hit_point"), b, arg(100003, 1, "hit_point")]

    def tie(self, a, b):
        node = deepcopy(self.link)
        node["args_list"][0] = self.handle()
        node["args_list"][1]["args_list"] = self.ends(RED_LINE, a, b)
        return node

    def cut(self):
        node = deepcopy(self.remove)
        node["args_list"][0] = self.handle()
        current = arg(100076, "CUR_MODIFIER")
        return branch([compare(get(current, "已牵线"), "==", num(1))], [
            put(current, "已牵线", num(0)),
            branch([check("TYPE_IS_EXIST", self.handle())], [node])
        ])

    def transfer(self, a, b):
        node = deepcopy(self.pulse)
        node["args_list"] = self.ends(GOLD_PULSE, a, b)
        node["op_arg"][0] = num(0.22)
        node["op_arg"][6] = num(0.55)
        return node

    def flash(self, unit, scale, duration):
        node = deepcopy(self.point)
        node["args_list"] = [arg(100066, 1, IMPACT), point(unit)]
        node["op_arg"][3] = num(duration)
        node["op_arg"][7:10] = [num(scale) for _ in range(3)]
        return node

    def badge(self, key, unit):
        node = deepcopy(self.status[key])
        node["args_list"][1] = unit
        return node


def attach_active(data, source, star, fx):
    """Reuse map3's native command, action-state check, animation lookup and timer lifecycle."""
    src = deepcopy(source)
    for field in ("variable_dict", "variable_length_dict", "variable_group_info", "trigger_group_info"):
        data[field] = src[field]
    declare_units(data, ["副目标"])
    for tid, t in src["trigger_dict"].items():
        if tid not in data["trigger_dict"]:
            data["trigger_dict"][tid] = t
            data["local_variable"][tid] = src["local_variable"][tid]
    events = {t["event"][0]["event_type"]: t for t in data["trigger_dict"].values()}
    owner = arg(100006, "ABILITY_OWNER")
    primary = arg(100006, 11, actor("目标单位"))
    extra = arg(100006, 11, actor("副目标"))
    timer = find_action(src, "RUN_LOOP_TIMER")
    gate = timer["args_list"][3]["args_list"][0]
    exists, ready, combat, auto, state, alive = gate["args_list"][0]["args_list"]
    if exists["condition_type"] != "TYPE_IS_EXIST" or alive["condition_type"] != "IS_UNIT_ALIVE":
        raise ValueError("autocast template changed")
    scan = find_action(timer, "PICK_UNIT_DO_ACTION")
    reach = scan["args_list"][0]["args_list"][1]["args_list"][0]
    command = find_action(timer, "UNIT_RELEASE_COMMAND")
    if star == 3:
        search = protect_search(scan, owner, reach, primary, command)
    elif star == 5:
        search = dance_search(scan, owner, reach, primary, command)
    else:
        search = select_target(scan, owner, reach, "目标单位")
        search.append(valid_unit(primary, [command], enemy_of=owner))
    timer["args_list"][3] = arg(100022, 1, branch([exists], [
        branch([ready, combat], [valid_unit(owner, [branch([auto, state], search)])])
    ]))
    for event in ("ABILITY_OBTAIN", "ABILITY_LEVEL_CHANGED"):
        raw = next(t for t in src["trigger_dict"].values() if t["event"][0]["event_type"] == event)
        anim = deepcopy(next(a for a in raw["action"] if a.get("action_type") == "SET_VARIABLE"))
        anim["args_list"][1]["args_list"][1]["args_list"] = [f"技能0{(star+1)//2}"]
        events[event]["action"].append(anim)
    events["ABILITY_OBTAIN"]["action"].append(timer)
    events["ABILITY_LOSE"]["action"] = [find_action(src, "DELETE_TIMER"),
        *([branch([check("TYPE_IS_EXIST", owner)], [remove_thread(owner)])] if star == 1 else []),
        assign("目标单位", arg(100006, "NONE_UNIT")), assign("副目标", arg(100006, "NONE_UNIT"))]
    cast = events["ABILITY_SP_END"]
    if star != 1:
        cast["action"] = area_cast(data, star, cast, scan, owner, primary, exists, combat, fx)
        return
    damage = find_action(cast, "APPLY_DAMAGE")

    def hit(target):
        deal = deepcopy(damage)
        deal["args_list"][2] = target
        return [fx.flash(target, 0.55, 0.48), deal]

    # Select both endpoints before primary damage. A kill can synchronously end the wave.
    body = select_target(scan, primary, kv("副目标半径"), "副目标", [primary])
    body.extend([find_action(cast, "PLAY_ANIMATION"), *hit(primary)])
    body.append(branch([exists], [branch([combat], [
        valid_unit(owner, [valid_unit(extra, hit(extra), enemy_of=owner)])
    ])]))
    link = open_thread(find_action(cast, "ADD_MODIFIER"), owner, primary, extra)
    body.append(branch([exists], [branch([combat], [valid_unit(owner, [link])])]))
    refund = [find_action(cast, "IMMEDIATELY_CLEAR_CD")]
    target = arg(100006, "GET_ABILITY_TARGET_UNIT_FROM_EVENT")
    cast["action"] = [branch([combat], [valid_unit(owner, [
        branch([check("TYPE_IS_EXIST", target)], [assign("目标单位", target)]),
        valid_unit(primary, [branch([in_reach(owner, primary)], body, refund)], refund, enemy_of=owner)
    ])])]


def health(unit):
    maximum = arg(100000, "GET_UNIT_ATTR", unit, arg(100301, 1, "ATTR_RESULT"), arg(100042, 1, "hp_max"))
    return maximum, calc(arg(100000, "GET_HP_CUR", unit), "/", maximum)


def count_near(scan, center, owner):
    skill = arg(100014, "CUR_ABILITY")
    unit = arg(100006, "FOR_EACH_SELECTED_UNIT")
    inc = put(skill, "附近人数", calc(kv("附近人数"), "+", num(1)))
    return [put(skill, "附近人数", num(0)), area(scan, center, kv("范围半径"),
            [valid_unit(unit, [inc], enemy_of=owner)], owner)]


def protect_search(scan, owner, reach, primary, command):
    skill = arg(100014, "CUR_ABILITY")
    unit = arg(100006, "FOR_EACH_SELECTED_UNIT")
    maximum, ratio = health(unit)
    captain = check("OR", arg(100021, 1, tag(unit, "仆从伙伴"), tag(unit, "阵型队长"), unit_check(unit, "==", owner)))
    choose = branch([captain, check("IS_ALLY", unit, owner), compare(maximum, ">", num(0))], [
        branch([compare(ratio, "<", kv("最低血线"))], [assign("目标单位", unit), put(skill, "最低血线", ratio)])
    ])
    return [assign("目标单位", arg(100006, "NONE_UNIT")), put(skill, "最低血线", kv("触发血线")),
            area(scan, owner, reach, [valid_unit(unit, [choose])], owner, friendly=True),
            valid_unit(primary, [*count_near(scan, primary, owner),
                       branch([compare(kv("附近人数"), ">", num(0))], [command])])]


def dance_search(scan, owner, reach, primary, command):
    link = modifier(owner, THREAD)
    skill = arg(100014, "CUR_ABILITY")
    best = kv("最多人数")
    search = [put(skill, "最多人数", num(0))]
    for name in ("主端", "副端"):
        unit = arg(100006, "GET_UNIT_ENTITY_KV", link, arg(100003, 1, name))
        within = compare(arg(100000, "GET_POINTS_DIS", point(owner), point(unit)), "<=", reach)
        choose = branch([within], [*count_near(scan, unit, owner),
            branch([compare(kv("附近人数"), ">", best)], [
                assign("目标单位", unit), put(skill, "最多人数", kv("附近人数"))
            ])])
        search.append(branch([compare(get(link, name+"已绑定"), "==", num(1))],
                             [valid_unit(unit, [choose], enemy_of=owner)]))
    search.append(valid_unit(primary, [put(skill, "本次连线", link), command], enemy_of=owner))
    return [assign("目标单位", arg(100006, "NONE_UNIT")), branch([check("TYPE_IS_EXIST", link)], search)]


def area_cast(data, star, cast, scan, owner, primary, exists, combat, fx):
    skill = arg(100014, "CUR_ABILITY")
    refund = [find_action(cast, "IMMEDIATELY_CLEAR_CD")]
    animation = find_action(cast, "PLAY_ANIMATION")
    damage = find_action(cast, "APPLY_DAMAGE")
    effect = fx.flash(primary, 1.15, 0.85) if star == 3 else fx.flash(primary, 1.5, 1.05)
    names = ["范围目标"+str(i+1) for i in range(DESIGN[star-1].kv["目标上限"])]
    declare_units(data, names)
    chosen = []
    body = []
    link = modifier(owner, THREAD)
    # Fix the roster before any hit. A synchronous death may invalidate the centre.
    for i, name in enumerate(names):
        unit = unit_var(name)
        pick = select_target(scan, primary, kv("范围半径"), name, chosen)
        if star == 5 and i == 0:
            pick = [assign(name, primary)]
        if star == 5 and i == 1:
            prefer = [assign(name, arg(100006, "NONE_UNIT"))]
            for end in ("主端", "副端"):
                peer = arg(100006, "GET_UNIT_ENTITY_KV", link, arg(100003, 1, end))
                near = compare(arg(100000, "GET_POINTS_DIS", point(primary), point(peer)), "<=", kv("范围半径"))
                prefer.append(branch([compare(get(link, end+"已绑定"), "==", num(1))], [
                    valid_unit(peer, [branch([unit_check(peer, "!=", primary), near], [assign(name, peer)])],
                               enemy_of=owner)]))
            pick = [*prefer, branch([check("TYPE_IS_EXIST", unit)], [], pick)]
        body.extend(pick)
        chosen.append(unit)
    hits = [animation]
    if star == 3:
        hits.append(branch([unit_check(owner, "!=", primary)], [fx.transfer(owner, primary)]))
    hits.append(effect)
    for i, unit in enumerate(chosen):
        if star == 3:
            immune = check("OR", arg(100021, 1, tag(unit, "BOSS"), tag(unit, "免疫控制"),
                                      check("TYPE_IS_EXIST", modifier(unit, CONTROL_IMMUNITY))))
            actions = [branch([tag(unit, "免疫减益")], [], [
                branch([immune], [], [apply_buff(unit, DISARM, owner, skill, kv("禁攻时长"))]),
                apply_buff(unit, WEAK, owner, skill, kv("减攻时长")),
                branch([check("TYPE_IS_EXIST", modifier(unit, WEAK))], [fx.badge(WEAK, unit)])])]
        else:
            deal = deepcopy(damage)
            deal["args_list"][2] = unit
            actions = [branch([tag(unit, "免疫减益")], [], [
                       apply_buff(unit, CHARM, owner, skill, kv("倾城时长")),
                       branch([check("TYPE_IS_EXIST", modifier(unit, CHARM))], [fx.badge(CHARM, unit)])]), deal]
            if i:
                actions.insert(0, fx.flash(unit, 0.34, 0.38))
        hits.append(branch([exists, combat], [valid_unit(owner, [
            branch([compare(num(i), "<", kv("目标上限"))], [valid_unit(unit, actions, enemy_of=owner)])
        ])]))
    body.append(valid_unit(chosen[0], hits, refund, enemy_of=owner))
    if star == 3:
        maximum, ratio = health(primary)
        body = [branch([check("IS_ALLY", primary, owner), compare(maximum, ">", num(0))], [
            branch([compare(ratio, "<", kv("触发血线"))], body, refund)], refund)]
    else:
        saved = arg(100076, "GET_MODIFIER_ENTITY_KV", skill, arg(100003, 1, "本次连线"))
        body = [branch([check("TYPE_IS_EXIST", link), check("IS_ENEMY", primary, owner)], [
            branch([check("MODIFIER_COMPARE", link, arg(100035, 1, "=="), saved)], body, refund)], refund)]
    target = arg(100006, "GET_ABILITY_TARGET_UNIT_FROM_EVENT")
    # A delayed command must still refer to the ally/endpoint chosen by this cast.
    accept = branch([unit_check(target, "==", primary), in_reach(owner, target)], body, refund)
    return [branch([combat], [valid_unit(owner, [valid_unit(target, [accept], refund)])])]


def attribute_events(source, key):
    data = deepcopy(source)
    data.update(variable_dict={}, variable_group_info=[], variable_length_dict={})
    current = arg(100076, "CUR_MODIFIER")
    skill = arg(100014, "RELATED_ABILITY", current)
    change = find_action(data, "ADD_MODIFIER_OWNER_ATTR")
    clear = find_action(data, "CLEAR_MODIFIER_OWNER_ATTR")
    if key == HASTE:
        change["args_list"][1] = arg(100042, 1, "attack_speed")
        change["args_list"][3] = get(skill, "攻速提升")
    elif key != WEAK:
        raise ValueError(key)
    for t in data["trigger_dict"].values():
        if t["event"][0]["event_type"] == "OBTAIN_MODIFIER":
            t["action"] = [branch([check("TYPE_IS_EXIST", skill)], [change])]
        else:
            t["action"] = [clear]
    return rekey(data, key)


def fragrance(owner, fx):
    skill = passive(owner, 4)
    squad = arg(100003, 1, "带领小队")
    unit = arg(100006, "FOR_EACH_SELECTED_UNIT")

    def buff(target):
        return apply_buff(target, HASTE, owner, skill, get(skill, "增益时长"))

    member = branch([tag(unit, "弓兵"), check("IS_ALLY", unit, owner)], [
        branch([tag(unit, "召唤物")], [], [buff(unit)])
    ])
    each = action("PICK_UNIT_DO_ACTION", 0, arg(100026, "GET_UNIT_GROUP_KV", owner, squad),
                  arg(100022, 1, valid_unit(unit, [member])))
    return branch([check("TYPE_IS_EXIST", skill)], [
        branch([check("TYPE_IS_EXIST", modifier(owner, HASTE))], [], [fx.badge(HASTE, owner)]),
        buff(owner), branch([check("HAS_KV_ANY", owner, squad)], [each])
    ])


def shatter(owner, current, attack, combat, scan, fx):
    skill = passive(owner, 6)
    ends = [unit_var(name) for name in ("主端", "副端")]
    exclude = list(ends)
    radius = get(skill, "范围半径")
    select, splash = [], []

    def strike(unit, name):
        deal = deepcopy(attack)
        deal["args_list"][:3] = [owner, skill, unit]
        deal["args_list"][4]["args_list"][0]["args_list"][0] = owner
        deal["args_list"][4]["args_list"][2] = get(skill, name)
        flash = fx.flash(unit, 1.05, 0.55) if name == "断弦系数" else fx.flash(unit, 0.36, 0.3)
        return branch([combat, check("TYPE_IS_EXIST", current), check("TYPE_IS_EXIST", skill)], [
            valid_unit(owner, [valid_unit(unit, [flash, deal], enemy_of=owner)])
        ])

    for i, end in enumerate(ends):
        picks = []
        for j in range(DESIGN[5].kv["每端附带上限"]):
            name = f"断弦{i+1}_{j+1}"
            unit = unit_var(name)
            select.append(assign(name, arg(100006, "NONE_UNIT")))
            picks.append(branch([compare(num(j), "<", get(skill, "每端附带上限"))],
                                select_target(scan, end, radius, name, exclude, caster=owner, storage=current)))
            exclude.append(unit)
            splash.append(strike(unit, "溅射系数"))
        select.append(valid_unit(end, picks, enemy_of=owner))
    return branch([combat, check("TYPE_IS_EXIST", skill)], [
        valid_unit(owner, [*select, *(strike(end, "断弦系数") for end in ends), *splash])
    ])


def thread_events(template, attack, combat, scan, fx):
    """A temporary modifier on the caster owns both registrations and the shared counter."""
    data = deepcopy(template)
    triggers = data["trigger_dict"]
    obtain, loss, sub = "1485688834", "594665475", "1418035204"
    hit = triggers[sub]
    data["trigger_dict"] = {k: triggers[k] for k in (obtain, loss)}
    data["local_variable"] = {k: data["local_variable"][k] for k in (obtain, loss)}
    group = data["trigger_group_info"][0]
    group["group"] = [g for g in group["group"] if str(g["items"][0]) in (obtain, loss)]
    data["trigger_group_info"] = [group]
    data["variable_dict"] = {"DYNAMIC_TRIGGER_INSTANCE": {"主端监听": 0, "副端监听": 0},
                             "LINK_SFX_ENTITY": {"离心红线": 0},
                             "UNIT_ENTITY": {"主端": 0, "副端": 0, "反噬目标": 0},
                             "MODIFIER_ENTITY": {"本波离心": 0}}
    data["variable_dict"]["DYNAMIC_TRIGGER_INSTANCE"].update({"主端阵亡": 0, "副端阵亡": 0})
    names = [n for variables in data["variable_dict"].values() for n in variables]
    data["variable_group_info"] = [{"__tuple__": True, "items": [n, n]} for n in names]
    data["variable_length_dict"] = dict.fromkeys(names, 0)
    declare_units(data, [f"断弦{i}_{j+1}" for i in (1, 2) for j in range(DESIGN[5].kv["每端附带上限"])])
    owner, current = arg(100006, "MODIFIER_OWNER"), arg(100076, "CUR_MODIFIER")
    core = modifier(owner, CORE)
    snapshot = arg(100076, 11, actor("本波离心", "MODIFIER_ENTITY"))
    skill = passive(owner, 2)

    def setting(name):
        return arg(100000, "GET_FLOAT_KV", skill, arg(100003, 1, name))

    def number(name):
        return arg(100000, "GET_FLOAT_KV", current, arg(100003, 1, name))

    def same(a, b):
        return check("MODIFIER_COMPARE", a, arg(100035, 1, "=="), b)

    zero, one = arg(100000, 1, 0.0), arg(100000, 1, 1.0)
    count = number("已反噬")
    gain = [action("SET_VARIABLE", 0, arg(100030, 1, actor("本波离心", "MODIFIER_ENTITY")), core),
            put(current, "已反噬", zero), put(current, "已牵线", zero)]
    cleanup = [fx.cut()]
    now = arg(100000, "GET_BUFF_TIME", current)
    def listener(tid, name, handle, event):
        trigger = deepcopy(hit)
        trigger.update(trigger_id=tid, trigger_name=handle)
        data["trigger_dict"][str(tid)] = trigger
        data["trigger_group_info"].append({"__tuple__": True, "items": [tid, trigger["trigger_name"]]})
        data["local_variable"][str(tid)] = deepcopy(data["local_variable"][obtain])
        register = trigger["sub_trigger_owner_set_var_action"]["args_list"]
        register[0]["args_list"] = [actor(handle, "DYNAMIC_TRIGGER_INSTANCE")]
        register[1]["args_list"][0]["args_list"] = [tid]
        trigger["event"][0]["args_list"] = [unit_var(name), arg(100007, 1, event)]
        return trigger, register[0]

    deaths = []
    for index, (name, other) in enumerate((("主端", "副端"), ("副端", "主端"))):
        tid = int(sub) + index
        source, peer = unit_var(name), unit_var(other)
        trigger, handle = listener(tid, name, name+"监听", "ET_UNIT_HURT_OTHER")
        death, death_handle = listener(tid+2, name, name+"阵亡", "ET_UNIT_DIE")
        death["condition"] = []
        death["action"] = [branch([check("TYPE_IS_EXIST", current)], [fx.cut()])]
        deaths.append(tid+2)
        trigger["condition"] = [check("GET_IS_NORMAL_HIT_FROM_EVENT")]
        flag = arg(100000, "GET_FLOAT_KV", owner, arg(100003, 1, name+"有效"))
        gain.extend([branch([compare(flag, "==", one)], [
                         assign(name, arg(100006, "GET_UNIT_ENTITY_KV", owner, arg(100003, 1, "离心"+name))),
                         put(owner, name+"有效", zero)
                     ], [assign(name, arg(100006, "NONE_UNIT"))]),
                     put(current, name+"已绑定", zero)])
        cleanup.append(branch([compare(number(name+"已绑定"), "==", one)],
                              [action("UNREG_TRIGGER", 0, handle)]))
        cleanup.append(branch([compare(number("已监听阵亡"), "==", one)],
                              [action("UNREG_TRIGGER", 0, death_handle)]))

        target = arg(100006, 11, actor("反噬目标"))
        deal = deepcopy(attack)
        deal["args_list"][:3] = [owner, skill, target]
        deal["args_list"][4]["args_list"][0]["args_list"][0] = owner
        deal["args_list"][4]["args_list"][2] = setting("反噬系数")
        enhanced = deepcopy(deal)
        enhanced["args_list"][4]["args_list"][2] = calc(setting("反噬系数"), "*",
                                                        calc(one, "+", number("倾城加成")))
        charm = modifier(target, CHARM)
        related = arg(100014, "RELATED_ABILITY", charm)
        boost = branch([check("TYPE_IS_EXIST", charm)], [
            branch([check("TYPE_IS_EXIST", related)], [
                put(current, "倾城加成", get(related, "反噬加成")), enhanced
            ], [deal])
        ], [deal])
        # Lock this hit before dealing damage, which may synchronously remove the link.
        last = number(name+"时刻")
        gap = setting("每端间隔")
        spaced = check("OR", arg(100021, 1, compare(calc(now, "-", last), ">=", gap),
                                  compare(calc(last, "-", now), ">=", gap)))
        respond = [valid_unit(peer, [assign("反噬目标", peer)], [assign("反噬目标", source)], enemy_of=owner),
                   put(current, name+"时刻", now), put(current, "已反噬", calc(count, "+", one)),
                   action("ADD_BUFF_STACK", 0, core, arg(100002, 1, 1)),
                   branch([unit_check(source, "!=", target)], [fx.transfer(source, target)], [fx.cut()]),
                   fx.flash(target, 0.45, 0.3), fragrance(owner, fx), boost,
                   branch([check("TYPE_IS_EXIST", current)], [
                       branch([check("TYPE_IS_EXIST", skill), same(modifier(owner, THREAD), current)], [
                           branch([compare(count, ">=", setting("反噬上限"))],
                                  [fx.cut(), shatter(owner, current, attack, combat, scan, fx),
                                   branch([check("TYPE_IS_EXIST", current)], [action("REMOVE_BUFF_INS", 0, current)])])
                       ])
                   ])]
        allowed = branch([spaced, compare(count, "<", setting("反噬上限"))], respond)
        live = branch([check("TYPE_IS_EXIST", core), check("TYPE_IS_EXIST", skill)], [
            branch([same(core, snapshot), same(modifier(owner, THREAD), current)], [
                valid_unit(source, [allowed], enemy_of=owner)
            ])
        ])
        trigger["action"] = [branch([combat], [valid_unit(owner, [live])])]

    # Snapshot both ends before registering. Invalid/dead endpoints get no listener.
    for i, name in enumerate(("主端", "副端")):
        endpoint = arg(100006, 11, actor(name))
        gain.append(valid_unit(endpoint, [put(current, name, endpoint), put(current, name+"时刻", num(-100)),
                                        int(sub)+i, put(current, name+"已绑定", one)], enemy_of=owner))
    gain.append(put(current, "已监听阵亡", zero))
    gain.append(branch([compare(number(end+"已绑定"), "==", one) for end in ("主端", "副端")], [
        fx.tie(unit_var("主端"), unit_var("副端")), put(current, "已牵线", one),
        *deaths, put(current, "已监听阵亡", one)
    ]))
    triggers[obtain]["action"] = gain
    # Public bar = core stacks - 1. Never reset a replacement link's UI on late loss.
    active = modifier(owner, THREAD)
    reset = action("SET_BUFF_STACK", 0, core, arg(100002, 1, 1))
    cleanup.append(branch([check("TYPE_IS_EXIST", owner)], [
        branch([check("TYPE_IS_EXIST", core)], [
            branch([same(core, snapshot)], [
                branch([check("TYPE_IS_EXIST", active)], [branch([same(active, current)], [reset])], [reset])
            ])
        ])
    ]))
    triggers[loss]["action"] = cleanup
    # The two instances share expression templates, never mutable node identities.
    return rekey(json.loads(json.dumps(data)), THREAD)


def insert(rows, values):
    if any(r[0] is not None and str(r[0]) == str(values[0]) for r in rows[2:]):
        raise ValueError(f"duplicate key {values[0]}")
    if len(values) > len(rows[0]):
        raise ValueError("table too narrow")
    row = next((r for r in rows[2:] if all(x is None for x in r)), None)
    if row is None:
        row = [None] * len(rows[0])
        rows.append(row)
    row[:len(values)] = values
    return row


def register(folder, keys, sibling, child=None):
    dest = folder["d"][str(sibling)]["items"][0]
    if child:
        parent, _, _, _ = next(f["items"] for f in folder["f"] if f["items"][2] == dest)
        siblings = [f["items"] for f in folder["f"] if f["items"][0] == parent]
        dest = f"diaochan{keys[0]}"
        if any(f[3] == child for f in siblings) or any(f["items"][2] == dest for f in folder["f"]):
            raise ValueError("ability folder already present")
        folder["f"].append({"__tuple__": True, "items": [parent, max(f[1] for f in siblings)+1, dest, child]})
    positions = [d["items"][1] for d in folder["d"].values() if d["items"][0] == dest]
    for index, key in enumerate(keys, max(positions, default=-1)+1):
        if str(key) in folder["d"]:
            raise ValueError(f"object already registered: {key}")
        folder["d"][str(key)] = {"__tuple__": True, "items": [dest, index]}


def candidate(project):
    files, hashes = {}, {}

    def load(path):
        raw = (project / path).read_bytes()
        hashes[path] = hashlib.sha256(raw).hexdigest()
        return json.loads(raw)

    def edit(path):
        if path not in files:
            files[path] = load(path)
        return files[path]

    def rows(name):
        return edit(MAP + "tables/" + name + ".json")["table_data"]["data"]

    def new(path, value):
        path = MAP + path
        if (project / path).exists() or path in files:
            raise ValueError(f"refusing to replace {path}")
        files[path] = value

    lang = edit(MAP + "zhlanguage.json")

    def text_key(text):
        key = new_language_key(lang, 2038100000)
        lang[str(key)] = text
        return key

    def object_from(kind, source, key, name, description):
        path = "editor_table/" + kind + "/"
        obj = load(MAP + path + str(source) + ".json")
        desc = text_key(description)
        obj.update(_ref_=key, key=key, uid=str(key), name=text_key(name), desc=desc, description=desc)
        new(path + str(key) + ".json", obj)
        return obj

    roster = rows("仆从列表")
    if any(r[2] == "貂蝉" or r[1] == HERO for r in roster):
        raise ValueError("hero already registered")
    unit = object_from("editorunit", BASE, HERO, "貂蝉", "<html><body><p>群雄 · 远程法术干扰，推荐后排。以离心线牵连敌人，借敌人普攻反噬另一端。</p></body></html>")
    unit.update(model=200805, icon=107043, mini_map_icon=107043, attack_range=6)
    unit["tags"]["items"] = ["仆从伙伴", "群雄"]
    for k, v in {"头像": 107041, "队伍小兵类型": ARCHER, "默认普攻类型": RANGED}.items():
        unit["kv"][k]["value"] = v
    item = object_from("editoritem", BASE_ITEM, MATERIAL, "貂蝉", "<html><body><p>貂蝉 升星材料</p></body></html>")
    item["icon"] = 107042
    new(f"unit/{HERO}.json", rekey(load(MAP + f"unit/{BASE}.json"), HERO))
    insert(roster, [ID, HERO, "貂蝉", "3", "true", MATERIAL, "0", "1", "0", "生产系", "貂蝉"])
    for name in ("单位列表", "仆从升星属性提升表", "仆从升星消耗表"):
        data = rows(name)
        base, = [r for r in data[2:] if BASE in r]
        prefix = ["10027", "1", HERO, "貂蝉", str(HERO)] if name == "单位列表" else [ID, HERO]
        insert(data, prefix + base[len(prefix):])
    insert(edit(ARCHIVE)["table_data"]["data"], [ID, HERO, "3", "弓兵", "true", "false", "-1", "1", "0"])
    for name, start, fields in (
        ("角色类型对应动作模组表", 2, None),
        ("单位台词表", 3, ["且听妾身一曲。", "暗香已至。", "此计，正合我意。", "曲终人散。", "一线相牵。", "莫再向前。", "满城花开！"]),
    ):
        data = rows(name)
        base, = [r for r in data[2:] if r[1] == BASE]
        key = str(max(int(r[0]) for r in data[2:] if r[0] is not None)+1)
        insert(data, [key, HERO] + base[2:start] + (fields or base[start:]))
    slots = insert(rows("单位技能配置表"), ["貂蝉", HERO, *SKILLS[::2], EMPTY, *SKILLS[1::2], EMPTY])
    insert(rows("技能特有循环机制表"), [ID, CORE, SKILLS[1], 0, 0])
    core = object_from("modifierall", 134284046, CORE, "离心", "红线两端共用4次反噬，单端存活时转为自缚。")
    core.update(suffix="貂蝉", layer_max=DESIGN[1].kv["反噬上限"]+1, modifier_icon=107038)
    proto = load(MAP + "ability/134284042.json")
    damage = find_action(proto, "APPLY_DAMAGE")
    if damage["op_arg_enable"][3]:
        raise ValueError("damage template already plays a hit effect")
    damage["op_arg"][3] = None
    fx = Effects(load, proto)
    thread = object_from("modifierall", 134284046, THREAD, "离心线", "普攻击中反噬另一端，剩余一端时反噬自身。")
    thread.update(suffix="貂蝉", layer_max=1, show_on_ui=False, modifier_icon=107038)
    gate = find_action(proto, "RUN_LOOP_TIMER")["args_list"][3]["args_list"][0]
    listener_template = load(MAP + "modifier/134283902.json")
    new(f"modifier/{CORE}.json", core_events(listener_template))
    new(f"modifier/{THREAD}.json", thread_events(listener_template,
        damage, gate["args_list"][0]["args_list"][2],
        find_action(proto, "PICK_UNIT_DO_ACTION"), fx))
    attr_template = load(MAP + "modifier/134284047.json")
    haste_template = load(MAP + "editor_table/modifierall/134284057.json")
    disarm = load(MAP + f"modifier/{DISARM}.json")
    for op in ("ADD_STATE", "REMOVE_STATE"):
        state = find_action(disarm, op)
        if not state or not state["enable"] or state["args_list"][1]["args_list"] != [2]:
            raise ValueError("map3 disarm state changed")
    load(MAP + f"editor_table/modifierall/{CONTROL_IMMUNITY}.json")
    for key, name, desc, icon in (
        (WEAK, "闭月", "攻击力降低20%。", 107039),
        (HASTE, "暗香", "攻击速度提高20%，再次触发刷新持续时间。", 107041),
        (CHARM, "倾城", "受到离间计反噬伤害提高50%。", 107040)
    ):
        buff = object_from("modifierall", 134284046, key, name, desc)
        buff.update(suffix="貂蝉", layer_max=1, modifier_icon=icon, modifier_effect=2 if key == HASTE else 3,
                    layer_change_of_cover=1, same_origin_cover=False, time_change_of_cover=2)
        if key == HASTE:
            for field in ("modifier_cover_type", "layer_change_of_cover", "same_origin_cover", "time_change_of_cover"):
                buff[field] = haste_template[field]
        if key != CHARM:
            new(f"modifier/{key}.json", attribute_events(attr_template, key))
    for slot in (2, 3, 4, 6, 7, 8):
        key = slots[slot]
        spec = DESIGN[SKILLS.index(key)]
        active = slot < 5
        ability = object_from("abilityall", 134284042 if active else 134284041, key, spec.name, spec.description)
        ability.update(suffix="貂蝉", ability_icon=spec.icon)
        if active:
            ability["ability_cast_range"]["items"] = [str(spec.reach/100)]
            radius = spec.kv["副目标半径" if key == SKILLS[0] else "范围半径"]
            ability["ability_damage_range"]["items"] = [str(radius/100)]
            ability["cold_down_time"]["items"] = [str(float(spec.cooldown))]
        if key == SKILLS[2]:
            ally = load(MAP + "editor_table/abilityall/134228529.json")
            ability["filter_condition_camp"] = ally["filter_condition_camp"]
        kv = next(iter(ability["kv"].values()))
        ability["kv"] = {k: dict(kv, key=k, value=float(v), sort=i) for i, (k, v) in enumerate(spec.kv.items())}
        new(f"ability/{key}.json", skill_events(proto, key, spec, fx))
        add_description(edit(MAP + "tables/技能作用描述表.json"), key, "主动" if active else "被动", spec.description)
    qun, = [r[1] for r in roster if r[2] == "祝融"]
    for suffix, keys, sibling, child in (
        ("editor_unit", [HERO], qun, None), ("editor_item", [MATERIAL], BASE_ITEM, None),
        ("ability_all", SKILLS, 134284040, "貂蝉"), ("modifier_all", [CORE], 134284046, None),
        ("modifier_all", [THREAD, WEAK, HASTE, CHARM], 134284047, "貂蝉"),
    ):
        register(edit(MAP + "editor/folderinfo/folderinfo_" + suffix + ".json"), keys, sibling, child)
    return files, hashes
