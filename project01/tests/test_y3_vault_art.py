"""Offline checks against real Y3 receipts and the reviewed item/pool names."""
import copy
import json
import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from y3_vault_install import PACKAGE, TARGET, image_columns


class ArtTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original = {p.stem: json.loads(p.read_bytes()) for p in TARGET.glob("军藏_*.json")}
        cls.art = json.loads((PACKAGE / "manifest.json").read_bytes())
        cls.ids = json.loads((PACKAGE / "y3-icons.json").read_bytes())
        cls.bound = image_columns(cls.original, cls.art, cls.ids)

    def test_complete(self):
        self.assertEqual(set(self.art), set(self.ids))
        self.assertEqual(len({item["id"] for item in self.ids.values()}), 86)
        for name, item in self.art.items():
            self.assertEqual(item["sha256"], self.ids[name]["sha256"])

    def test_only_image_columns(self):
        for name, old in self.original.items():
            updated = copy.deepcopy(self.bound[name])
            count = {"军藏_藏品": 1, "军藏_遗物": 1, "军藏_宝箱池": 2}.get(name, 0)
            if count:
                data = updated["table_data"]["data"]
                self.assertEqual(data[1][-count:], ["image"] * count)
                for row in data:
                    del row[-count:]
            self.assertEqual(updated, old)

    def test_order_does_not_control_icon(self):
        changed = copy.deepcopy(self.original)
        for k in ("军藏_遗物", "军藏_藏品", "军藏_宝箱池"):
            data = changed[k]["table_data"]["data"]
            data[2:] = sorted(data[2:], key=lambda row: (row[2],row[0]), reverse=True)
        bound = image_columns(changed, self.art, self.ids)
        for k in ("军藏_遗物", "军藏_藏品"):
            for row in bound[k]["table_data"]["data"][2:]:
                self.assertEqual(row[-1], self.ids["vault_"+row[0].lower()]["id"])
        for row in bound["军藏_宝箱池"]["table_data"]["data"][2:]:
            self.assertEqual(row[-2:], [self.ids["vault_"+kind+row[0]]["id"] for kind in ("chest","scene")])

    def test_mismatched_name_rejected(self):
        changed = copy.deepcopy(self.original)
        changed["军藏_藏品"]["table_data"]["data"][2][1] = "错配道具"
        with self.assertRaises(ValueError):
            image_columns(changed, self.art, self.ids)


if __name__ == "__main__":
    unittest.main()
