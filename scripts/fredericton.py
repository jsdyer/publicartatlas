"""Read the City of Fredericton's published Art In Public Places web map."""
from html.parser import HTMLParser
from math import atan, degrees, isfinite, sinh
import re

MAP_ID = "74aaf7d94ab046aab94294a0096b2c50"
FREDERICTON = f"https://www.arcgis.com/sharing/rest/content/items/{MAP_ID}/data?f=json"
FREDERICTON_INFO = f"https://fredericton.maps.arcgis.com/home/item.html?id={MAP_ID}"


class Lines(HTMLParser):
    """Read the map's separate title, artist and location lines as plain text."""

    def __init__(self):
        super().__init__()
        self.parts = []

    def handle_starttag(self, tag, attrs):
        if tag in ("br", "p", "div"):
            self.parts.append("\n")

    def handle_data(self, data):
        self.parts.append(data)

    @classmethod
    def read(cls, markup):
        parser = cls()
        parser.feed(markup or "")
        return [" ".join(line.split()) for line in "".join(parser.parts).splitlines() if line.strip()]


def tour_point(geometry, reference):
    if not geometry:
        return None
    sr = geometry.get("spatialReference") or reference
    if sr.get("latestWkid", sr.get("wkid")) not in (102100, 3857):
        raise ValueError("Unexpected Fredericton map coordinate system")
    x, y = geometry["x"], geometry["y"]
    if not all(isinstance(v, (int, float)) and isfinite(v) and abs(v) <= 20037509 for v in (x, y)):
        raise ValueError("Invalid Fredericton map coordinate")
    radius = 6378137
    lat, lon = degrees(atan(sinh(y / radius))), degrees(x / radius)
    if not 45 < lat < 47 or not -68 < lon < -65:
        raise ValueError("Map point falls outside the Fredericton region")
    return [round(lat, 6), round(lon, 6)]


def fredericton_records(webmap):
    records = []
    seen = set()
    layers = [layer for item in webmap["operationalLayers"]
              for layer in item.get("featureCollection", {}).get("layers", [])
              if layer["layerDefinition"].get("name") == "Map Tour layer"]
    if len(layers) != 1:
        raise ValueError("Fredericton map tour layer missing or ambiguous")
    layer = layers[0]
    for feature in layer["featureSet"]["features"]:
        attributes = feature["attributes"]
        feature_id = attributes[layer["layerDefinition"]["objectIdField"]]
        names = Lines.read(attributes["name"])
        if not names or feature_id is None or feature_id in seen:
            raise ValueError("Missing Fredericton title or duplicate tour stop")
        seen.add(feature_id)
        title = names[0]
        year = re.search(r",\s*((?:Installed in )?\d{4})\s*$", title)
        artist = " ".join(names[1:]) or "Artist not supplied"
        caption = Lines.read(attributes["Caption"])
        if caption and re.fullmatch(r"Installed\s+\d{4}", caption[0], re.IGNORECASE):
            caption = caption[1:]
        location = caption[0].rstrip(".") if caption else ""
        # The tour uses the caption's first location line for this group. No
        # neighbourhood is inferred from a coordinate or a street name.
        details = [["Artist", artist]]
        if location:
            details.append(["Tour location", location])
        if year:
            title = title[:year.start()].strip()
            details.append(["Date on tour", year[1]])
        details.append(["City map feature ID", str(feature_id)])
        record = {"t": title, "s": artist, "a": location, "d": details, "l": FREDERICTON_INFO}
        point = tour_point(feature.get("geometry"), webmap.get("spatialReference", {}))
        if point:
            record["point"] = point
        records.append(record)
    if len(records) < 25:
        raise ValueError("Fredericton map tour is unexpectedly small")
    return records
