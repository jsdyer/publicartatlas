from datetime import date
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from city_inventories import municipal_rows, read_inventory
from refresh import CITIES, refresh


class InventoryTests(unittest.TestCase):
    def test_surrey_uses_geometry_and_preserves_unmapped_records(self):
        attrs = dict(ARTWORK="Example", ARTIST_NAME="A &amp; B", LOCATION="Library<br>123 St",
                     LATITUDE=-122.8, LONGITUDE=49.1)
        data = dict(spatialReference=dict(wkid=4326), features=[
            dict(attributes=attrs, geometry=dict(x=-122.81, y=49.11)), dict(attributes=attrs)])
        first, second = municipal_rows("Surrey", json.dumps(data))
        self.assertEqual(first["point"], [49.11, -122.81])
        self.assertEqual(first["a"], "Library · 123 St")
        self.assertEqual(first["s"], "A & B")
        self.assertNotIn("point", second)
        with self.assertRaisesRegex(ValueError, "size"):
            read_inventory("Surrey", json.dumps(data))

    def test_partial_or_projected_export_fails(self):
        for fields in [dict(spatialReference=dict(wkid=4326), exceededTransferLimit=True),
                       dict(spatialReference=dict(wkid=3857))]:
            with self.assertRaisesRegex(ValueError, "complete WGS84"):
                list(municipal_rows("Victoria", json.dumps(fields)))

    def test_city_coverage(self):
        base = ROOT / 'web/data'
        index = json.loads((base / 'index.json').read_text())
        self.assertEqual(index['retrieved'], max(g['retrieved'] for g in index['groups']))
        for city, title in [('Victoria', 'Hands of Time'), ('Surrey', 'Fern Façade'),
                            ('Ottawa', 'Public Art Bicycle Racks'), ('Edmonton', 'Gigi')]:
            group = next(g for g in index['groups'] if g['code'] == city)
            rows = json.loads((base / group['file']).read_text())
            self.assertTrue(any(title in r['t'] and 'point' in r for r in rows))

    def test_only_complete_online_collections_claim_a_full_source_check(self):
        with tempfile.TemporaryDirectory() as directory, patch("refresh.ROOT", Path(directory)), \
                patch("refresh.read_source"), patch("refresh.inventories.read_inventory", return_value=[{"t": "Work"}]), \
                patch("refresh.original_groups", return_value={"Calgary": [{"t": "Work"}]}):
            index = Path(directory) / "web/data/index.json"
            refresh(retrieved=date(2026, 11, 30))
            self.assertNotIn("checked_at", json.loads(index.read_text()))
            refresh()
            checked = json.loads(index.read_text())["checked_at"]
            self.assertTrue(checked.endswith("Z"))
            refresh(inventories_only=True, retrieved=date(2026, 12, 4))
            continued = json.loads(index.read_text())
            self.assertEqual(continued["checked_at"], checked)
            self.assertIn(CITIES["Calgary"][0], [group["file"] for group in continued["groups"]])
