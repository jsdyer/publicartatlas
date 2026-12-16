"""The v3 feeds retain distinct locations and must reconcile with city totals."""
import csv
import io
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from city_inventories import EXPORTS, edmonton_rows
from refresh import CALGARY, calgary_records, read_source

CALGARY_CSV = (
    'GLOBALID,ART_ID,TITLE,ARTIST,TAB_NAME,ADDRESS,WEBSITE,POINT\n'
    'a,100,"Two, sites",Artist,Downtown,Park,https://example.org,POINT (-114.1 51.1)\n'
    'b,100,"Two, sites",Artist,Downtown,Street,https://example.org,POINT (-114.2 51.2)\n'
)
EDMONTON_CSV = (
    'id,title,url,artists,location,address,location_near,year,mediums,public_art_categories,in_progress,latitude,longitude\n'
    '20,Work,,Artist,Park,,,2024,Metal,Art,true,53.5,-113.5\n'
    '21,Work,,Artist,Street,,,2025,Metal,Art,false,,\n'
)


class ExportTests(unittest.TestCase):
    def test_location_ids_can_share_titles_or_artwork_ids(self):
        for city, url, text, code in [
            ('Calgary', CALGARY, CALGARY_CSV, '2kp2-hsy7'),
            ('Edmonton', EXPORTS['Edmonton'], EDMONTON_CSV, '3j8x-xkfh'),
        ]:
            with self.subTest(city=city), patch('refresh.download', side_effect=[text, '[{"rows":"2"}]']) as fetch:
                self.assertEqual(read_source(url, None), text)
                self.assertTrue(url.endswith(f'/api/v3/views/{code}/export.csv'))
                self.assertIn(f'/resource/{code}.json?$select=count(*)', fetch.call_args.args[0])
        calgary = calgary_records(csv.DictReader(io.StringIO(CALGARY_CSV)))
        self.assertEqual([r['point'] for r in calgary], [[51.1, -114.1], [51.2, -114.2]])
        self.assertEqual(calgary[0]['t'], 'Two, sites')
        edmonton = list(edmonton_rows(EDMONTON_CSV))
        self.assertEqual(edmonton[0]['point'], [53.5, -113.5])
        self.assertEqual(dict(edmonton[0]['d'])['Status in catalogue'], 'In progress')
        self.assertNotIn('point', edmonton[1])

    def test_reject_truncation_column_changes_and_repeated_or_blank_keys(self):
        for broken in [CALGARY_CSV.replace('TITLE', 'WORK'), CALGARY_CSV.replace('ADDRESS', 'ARTIST'),
                       CALGARY_CSV.replace('b,100', 'A,100'), CALGARY_CSV.replace('b,100', ',100'),
                       CALGARY_CSV.replace('Street,', ''), CALGARY_CSV.replace('Street,', 'extra,Street,')]:
            with self.subTest(csv=broken), patch('refresh.download', return_value=broken), self.assertRaises(ValueError):
                read_source(CALGARY, None)
        with patch('refresh.download', side_effect=[EDMONTON_CSV, '[{"rows":"3"}]']):
            with self.assertRaisesRegex(ValueError, 'publisher count'):
                read_source(EXPORTS['Edmonton'], None)

    def test_numeric_and_coordinate_drift(self):
        for bad in ['POINT (51.1 -114.1)', 'POINT (-114,1 51,1)']:
            with self.assertRaisesRegex(ValueError, 'Calgary'):
                calgary_records(csv.DictReader(io.StringIO(CALGARY_CSV.replace('POINT (-114.1 51.1)', f'"{bad}"'))))
        for field in ['53.5', '2024', 'true']:
            with self.assertRaisesRegex(ValueError, 'Edmonton'):
                list(edmonton_rows(EDMONTON_CSV.replace(field, 'changed')))

    def test_saved_file_never_uses_live_count(self):
        with tempfile.TemporaryDirectory() as directory, patch('refresh.download') as fetch:
            saved = Path(directory) / 'saved.csv'
            saved.write_text(CALGARY_CSV, encoding='utf-8-sig')
            self.assertEqual(read_source(CALGARY, saved), CALGARY_CSV)
            fetch.assert_not_called()
