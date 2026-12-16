"""Municipal inventory snapshots. Keep separate locations, even for repeated titles."""
import csv
from datetime import datetime, timezone
from html import unescape
import io
import json
import re

ITEM = "https://www.arcgis.com/home/item.html?id="
CITIES = {
    "Edmonton": ("edmonton.json", "https://data.edmonton.ca/d/3j8x-xkfh", "Location", "Alberta"),
    "Ottawa": ("ottawa.json", ITEM + "aa10265146544486afff07961ee95356", "Site or address", "Ontario"),
    "Surrey": ("surrey.json", ITEM + "ec27b49273754e9296ee5f86326e8a4a", "Location", "British Columbia"),
    "Victoria": ("victoria.json", ITEM + "12f130943db54a67a97530270e5e4836", "Art type", "British Columbia"),
}
QUERY = "/query?where=1%3D1&outFields=%2A&outSR=4326&f=json"
EXPORTS = {
    "Edmonton": "https://data.edmonton.ca/api/v3/views/3j8x-xkfh/export.csv",
    "Ottawa": "https://maps.ottawa.ca/arcgis/rest/services/OfficialPlan/MapServer/138" + QUERY,
    "Surrey": "https://services5.arcgis.com/YRpe0VKTJytZSSIB/arcgis/rest/services/public%20art/FeatureServer/0" + QUERY,
    "Victoria": "https://maps.victoria.ca/server/rest/services/OpenData/OpenData_SurfaceAssets/MapServer/1" + QUERY,
}
# Broad bounds catch swapped axes, missing-value placeholders and projected coordinates.
BOUNDS = {
    "Edmonton": (53, 54, -114, -113), "Ottawa": (44.7, 46, -77, -75),
    "Surrey": (49, 49.3, -123, -122.5), "Victoria": (48.3, 48.6, -123.6, -123.1),
}


def plain(value):
    text = re.sub(r"<br\s*/?>", " · ", str(value or ""), flags=re.I)
    return " ".join(unescape(re.sub(r"<[^>]+>", " ", text)).split())


def record(city, title, artist, area, details, lat, lon, link=None):
    result = {"t": plain(title) or "Untitled", "s": plain(artist) or "Artist not supplied",
              "a": plain(area), "d": [[k, plain(v)] for k, v in details if plain(v)],
              "l": link or CITIES[city][1]}
    try:
        lat, lon = float(lat), float(lon)
    except (ValueError, TypeError):
        return result
    south, north, west, east = BOUNDS[city]
    if south <= lat <= north and west <= lon <= east:
        result["point"] = [round(lat, 6), round(lon, 6)]
    return result


def edmonton_rows(text):
    for r in csv.DictReader(io.StringIO(text)):
        if r["in_progress"].lower() not in ("true", "false") or (r["year"] and not r["year"].isdigit()):
            raise ValueError("Check Edmonton year and project status formatting")
        link = r["url"].strip()
        details = [("Location", r["location"]), ("Address", r["address"]), ("Near", r["location_near"]),
                   ("Year", r["year"]), ("Materials", r["mediums"]), ("Categories", r["public_art_categories"])]
        if r["in_progress"].lower() == "true":
            details.append(("Status in catalogue", "In progress"))
        item = record("Edmonton", r["title"], r["artists"], r["location"], details, r["latitude"], r["longitude"],
                      link if link.startswith("https://www.edmontonarts.ca/public-art/") else None)
        if (r["latitude"] or r["longitude"]) and "point" not in item:
            raise ValueError("Check Edmonton coordinate formatting")
        yield item


def municipal_rows(city, text):
    data = json.loads(text)
    if data.get("exceededTransferLimit") or data.get("spatialReference", {}).get("wkid") != 4326:
        raise ValueError(f"{city} needs a complete WGS84 export")
    for feature in data["features"]:
        r = feature["attributes"]
        # Use transformed geometry. Surrey's legacy latitude and longitude labels are reversed.
        point = feature.get("geometry") or {}
        lat, lon = point.get("y"), point.get("x")
        if city == "Victoria":
            if plain(r["Type"]).lower() != "public art":
                continue
            year = datetime.fromtimestamp(r["InstallDate"] / 1000, timezone.utc).year if r.get("InstallDate") is not None else ""
            details = [("Type", r["ArtType"]), ("Project", r["ArtProject"]), ("Installed", year),
                       ("Materials", r["MediumMaterials"]), ("City ID", r["InfrastructureID"])]
            yield record(city, r["Title"], r["Artist"], r["ArtType"], details, lat, lon)
        elif city == "Surrey":
            yield record(city, r["ARTWORK"], r["ARTIST_NAME"], r["LOCATION"], [("Location", r["LOCATION"])], lat, lon)
        elif city == "Ottawa":
            details = [("Site", r["LOCATION_NOTES"]), ("Address", r["ADDRESS"]), ("Adresse", r["ADDRESS_FR"]),
                       ("Inventory ID", r["UNIQUE_ID"])]
            if r["NAME_FR"] != r["NAME"]:
                details.append(("French listing", r["NAME_FR"]))
            yield record(city, r["NAME"], "", r["LOCATION_NOTES"] or r["ADDRESS"], details, lat, lon)


def read_inventory(city, text):
    rows = list(edmonton_rows(text) if city == "Edmonton" else municipal_rows(city, text))
    minimum = {"Edmonton": 200, "Ottawa": 150, "Surrey": 100, "Victoria": 100}
    if len(rows) < minimum[city] or sum("point" in row for row in rows) < .9 * len(rows):
        raise ValueError(f"Check {city} export size and map coverage before replacing the catalogue")
    return rows
