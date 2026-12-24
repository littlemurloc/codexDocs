"""Read-only developer roster checks. No account access or project writes."""
import argparse
import json
import os
from pathlib import Path

from y3_hero_repair_p1_shared import walk

ROOT = Path(os.environ.get("Y3_PROJECT", "D:/littl/testTempFile/ProjectMonster02"))
MAP = ROOT / "maps/map3"
TARGET = MAP / "global_trigger/trigger/游戏业务/读取存档.json"
ARCHIVE = ROOT / "archive/init_tables/configPlayerPartnerRecord.json"
ROSTER = MAP / "tables/仆从列表.json"
SWITCH = "开发版_全武将补齐_上线关闭"
FIRST_PICK = MAP / "global_trigger/trigger/关卡初始化内容/universe04.json"
PIN_SWITCH = "开发版_指定免费首将_上线关闭"
FLOORS = {"是否解锁": True, "当前升星进度": 6, "当前伙伴素材额度": 1000}


def require(ok, what):
    if not ok:
        raise ValueError(what)


def player_actions(doc):
    pick = doc["action"][0]
    require(doc["trigger_id"] == 338411653 and doc["valid"] and doc["enabled"]
            and pick["action_type"] == "PICK_PLAYER_DO_ACTION" and pick["enable"], "read-save trigger")
    return pick["args_list"][1]["args_list"]


def verify(new):
    ids = [n["element_id"] for _, n in walk(new) if "element_id" in n]
    require(len(ids) == len(set(ids)), "duplicate element")
    actions = player_actions(new)
    gate, = [a for a in actions if SWITCH in str(a)]
    loop, = gate["args_list"][1]["args_list"]
    checks = loop["args_list"][1]["args_list"]
    require(loop["enable"] and len(checks) == 3, "expected three guards")
    require(not any("REMOVE" in n.get("action_type", "") for _, n in walk(gate)), "destructive action")
    for src in (ARCHIVE, ROSTER):
        rows = json.loads(src.read_bytes())["table_data"]["data"]
        keys = {r[0]: r[1] for r in rows[2:] if r[0]}
        if src == ARCHIVE:
            registry = keys
        else:
            require(keys == registry and keys["27"] == 134287001, "mismatched roster")
    print(len(keys), "heroes; archive keys matched; unique IDs; full candidate verified")


def check_release():
    doc = json.loads(TARGET.read_bytes())
    active = doc["var_data"][0].get("BOOLEAN", {}).get(SWITCH, False)
    rows = json.loads(ARCHIVE.read_bytes())["table_data"]["data"]
    presets = [r[0] for r in rows[2:] if r[0] and (int(r[7]) >= 6 or int(r[8]) >= 1000)]
    print("development switch:", active, "initial rows with test-level presets:", presets)
    recruit = json.loads(FIRST_PICK.read_bytes())["sub_trigger"]["1124561667"]
    pinned = recruit["var_data"][0]["BOOLEAN"].get(PIN_SWITCH, False)
    print("development first pick:", pinned)
    if active or presets or pinned:
        raise SystemExit("Release blocked: review development grants, first pick and account defaults.")


if __name__ == "__main__":
    commands = {"verify": lambda: verify(json.loads(TARGET.read_bytes())), "check-release": check_release}
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=commands)
    commands[parser.parse_args().command]()
