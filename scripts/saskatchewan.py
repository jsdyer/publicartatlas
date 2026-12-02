"""Read the published tour stops in the City of Saskatoon public art StoryMap."""
from html.parser import HTMLParser
import math
import re

ITEM = "8e3cdb77cf5b47be8ba67c2a90193f56"
SASKATOON = f"https://www.arcgis.com/sharing/rest/content/items/{ITEM}/data?f=json"
SASKATOON_INFO = "https://www.saskatoon.ca/community-culture-heritage/arts-grants/public-art"
STORY = f"https://storymaps.arcgis.com/stories/{ITEM}"
LABEL = re.compile(r"^(artists?|medium|installation date)\s*[:;]\s*(.+)$", re.I)


class PlainText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []

    def handle_data(self, data):
        self.parts.append(data)

    def handle_starttag(self, tag, attrs):
        if tag in {"br", "p", "div"}:
            self.parts.append(" ")


def plain(source):
    parser = PlainText()
    parser.feed(source)
    parser.close()
    return " ".join("".join(parser.parts).split())


def saskatoon_records(story):
    nodes = story["nodes"]
    records = []
    seen = set()
    area = ""
    for child in nodes[story["root"]]["children"]:
        section = nodes[child]
        data = section.get("data", {})
        if section["type"] == "text" and data.get("type") == "h2":
            area = plain(data["text"])
        if section["type"] != "tour":
            continue
        if not area:
            raise ValueError("Saskatoon tour missing its published area heading")
        geometries = nodes[data["map"]]["data"]["geometries"]
        for stop in data["places"]:
            title = plain(nodes[stop["title"]]["data"]["text"])
            if not title or stop["id"] in seen:
                raise ValueError("Saskatoon tour has an untitled or repeated stop")
            seen.add(stop["id"])
            # In the city's tour, the first paragraph identifies the site. Extract
            # only the selected factual fields, never the artist statements or images.
            paragraphs = [plain(nodes[key]["data"]["text"]) for key in stop["contents"]
                          if nodes[key]["type"] == "text"]
            location = paragraphs[0]
            if LABEL.match(location):
                raise ValueError("Saskatoon tour stop no longer begins with its location")
            fields = {}
            for paragraph in paragraphs[1:]:
                if match := LABEL.fullmatch(paragraph):
                    fields[match[1].lower().removesuffix("s")] = match[2]
            artist = fields.get("artist", "")
            details = [["Artist", artist], ["Tour area", area], ["Location", location],
                       ["Medium", fields.get("medium")], ["Installed", fields.get("installation date")]]
            record = {"t": title, "s": artist or "Artist not supplied", "a": area,
                      "d": [[key, value] for key, value in details if value], "l": STORY}
            # An unpinned stop can still have a useful source location in words.
            feature = stop.get("featureId")
            if feature:
                point, = geometries[feature]["nodes"]
                lat, lon = point["lat"], point["long"]
                if not (math.isfinite(lat) and math.isfinite(lon)
                        and -90 <= lat <= 90 and -180 <= lon <= 180 and (lat, lon) != (0, 0)):
                    raise ValueError("Invalid Saskatoon tour coordinates")
                record["point"] = [round(lat, 6), round(lon, 6)]
            records.append(record)
    if not records:
        raise ValueError("No published Saskatoon art tour stops")
    return records
