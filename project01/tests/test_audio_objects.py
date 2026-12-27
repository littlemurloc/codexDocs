"""Replay the v2 overlay on a disposable copy and inspect the actual Y3 keys."""
import csv
from pathlib import Path
import re
import shutil
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import y3_audio_sound_objects as audio
from y3_audio_sound_objects import arg, load, r
import y3_hero_voice as voice


@unittest.skipUnless(voice.MANIFEST.is_file() and (r.PROJECT/voice.ROSTER).is_file(), 'requires installed map3 voices')
class HeroVoices(unittest.TestCase):
    def test_runtime_entries(self):
        primary = r.PROJECT/voice.PREFIX
        for name in r.MAPS:
            base = r.PROJECT/'maps'/name
            main = (base/'script/sanguo_audio_main.lua').read_text('utf8')
            self.assertIn('VO ready: '+name, main)
            self.assertIn('ET_UNIT_BORN', main)
            for module in ('ui','voices','battle'):
                rel = f'script/sanguo_audio_{module}.lua'
                self.assertEqual((base/rel).read_bytes(),(primary/rel).read_bytes())
            folders = load(base/audio.FOLDER)['d']
            deps = load(base/'cloudresdependence.json')['editor_sound']['items']
            for key in voice.IDS.values():
                rel = f'editor_table/soundall/{key}.json'
                obj = load(base/rel)
                self.assertEqual(obj,load(primary/rel))
                self.assertIn(obj['sound_id_list'][0]['sound_id'],deps)
                self.assertEqual(folders[str(key)]['items'][0],voice.FOLDER_ID)

    def test_live_roster(self):
        base = r.PROJECT/voice.PREFIX
        with voice.CATALOG.open(encoding='utf-8-sig') as f:
            catalog = {v['武将']: v for v in csv.DictReader(f)}
        slots = load(r.PROJECT/voice.ROSTER)['table_data']['data'][2:]
        self.assertEqual(len(slots), 27)
        self.assertEqual(set(catalog), {s[2] for s in slots})
        lua = (base/'script/sanguo_audio_voices.lua').read_text(encoding='utf8')
        clips = re.findall(r'\[(\d+)\] = \{(\d+), ([\d.]+)\}', lua)
        expected = []
        deps = load(base/'cloudresdependence.json')['editor_sound']['items']
        folders = load(base/audio.FOLDER)['d']
        for i,unit,name,*_ in slots:
            key = voice.IDS[int(i)]
            raw = int(catalog[name]['Y3声音资源ID'])
            seconds = float(catalog[name]['时长秒'])
            expected.append((str(unit),str(key),str(seconds)))
            obj = load(base/f'editor_table/soundall/{key}.json')
            self.assertEqual((obj['key'],obj['type'],obj['group'],obj['total_time']),(key,0,1,seconds))
            self.assertEqual(obj['sound_id_list'],[dict(sound_id=raw,probability=100,volume=100)])
            self.assertEqual(folders[str(key)]['items'],[voice.FOLDER_ID,int(i)-1])
            self.assertIn(raw,deps)
        self.assertCountEqual(clips,expected)


@unittest.skipUnless(audio.MANIFEST.exists() and audio.STAGE.is_dir(), 'requires staged audio objects')
class SoundObjects(unittest.TestCase):
    def test_references(self):
        # The publisher preflight requires the exact pre-v2 project. Replay
        # that snapshot separately from the live, later voice overlay.
        r.verify(r.receipt(audio.V1),r.STAGE)
        r.verify(load(audio.MANIFEST),audio.STAGE)
        for name in r.MAPS:
            base = audio.STAGE/'maps'/name
            folder = load(base/audio.FOLDER)
            lang = load(base/'zhlanguage.json')
            lua = (base/'script/sanguo_audio_ids.lua').read_text()
            ids = {c:int(v) for c,v in re.findall(r'([MJS]\d+) = (\d+),',lua)}
            self.assertEqual(ids,audio.IDS)
            self.assertEqual(len(set(ids.values())),146)
            self.assertTrue(set(ids.values()).isdisjoint(r.assets.IDS.values()))
            for i,(code,key) in enumerate(ids.items()):
                media = r.assets.IDS[code]
                obj = load(base/f'editor_table/soundall/{key}.json')
                self.assertEqual(load(r.PROJECT/f'maps/{name}/editor_table/soundall/{key}.json'),obj)
                self.assertEqual([obj['key'],obj['_ref_'],int(obj['uid'])],[key]*3)
                self.assertEqual(obj['group'],0 if code.startswith('M') else 1)
                self.assertEqual(obj['sound_id_list'],[dict(sound_id=media,probability=100,volume=100)])
                self.assertEqual(folder['d'][str(key)]['items'],[audio.FID,i])
                self.assertEqual(lang[str(obj['name'])],load(r.PROJECT/f'editor_table/editorsound/{media}.json')['name'])

    def test_native_branches(self):
        camp = load(audio.STAGE/r.CAMP)
        play = arg(camp['action'][2],1,0,1)
        self.assertEqual((arg(play,1,0),arg(play,2,0)),(audio.IDS['M01'],True))
        arg(play,1)['args_list'] = [r.assets.IDS['M01']]
        self.assertEqual(camp,load(r.STAGE/r.CAMP))
        seen = set()
        for rel,codes,who in [(audio.RESULT,['J01','J02'],'GET_CLIENT_ROLE'),
                              (audio.WAVE,['S79','S22'],'PICKED_PLAYER'),
                              (audio.DRAW,['S70','S09'],'VARIABLE')]:
            doc = load(audio.STAGE/rel)
            if rel == audio.RESULT:
                branch = doc['sub_trigger']['498086070']['action'][0]
            elif rel == audio.WAVE:
                branch = arg(doc['action'][1],1,0,1,6,1,14,1,0)
            else:
                branch = arg(doc['action'][0],2,3)
            for side,code in enumerate(codes,1):
                action = arg(branch,side)['args_list'].pop(0)
                self.assertEqual(action['action_type'],'PLAY_SOUND_FOR_PLAYER')
                self.assertTrue(action['enable'])
                self.assertEqual(arg(action,0)['sub_type'],who)
                self.assertEqual(arg(action,1,0),audio.IDS[code])
                self.assertIs(arg(action,2,0),False)
                self.assertNotIn(action['element_id'],seen)
                seen.add(action['element_id'])
            self.assertEqual(r.digest(audio.encode(rel,doc)),audio.BASE[rel])
            self.assertTrue(all(str(k) not in str(doc) for k in seen))

    def test_restore(self):
        doc = load(audio.MANIFEST)
        doc['guards'] = r.guard_files()
        with r.assets.scratch_directory(audio.STAGE.parent) as temp:
            root = temp/'game'
            for rel,sha in {**doc['guards'],**doc['before']}.items():
                if not sha:
                    continue
                src = r.PROJECT/rel
                if r.fingerprint(src)!=sha:
                    src = audio.BACKUP/rel
                (root/rel).parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(src,root/rel)
            with patch.object(r,'PROJECT',root),patch.object(r,'idle'):
                audio.publish(doc,backup=temp/'backup')
                r.verify(doc)
                self.assertEqual(r.guard_files(),doc['guards'])
                audio.publish(doc,restore=True,backup=temp/'backup')
                self.assertEqual(r.guard_files(),doc['guards'])
                self.assertEqual({k:r.fingerprint(root/k) for k in doc['before']},doc['before'])


if __name__=='__main__':
    unittest.main()
