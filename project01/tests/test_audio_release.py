"""Run install/restore on an isolated overlay, without changing any live path."""
import sys
from pathlib import Path
from unittest.mock import patch
import unittest
import shutil

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import y3_audio_release as release


class AudioInstall(unittest.TestCase):
    @unittest.skipUnless(release.MANIFEST.exists() and release.STAGE.is_dir(), 'requires staged assets')
    def test_install_and_restore(self):
        r = release
        doc = r.receipt(r.fingerprint(r.MANIFEST))
        # The isolated fixture protects the current saves, not historical gameplay data.
        doc['guards'] = r.guard_files()
        with r.assets.scratch_directory(r.TEMP) as temp:
            root = temp/'ProjectMonster02'
            for rel,sha in {**doc['guards'], **doc['before']}.items():
                if not sha:
                    continue
                path = root/rel
                path.parent.mkdir(parents=True,exist_ok=True)
                source = r.PROJECT/rel
                if r.fingerprint(source)!=sha:
                    source = r.BACKUP/rel
                shutil.copyfile(source,path)
            with patch.object(r,'PROJECT',root), patch.object(r,'BACKUP',temp/'backup'), patch.object(r,'idle'):
                file = root/r.CAMP
                old = file.read_bytes()
                file.write_bytes(b'concurrent')
                with self.assertRaisesRegex(RuntimeError,'Concurrent'):
                    r.publish(doc)
                self.assertEqual(file.read_bytes(),b'concurrent')
                file.write_bytes(old)
                r.publish(doc)
                r.verify(doc)
                self.assertEqual(r.guard_files(),doc['guards'])
                r.publish(doc,True)
                self.assertEqual(r.guard_files(),doc['guards'])
                self.assertEqual({rel:r.fingerprint(root/rel) for rel in doc['before']},doc['before'])


if __name__=='__main__':
    unittest.main()
