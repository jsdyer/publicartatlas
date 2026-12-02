import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from fredericton import Lines, fredericton_records, tour_point


class ArtRegionsTests(unittest.TestCase):
    def test_plain_tour_lines_and_web_mercator(self):
        self.assertEqual(Lines.read('<p>Awakening / Éveil, 1985</p><br/><i>Marie-Hélène Allain</i>'),
                         ['Awakening / Éveil, 1985', 'Marie-Hélène Allain'])
        self.assertEqual(tour_point(None, {}), None)
        point = tour_point({'x': -7418693.955538684, 'y': 5774453.965234434}, {'wkid': 102100})
        self.assertAlmostEqual(point[0], 45.963, places=3)
        self.assertAlmostEqual(point[1], -66.643, places=3)
        with self.assertRaisesRegex(ValueError, 'coordinate system'):
            tour_point({'x': 45, 'y': -66}, {'wkid': 4326})
        with self.assertRaisesRegex(ValueError, 'missing or ambiguous'):
            fredericton_records({'operationalLayers': []})

    def test_catalogue_index_and_distinct_stop_semantics(self):
        path = ROOT / 'web/data'
        index = json.loads((path / 'index.json').read_text())
        groups = {g['code']: g for g in index['groups']}
        self.assertEqual(groups['Fredericton']['province'], 'New Brunswick')
        self.assertEqual(groups['Saskatoon']['province'], 'Saskatchewan')
        self.assertEqual(sum(g['count'] for g in groups.values()), index['count'])
        for g in groups.values():
            self.assertEqual(g['count'], len(json.loads((path / g['file']).read_text())))
        fredericton = json.loads((path / groups['Fredericton']['file']).read_text())
        found = next(r for r in fredericton if r['t'] == 'King and Queen (Cornuti)')
        self.assertIn('Sorel Etrog', found['s'])
        self.assertEqual(dict(found['d'])['Date on tour'], '1972')
        self.assertTrue(found['a'].startswith('Sculpture Garden'))
        saskatoon = json.loads((path / groups['Saskatoon']['file']).read_text())
        inner_city = next(r for r in saskatoon if r['t'] == 'Inner City')
        self.assertNotIn('point', inner_city)
        self.assertTrue(dict(inner_city['d'])['Location'])
