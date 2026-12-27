"""Offline checks. The integration cases inspect the staged files, never install them."""

import ast
import csv
import hashlib
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import y3_audio_assets as audio
from y3_audio_release import BACKUP


def folder(data):
    return ast.literal_eval(data.decode().split("data = ", 1)[1])


class AssetTests(unittest.TestCase):
    def test_stable_ids(self):
        self.assertEqual(list(audio.IDS.values()), list(range(134300000, 134300146)))
        for code, offset in (("M01", 0), ("M05", 4), ("J01", 5), ("S01", 7),
                             ("S97", 103), ("S101", 104), ("S142", 145)):
            self.assertEqual(audio.IDS[code], 134300000 + offset)
        self.assertTrue({"S98", "S99", "S100"}.isdisjoint(audio.IDS))

    def test_bad_catalog(self):
        with audio.scratch_directory(audio.ROOT / "tmp") as root:
            row = "M01,雪营,music/M01.wav\n"
            for invalid in ("", row, "S98,预留,se/S98.wav\n", "M02,曲,../M02.wav\n"):
                (root / "音频索引.csv").write_text("编号,名称,文件\n" + row + invalid, encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "Unexpected" if invalid else "Missing"):
                    audio.read_catalog(root)

    def test_reject_truncated_or_wrong_wave(self):
        row = audio.read_catalog(audio.SOURCE)["S01"]
        wav = (audio.SOURCE / row["文件"]).read_bytes()
        for bad in (wav[:-4], wav[:24] + (44100).to_bytes(4, "little") + wav[28:],
                    wav[:44] + bytes(len(wav) - 44)):
            with self.assertRaises(ValueError):
                audio.check_wave(bad, row)
        with self.assertRaises(ValueError):
            audio.check_wave(wav, {**row, "峰值dBFS": "-80"})

    def test_cross_map_id_collision(self):
        with audio.scratch_directory(audio.ROOT / "tmp") as root:
            f = root / "maps/other/editor_table/soundall/134300102.json"
            f.parent.mkdir(parents=True)
            f.write_bytes(b"{}")
            with self.assertRaisesRegex(ValueError, "Occupied ID"):
                audio.check_ids(root)

    def test_never_replace_existing_candidate_or_write_to_source(self):
        with audio.scratch_directory(audio.ROOT / "tmp") as root:
            with self.assertRaises(ValueError):
                audio.stage(root, audio.SOURCE, root / "stage")
            with self.assertRaises(ValueError):
                audio.stage(audio.PROJECT, root, root / "stage")
            (root / "ids.json").write_bytes(b"other")
            with patch.object(audio, "build", return_value=({"a": b"new"}, {"a": None})):
                with self.assertRaises(FileExistsError):
                    audio.stage(output=root)
            self.assertFalse((root / "stage").exists())
            self.assertEqual((root / "ids.json").read_bytes(), b"other")


@unittest.skipUnless((audio.OUTPUT / "assets_before.json").exists() and
                     (audio.PROJECT / audio.INDEX).exists(), "requires pre-release project and stage")
class StagedAssets(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.stage = audio.OUTPUT / "stage"
        cls.ids = json.loads((audio.OUTPUT / "ids.json").read_bytes())
        cls.before = json.loads((audio.OUTPUT / "assets_before.json").read_bytes())
        cls.index = json.loads((cls.stage / audio.INDEX).read_bytes())
        cls.installed = (audio.PROJECT / audio.INDEX).read_bytes() == (cls.stage / audio.INDEX).read_bytes()
        cls.originals = BACKUP if cls.installed else audio.PROJECT

    def test_manifests_and_payloads(self):
        self.assertEqual(self.ids, audio.IDS)
        rows = audio.read_catalog(audio.SOURCE)
        expected = set(audio.SHARED)
        unique = set()
        for code, key in self.ids.items():
            with self.subTest(code=code):
                row = rows[code]
                fmt = "mp3" if code.startswith("M") else "wav"
                name = f"{code}_{row['名称']}"
                filename = f"{name}.{fmt}"
                package = f"custom/OriginalRes/sound/{audio.FOLDER}/{name}.package"
                clip = f"custom/sound/{key}.{fmt}"
                record = f"editor_table/editorsound/{key}.json"
                expected.update([clip, record, f"{package}/meta.json", f"{package}/{filename}"])
                data = (self.stage / clip).read_bytes()
                self.assertEqual(data, (self.stage / package / filename).read_bytes())
                unique.add(hashlib.sha256(data).digest())
                source = (audio.SOURCE / row["文件"]).read_bytes()
                frames = audio.check_wave(source, row)
                if fmt == "wav":
                    self.assertEqual(data, source)
                else:
                    self.assertIn(b"Info", data[:1024])
                    self.assertAlmostEqual(len(data), frames / 48000 * 32000, delta=4096)
                info = json.loads((self.stage / record).read_bytes())
                meta = json.loads((self.stage / package / "meta.json").read_bytes())
                self.assertEqual(meta["id"], key)
                self.assertEqual(meta["source_path"], filename)
                self.assertEqual(meta["md5_file_list"], [filename])
                self.assertEqual(info["res_name"], filename)
                self.assertEqual(info["md5"], hashlib.md5(data).hexdigest())
                self.assertEqual(info["key"], key)
                self.assertEqual(info["uid"], key)
                self.assertEqual(info["res_type"], "editor_sound")
                self.assertEqual(info["import_export_folder_info"], f"/{audio.ROOT_NAME}/{audio.FOLDER}")
                res = self.index[str(key)]
                self.assertEqual(res["key"], str(key))
                self.assertEqual(res["default_editor_id"], key)
                self.assertEqual(res["uid"], f"res_sound_{key}")
                for item in (res, info):
                    self.assertEqual(item["Format"], fmt)
                    self.assertEqual(item["SoundPath"], str(key))
                    self.assertEqual(item["name"], name)
        self.assertEqual(len(unique), 146)
        self.assertEqual(set(self.before), expected)
        for rel, actual in self.before.items():
            original = self.originals / rel
            if self.installed and rel.startswith("editor_table/editorsound/"):
                # Y3 reserializes these records on save.
                self.assertEqual(json.loads((audio.PROJECT / rel).read_bytes()),
                                 json.loads((self.stage / rel).read_bytes()), rel)
            elif self.installed and rel in audio.DEPENDENCIES:
                # Models and effects share this file but have their own lifecycle.
                expected_sound = json.loads((self.stage / rel).read_bytes())["editor_sound"]
                receipt = "y3-hero-voice-install.json" if rel.startswith("maps/map3/") else "y3-voice-runtime.json"
                if (audio.ROOT / "deliverables" / receipt).exists():
                    with (audio.ROOT / "deliverables/Y3武将原声选用表.csv").open(encoding="utf-8-sig") as f:
                        voices = {int(row["Y3声音资源ID"]) for row in csv.DictReader(f)}
                    self.assertEqual(len(voices), 27)
                    expected_sound["items"] = sorted(set(expected_sound["items"]) | voices)
                self.assertEqual(json.loads((audio.PROJECT / rel).read_bytes())["editor_sound"], expected_sound, rel)
            elif self.installed:
                self.assertEqual((audio.PROJECT / rel).read_bytes(), (self.stage / rel).read_bytes(), rel)
            if rel in audio.SHARED:
                self.assertEqual(actual, hashlib.sha256(original.read_bytes()).hexdigest(), rel)
            else:
                self.assertIsNone(actual)
                self.assertFalse(original.exists(), rel)

    def test_preserve_index_and_dependencies(self):
        original = json.loads((self.originals / audio.INDEX).read_bytes())
        self.assertEqual({k: v for k, v in self.index.items() if int(k) not in self.ids.values()}, original)
        for path in audio.DEPENDENCIES:
            old = json.loads((self.originals / path).read_bytes())
            old["editor_sound"]["items"].extend(self.ids.values())
            self.assertEqual(json.loads((self.stage / path).read_bytes()), old)

    def test_folder_key_types_and_positions(self):
        for path, kind in zip(audio.FOLDERS, (int, str)):
            old = folder((self.originals / path).read_bytes())
            new = folder((self.stage / path).read_bytes())
            added = new["f"].pop()
            self.assertEqual(added[2:], (audio.FOLDER_ID, audio.FOLDER))
            self.assertEqual(added[0], f"/{old['f'][0][2]}")
            for i, key in enumerate(self.ids.values()):
                self.assertEqual(new["d"].pop(kind(key)), (audio.FOLDER_ID, i))
            self.assertEqual(old, new)


if __name__ == "__main__":
    unittest.main()
