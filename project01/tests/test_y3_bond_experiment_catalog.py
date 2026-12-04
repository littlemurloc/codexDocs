import json
from pathlib import Path
import sys
import unittest


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import y3_bond_experiment_catalog as catalog


class CatalogTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.draft = json.loads(catalog.OUTPUT.read_bytes())
        cls.rows = cls.draft['table_data']['data'][2:]

    def source_rows(self):
        source = [[None, None, None] for _ in range(46)]
        for key, effect, duration, _, source_row in self.rows:
            source[int(source_row) - 2] = [int(key), effect, duration or None]
        return source

    def test_native_schema_round_trip(self):
        self.assertEqual(catalog.build_catalog(self.source_rows()), self.draft)
        self.assertEqual(len(self.rows), 45)
        self.assertEqual(len(catalog.GROUP), sum(map(len, catalog.GROUPS.values())))

    def test_no_fabricated_card_or_duration(self):
        self.assertNotIn('39', {row[0] for row in self.rows})
        self.assertEqual(self.rows[11][2], '永久')
        self.assertEqual(self.rows[12][2], '')
        source = self.source_rows()
        source[38] = [39, 'placeholder', None]
        with self.assertRaisesRegex(ValueError, 'card ID 39'):
            catalog.build_catalog(source)

    def test_duplicate_or_incomplete_source_is_rejected(self):
        source = self.source_rows()
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            catalog.build_catalog(source + [source[0]])
        with self.assertRaisesRegex(ValueError, 'missing IDs'):
            catalog.build_catalog(source[1:])


if __name__ == '__main__':
    unittest.main()
