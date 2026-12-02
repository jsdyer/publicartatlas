import copy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from saskatchewan import saskatoon_records


def example():
    return {"root": "root", "nodes": {
        "root": {"type": "story", "children": ["heading", "tour"]},
        "heading": {"type": "text", "data": {"type": "h2", "text": "River Landing"}},
        "tour": {"type": "tour", "data": {"map": "map", "places": [
            {"id": "one", "title": "title", "contents": ["site", "artist", "medium", "about"],
             "featureId": "p"},
            {"id": "two", "title": "title", "contents": ["site"]},
        ]}},
        "map": {"type": "tour-map", "data": {"geometries": {
            "p": {"nodes": [{"lat": 52.1234567, "long": -106.6543211}]},
        }}},
        "title": {"type": "text", "data": {"text": "An example"}},
        "site": {"type": "text", "data": {"text": "<em>Site &amp; park</em>"}},
        "artist": {"type": "text", "data": {"text": "<strong>Artists :</strong> A &amp; B"}},
        "medium": {"type": "text", "data": {"text": "Medium: Concrete<br>and steel"}},
        "about": {"type": "text", "data": {"text": "Artist Statement: A personal narrative"}},
    }}


class SaskatoonTests(unittest.TestCase):
    def test_only_published_stop_facts_are_extracted(self):
        first, second = saskatoon_records(example())
        self.assertEqual(first["point"], [52.123457, -106.654321])
        self.assertEqual(first["s"], "A & B")
        self.assertEqual(dict(first["d"]), {"Artist": "A & B", "Tour area": "River Landing",
                                             "Location": "Site & park", "Medium": "Concrete and steel"})
        self.assertEqual(second["t"], first["t"])
        self.assertEqual(second["s"], "Artist not supplied")
        self.assertNotIn("point", second)

    def test_invalid_or_repeated_stops_reject_the_source(self):
        story = example()
        story["nodes"]["map"]["data"]["geometries"]["p"]["nodes"][0]["lat"] = 120
        with self.assertRaisesRegex(ValueError, "coordinates"):
            saskatoon_records(story)
        story = example()
        stops = story["nodes"]["tour"]["data"]["places"]
        stops.append(copy.deepcopy(stops[0]))
        with self.assertRaisesRegex(ValueError, "repeated stop"):
            saskatoon_records(story)
