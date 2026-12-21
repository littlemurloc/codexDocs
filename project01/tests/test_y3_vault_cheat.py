"""Replay only the added numpad-8 actions, never the unrelated legacy grants."""
import sys
import unittest
from test_y3_military_vault import VM, read, v, candidate
from y3_vault_cheat import TARGET, WORK, branch

source = WORK / "after.json" if "--stage" in sys.argv else candidate(TARGET)
if "--stage" in sys.argv:
    sys.argv.remove("--stage")


class VaultCheat(unittest.TestCase):
    def setUp(self):
        self.doc = read(source)
        self.steps = branch(self.doc)[-5:]
        self.vm = VM()

    def press(self):
        self.vm.run(self.steps, {})

    def test_scope(self):
        nodes = list(v.walk(self.steps))
        ids = [x["element_id"] for x in nodes if "element_id" in x]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertNotIn("GET_CLIENT_ROLE", str(self.steps))
        self.assertIn("TRIGGER_PLAYER", str(self.steps))
        self.assertIn("军藏补给", str(self.steps))
        del branch(self.doc)[-5:]
        self.assertFalse(set(ids) & {x.get("element_id") for x in v.walk(self.doc)})
        if source == WORK / "after.json":
            self.assertEqual(self.doc, read(TARGET))

    def test_locked_and_repeated(self):
        m = self.vm
        m.put(1, 7)
        m.put(2, 2)
        m.put(3, 15)
        self.press()
        self.press()
        self.assertEqual(m.save, {(8,1,"寻宝券"):2007,(8,1,"遗物券"):202,(8,1,"军藏积分"):20015})
        self.assertEqual([m.get(i) for i in (1,2,3)],[2007,202,20015])
        self.assertFalse(m.ui)
        m.click("入口")
        self.assertFalse(m.kv.get("军藏_开启"))

    def test_live_pages(self):
        m = self.vm
        m.put(6, 2)
        m.click("入口")
        self.press()
        def text(key):
            return m.ui[v.uid(key), "SET_UI_COMP_TEXT"]
        self.assertIn("1000", text("券余额"))
        self.assertTrue(m.ui[v.uid("十连"), "SET_UI_COMP_ENABLE"])
        m.click("切页3")
        self.press()
        self.assertIn("200", text("券余额"))
        self.assertIn("20000", text("积分余额"))
        self.assertTrue(m.ui[v.uid("寻访"), "SET_UI_COMP_ENABLE"])
        m.click("切页2")
        m.click("兑换")
        self.press()
        self.assertIn("30000", text("确认信息"))
        self.assertIn("29960", text("确认信息"))
        self.assertEqual(m.get(1, "藏品"), 0)
        self.assertEqual(m.get(3), 30000)
        self.assertEqual(m.kv["军藏_弹窗"], 1)
        m.click("取消")
        m.click("关闭")
        before = m.ui.copy()
        self.press()
        self.assertEqual(m.ui, before)
        self.assertEqual(m.get(3), 40000)


if __name__ == "__main__":
    unittest.main()
