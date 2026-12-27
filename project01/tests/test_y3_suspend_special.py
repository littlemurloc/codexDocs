"""Read real map files by default. --candidate tests the exact pending overlay."""
import json
from pathlib import Path
import re
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import y3_suspend_special as release

ROOT = release.PROJECT
GAME = release.LIVE
CANDIDATE = "--candidate" in sys.argv
SOURCE = release.STAGE if CANDIDATE else GAME
RECEIPT = "ab75c078f7d95e73fe2e86d729a050cddd9188ab3ee7323f30c6ca6e2afa2bea"
IDS = (134264096, 134251949, 134237798, 134277652)
LABELS = ("雷电弹射", "浮游炮", "能量光束", "火炮覆盖")
TABLE = "b1606840-cd0d-4064-8558-c307074491fd"
GRANT = "3cbb92549e1111f0a8bcefd9d118806d"
PREVIEW = "ce9785d89d6211f0b6af559256f90a1d"


def read(path):
    return json.loads(path.read_bytes())


def nodes(value, live=False):
    if isinstance(value, list):
        for child in value:
            yield from nodes(child, live)
    elif isinstance(value, dict):
        if live and value.get("enable") is False:
            return
        yield value
        for child in value.values():
            yield from nodes(child, live)


def forbidden(doc):
    # Traverse even unregistered sub-triggers: only a disabled action cuts a branch.
    for x in nodes(doc, live=True):
        if x.get("arg_type") == 100247 and x.get("args_list") == [18]:
            yield "save 18"
        if x.get("sub_type") in (GRANT, PREVIEW) or x.get("args_list") == [TABLE]:
            yield "call/table"


class Suspension(unittest.TestCase):
    def test_ui(self):
        ui = read(SOURCE / release.UI)
        text = str(ui)
        for key in ("特殊能力", *LABELS, "'副切页2按钮_0'", "奇策页竖线"):
            self.assertFalse(key in text, key)
        self.assertTrue("'成就副切页2按钮_0'" in text)
        node = ui
        for name in ("安全区主界面", "主界面切页", "切页伙伴内容", "副界面切页"):
            node, = [x for x in node["children"] if x["name"] == name]
        button, page = node["children"]
        self.assertEqual(node["item_list"], [[button["uid"], page["uid"]]])
        self.assertEqual(button["normal_text"]["items"][0], "武将")
        self.assertEqual(button["event_list"][0]["name"], "副切页1按钮_0")
        self.assertTrue(button["event_list"][0]["enabled"])
        marker, = [n for n in page["children"] if n["name"] == "武将页签高亮"]
        self.assertFalse(marker["swallow_touches"])
        for x in (button, marker):
            self.assertEqual(x["pos_data"]["items"][:3], [900, 895, 50])
            self.assertEqual(x["size"]["items"], [190, 62])
            self.assertTrue(x.get("visible", True))
        self.assertLessEqual(895 + 31, node["size"]["items"][1])
        for x in page["children"]:
            if x != marker:
                self.assertLess(x["pos_data"]["items"][1] + x["size"]["items"][1]/2, 895 - 31)

    def test_stale_events_and_navigation(self):
        ui = read(SOURCE / release.EVENTS)
        text = str(ui)
        self.assertIn("成就副切页2按钮_0", str(ui["sub_trigger"]["710836740"]["event"]))
        for key in ("特殊能力激活", "安全区内页_选择特殊能力", "'副切页2按钮_0'",
                    "安全区内页_特殊能力编号", "efa948df-3457-4fc3-a923-b28b02cbb158",
                    "383ddfb6-5395-4c60-b938-e68d475fe144", TABLE, PREVIEW, *LABELS):
            self.assertFalse(key in text, key)
        for k in release.HANDLERS:
            self.assertNotRegex(text, rf"(?<!\d){k}(?!\d)")
        enter, = ui["sub_trigger"]["576619016"]["action"]
        self.assertTrue(enter["enable"])
        self.assertEqual(enter["args_list"][2]["args_list"], ["副切页1按钮_0"])
        self.assertIn("副切页1按钮_0", str(ui["sub_trigger"]["576619026"]["event"]))

    def test_all_maps(self):
        folders = sorted(p for p in (ROOT / "maps").iterdir() if p.is_dir())
        self.assertEqual([p.name for p in folders], list(release.MAPS))
        for folder in folders:
            self.assertEqual(read(folder / "archive.json")["archive_slots"]["18"]["value"],
                             "configPlayerSAbilityInfo")
            table = read(folder / "tables/仆从特殊能力表.json")
            self.assertEqual(table["tid"], TABLE)
            self.assertEqual([x[1] for x in table["table_data"]["data"][2:] if x[0]], list(IDS))
            for k in IDS:
                self.assertEqual((folder / f"ability/{k}.json").exists(), folder == GAME)
        data = read(ROOT / "archive/init_tables/configPlayerSAbilityInfo.json")["table_data"]["data"]
        self.assertEqual([(x[1], x[2]) for x in data[2:] if x[0]], [(i, "false") for i in IDS])

    def test_no_active_slot_or_grant(self):
        pattern = re.compile("|".join(map(str, (100247, TABLE, GRANT, PREVIEW, *IDS))).encode())
        for folder in [ROOT / "global_trigger", *(ROOT / "maps").iterdir()]:
            for path in folder.rglob("*.json"):
                if not set(path.parts).intersection({"ability", "modifier", "global_trigger", "item",
                                                     "projectile", "ui_trigger", "unit", "custom_eca"}):
                    continue
                if re.search("audio|sound|music|音效|音频", str(path), re.I):
                    continue
                if path.is_relative_to(GAME) and path.relative_to(GAME).as_posix() in release.BEFORE:
                    path = SOURCE / path.relative_to(GAME)
                raw = path.read_bytes()
                if not pattern.search(raw):
                    continue
                doc = json.loads(raw)
                self.assertEqual(list(forbidden(doc)), [], str(path))
                for x in nodes(doc, live=True):
                    args = x.get("args_list", [])
                    if len(args) == 1 and args[0] in IDS:
                        self.fail(f"Live skill reference {path}: {args}")
        grant = read(SOURCE / release.GRANT)
        self.assertEqual(grant["func_id"], GRANT)
        self.assertFalse(any(x.get("action_type") for x in nodes(grant, True)))
        grant["action"][0]["enable"] = True
        self.assertIn("save 18", list(forbidden(grant)))

    def test_intrinsic_effects(self):
        names = read(GAME / "zhlanguage.json")
        for key, label in zip(IDS, LABELS):
            obj = read(GAME / f"editor_table/abilityall/{key}.json")
            self.assertEqual(names[str(obj["name"])], label + "-被动")
            triggers = read(SOURCE / f"ability/{key}.json")["trigger_dict"]
            self.assertEqual({t["event"][0]["event_type"] for t in triggers.values()},
                             {"ABILITY_OBTAIN", "ABILITY_LOSE", "ABILITY_LEVEL_CHANGED", "SPECIAL_UNIT_EVENT"})
            self.assertEqual(triggers["2058612739"]["action"], [1454678020])
            for k, t in triggers.items():
                self.assertTrue(t["valid"])
                self.assertEqual(t["trigger_id"], int(k))
                self.assertIs(t["enabled"], False)
                self.assertFalse(any(x.get("action_type") for x in nodes(t["action"], True)))

    @unittest.skipUnless(CANDIDATE, "Isolated deployment rehearsal only")
    def test_rehearsal(self):
        with tempfile.TemporaryDirectory(dir=release.STAGE) as tmp, patch.object(release, "LIVE", Path(tmp).resolve()):
            base = release.LIVE
            for rel in release.BEFORE:
                path = base / rel
                path.parent.mkdir(exist_ok=True, parents=True)
                path.write_bytes((release.BACKUP / "maps/map3" / rel).read_bytes())
            path.write_bytes(b"concurrent edit")
            with self.assertRaisesRegex(RuntimeError, "Concurrent change"):
                release.publish("apply", RECEIPT)
            self.assertEqual(path.read_bytes(), b"concurrent edit")
            path.write_bytes((release.BACKUP / "maps/map3" / rel).read_bytes())
            release.publish("apply", RECEIPT)
            release.publish("restore", RECEIPT)
            self.assertEqual({p: release.digest((base / p).read_bytes()) for p in release.BEFORE},
                             release.BEFORE)


if __name__ == "__main__":
    if CANDIDATE:
        sys.argv.remove("--candidate")
    unittest.main()
