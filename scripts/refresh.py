#!/usr/bin/env python3
"""Import municipal public-art catalogues and mapped collections."""
import argparse
import csv
import io
import math
import re
from datetime import date, datetime, timezone
import json
from pathlib import Path
import tempfile
import urllib.request

import city_inventories as inventories
from fredericton import FREDERICTON, FREDERICTON_INFO, fredericton_records
from saskatchewan import SASKATOON, SASKATOON_INFO, saskatoon_records

ROOT = Path(__file__).resolve().parents[1]
VANCOUVER = "https://opendata.vancouver.ca/api/explore/v2.1/catalog/datasets/public-art/exports/json?lang=en&timezone=UTC"
ARTISTS = "https://opendata.vancouver.ca/api/explore/v2.1/catalog/datasets/public-art-artists/exports/json?lang=en&timezone=UTC"
MONTREAL = "https://donnees.montreal.ca/dataset/2980db3a-9eb4-4c0e-b7c6-a6584cb769c9/resource/18705524-c8a6-49a0-bca7-92f493e6d329/download/oeuvresdonneesouvertes.json"
VANCOUVER_INFO = "https://opendata.vancouver.ca/explore/dataset/public-art/"
MONTREAL_INFO = "https://www.donneesquebec.ca/recherche/fr/dataset/vmtl-art-public-information-sur-les-oeuvres-de-la-collection-municipale"

CALGARY = "https://data.calgary.ca/api/v3/views/2kp2-hsy7/export.csv"
CALGARY_INFO = "https://data.calgary.ca/d/2kp2-hsy7"
TORONTO = "https://ckan0.cf.opendata.inter.prod-toronto.ca/dataset/bfdc6aa8-7ea6-4225-a3f7-e13d1d2b4018/resource/6bcc0225-14f0-4ff2-908c-48b0c457026e/download/public-art-4326.geojson"
TORONTO_INFO = "https://open.toronto.ca/dataset/public-art/"
CITIES = {
    **inventories.CITIES,
    "Vancouver": ("vancouver.json", VANCOUVER_INFO, "Neighbourhood", "British Columbia"),
    "Montréal": ("montreal.json", MONTREAL_INFO, "Borough", "Quebec"),
    "Calgary": ("calgary.json", CALGARY_INFO, "City area", "Alberta"),
    "Toronto": ("toronto.json", TORONTO_INFO, "Ward", "Ontario"),
    "Fredericton": ("fredericton.json", FREDERICTON_INFO, "Tour location", "New Brunswick"),
    "Saskatoon": ("saskatoon.json", SASKATOON_INFO, "Tour area", "Saskatchewan"),
}


# Calgary repeats ART_ID at separate locations. Check each exported feature
# with its GLOBALID, retaining the full set of published sites and titles.
CSV_EXPORTS = {
    CALGARY: ("Calgary", "GLOBALID", "TITLE ARTIST TAB_NAME ADDRESS WEBSITE POINT",
              "https://data.calgary.ca/resource/2kp2-hsy7.json?$select=count(*)%20as%20rows"),
    inventories.EXPORTS["Edmonton"]: ("Edmonton", "id",
        "url title artists location address location_near year mediums public_art_categories in_progress latitude longitude",
        "https://data.edmonton.ca/resource/3j8x-xkfh.json?$select=count(*)%20as%20rows"),
}


def clean(value):
    text = str(value or "").strip()
    return "" if text.lower() in {"none", "null"} else text


def attach_point(record, latitude, longitude):
    try:
        lat, lon = float(latitude), float(longitude)
    except (ValueError, TypeError):
        return
    if math.isfinite(lat) and math.isfinite(lon) and -90 <= lat <= 90 and -180 <= lon <= 180 and (lat, lon) != (0, 0):
        record["point"] = [round(lat, 6), round(lon, 6)]


def calgary_records(rows):
    records = []
    for row in rows:
        title, artist, area = (clean(row[key]) for key in ("TITLE", "ARTIST", "TAB_NAME"))
        details = [["Artist", artist], ["City area", area], ["Address", clean(row["ADDRESS"])]]
        link = clean(row["WEBSITE"])
        record = {"t": title or "Untitled", "s": artist or "Artist not supplied", "a": area,
                  "d": [[key, value] for key, value in details if value],
                  "l": link if link.startswith("https://") else CALGARY_INFO}
        point = re.fullmatch(r"POINT\s*\(\s*([-\d.]+)\s+([-\d.]+)\s*\)", clean(row["POINT"]))
        if point:
            attach_point(record, point[2], point[1])
        if clean(row["POINT"]) and "point" not in record:
            raise ValueError("Check Calgary point formatting")
        if "point" in record:
            lat, lon = record["point"]
            if not (50 <= lat <= 52 and -115 <= lon <= -113):
                raise ValueError("Check Calgary coordinate order")
        records.append(record)
    return records


def toronto_records(features):
    records = []
    for feature in features:
        row = feature["properties"]
        title, artist = (clean(row[key]) for key in ("TITLE", "ARTIST"))
        ward = re.sub(r"\s*\(\d+\)$", "", clean(row["WARD_FULLNAME"]))
        ward = re.sub(r"\s*-\s*", "-", ward)
        details = [["Artist", artist], ["Ward", ward]]
        for label, key in [("Address", "ADDRESS"), ("Year", "YEAR"), ("Type", "ARTWORK_TYPE"),
                           ("Medium", "MEDIUM"), ("Program", "PROGRAM")]:
            if value := clean(row[key]):
                details.append([label, value])
        record = {"t": title or "Untitled", "s": artist or "Artist not supplied", "a": ward,
                  "d": [[key, value] for key, value in details if value], "l": TORONTO_INFO}
        attach_point(record, row.get("LATITUDE"), row.get("LONGITUDE"))
        records.append(record)
    return records


def download(url):
    request = urllib.request.Request(url, headers={"User-Agent": "CoolCode.ca public-art catalogue"})
    with urllib.request.urlopen(request, timeout=90) as response:
        return response.read().decode("utf-8-sig")


def read_source(url, path):
    text = Path(path).read_text(encoding="utf-8-sig") if path else download(url)
    if url not in CSV_EXPORTS:
        return text
    city, key, fields, count_url = CSV_EXPORTS[url]
    reader = csv.DictReader(io.StringIO(text), strict=True)
    headers = reader.fieldnames or []
    if len(headers) != len(set(headers)) or not {key, *fields.split()}.issubset(headers):
        raise ValueError(f"Review {city} public art CSV columns")
    seen = set()
    for row in reader:
        if None in row or None in row.values():
            raise ValueError(f"Incomplete or shifted {city} public art CSV row")
        identifier = clean(row[key]).casefold()
        if not identifier or identifier in seen:
            raise ValueError(f"Missing or duplicate {city} {key}")
        seen.add(identifier)
    # Compare only live exports to current counts. Historical CSV replays stay offline.
    if not path:
        count, = json.loads(download(count_url))
        if not seen or len(seen) != int(count["rows"]):
            raise ValueError(f"Downloaded {city} rows differ from the publisher count")
    return text


def original_groups(vancouver=None, artists=None, montreal=None, calgary=None, toronto=None, fredericton=None, saskatoon=None):
    works = json.loads(read_source(VANCOUVER, vancouver))
    people = json.loads(read_source(ARTISTS, artists))
    montreal_works = json.loads(read_source(MONTREAL, montreal))
    calgary_works = calgary_records(csv.DictReader(io.StringIO(read_source(CALGARY, calgary))))
    toronto_works = toronto_records(json.loads(read_source(TORONTO, toronto))["features"])
    fredericton_works = fredericton_records(json.loads(read_source(FREDERICTON, fredericton)))
    saskatoon_works = saskatoon_records(json.loads(read_source(SASKATOON, saskatoon)))
    if len(works) < 500 or len(people) < 200 or len(montreal_works) < 200 or len(calgary_works) < 100 or len(toronto_works) < 300 or len(saskatoon_works) < 60:
        raise ValueError("A city download is unexpectedly small; previous data was kept")
    names = {str(p["artistid"]): " ".join(filter(None, [p.get("firstname"), p.get("lastname")])) for p in people}
    groups = {"Vancouver": [], "Montréal": [], "Calgary": calgary_works, "Toronto": toronto_works,
              "Fredericton": fredericton_works, "Saskatoon": saskatoon_works}
    for work in works:
        artists_text = ", ".join(filter(None, (names.get(str(i), "") for i in (work.get("artists") or []))))
        details = [[label, str(value)] for label, value in [("Artist", artists_text), ("Neighbourhood", work.get("neighbourhood")), ("Address", work.get("siteaddress")), ("Material", work.get("primarymaterial")), ("Installed", work.get("yearofinstallation")), ("Status", work.get("status"))] if value]
        groups["Vancouver"].append({"t": work.get("title_of_work") or "Untitled", "s": artists_text or "Artist not supplied", "a": work.get("neighbourhood") or "Vancouver", "d": details, "k": " ".join(str(work.get(k) or "") for k in ("siteaddress", "sitename", "descriptionofwork")), "l": work.get("url") or VANCOUVER_INFO})
        point = work.get("geo_point_2d") or {}
        attach_point(groups["Vancouver"][-1], point.get("lat"), point.get("lon"))
    for work in montreal_works:
        artists_text = ", ".join(p.get("NomCollectif") or " ".join(filter(None, [p.get("Prenom"), p.get("Nom")])) for p in (work.get("Artistes") or []))
        details = [[label, str(value)] for label, value in [("Artist", artists_text), ("Borough", work.get("Arrondissement")), ("Address", work.get("AdresseCivique")), ("Park", work.get("Parc")), ("Material", work.get("MateriauxAng") or work.get("Materiaux")), ("Accession", work.get("NumeroAccession"))] if value]
        groups["Montréal"].append({"t": work.get("Titre") or "Sans titre", "s": artists_text or "Artist not supplied", "a": work.get("Arrondissement") or "Montréal", "d": details, "k": " ".join(str(work.get(k) or "") for k in ("AdresseCivique", "Parc", "Batiment")), "l": MONTREAL_INFO})
        attach_point(groups["Montréal"][-1], work.get("CoordonneeLatitude"), work.get("CoordonneeLongitude"))
    return groups


def refresh(retrieved=None, inventories_only=False, **paths):
    dest = ROOT / "web/data"
    dest.mkdir(parents=True, exist_ok=True)
    now = datetime.now(timezone.utc)
    stamp = (retrieved or now.date()).isoformat()
    index_path = dest / "index.json"
    previous = json.loads(index_path.read_text()) if index_path.exists() else {}
    full_live_check = not inventories_only and not retrieved and not any(paths.values())
    entries = []
    groups = {}
    for city, url in inventories.EXPORTS.items():
        groups[city] = inventories.read_inventory(city, read_source(url, paths.pop(city.lower(), None)))
    if inventories_only:
        if any(paths.values()):
            raise ValueError("Other city files cannot be used with --inventories-only")
        for group in previous["groups"]:
            if group["code"] not in groups:
                group.setdefault("retrieved", previous["retrieved"])
                entries.append(group)
    else:
        groups = {**original_groups(**paths), **groups}
    for city, records in groups.items():
        records.sort(key=lambda r: r["t"])
        filename, source, area_label, province = CITIES[city]
        atomic_json(dest / filename, records)
        entries.append({"code": city, "name": city, "file": filename, "count": len(records), "source": source, "areaLabel": area_label, "province": province, "retrieved": stamp})
    index = {"groups": entries, "count": sum(g["count"] for g in entries),
             "retrieved": max(g["retrieved"] for g in entries),
             "edition": "City catalogues with individual retrieval dates", "source": VANCOUVER_INFO}
    if full_live_check:
        index["checked_at"] = now.isoformat(timespec="seconds").replace("+00:00", "Z")
    elif previous.get("checked_at"):
        index["checked_at"] = previous["checked_at"]
    atomic_json(index_path, index)
    print(", ".join(f"{city}: {len(records)}" for city, records in groups.items()))


def atomic_json(path, value):
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent, delete=False) as handle:
        json.dump(value, handle, ensure_ascii=False, separators=(",", ":"))
        temporary = Path(handle.name)
    temporary.replace(path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--vancouver")
    parser.add_argument("--artists")
    parser.add_argument("--montreal")
    parser.add_argument("--calgary")
    parser.add_argument("--toronto")
    parser.add_argument("--fredericton")
    parser.add_argument("--saskatoon")
    for city in inventories.EXPORTS:
        parser.add_argument("--" + city.lower())
    parser.add_argument("--inventories-only", action="store_true", help="Refresh Edmonton, Ottawa, Surrey and Victoria only")
    parser.add_argument("--retrieved", type=date.fromisoformat, help="Retrieval date of a saved set of source files")
    args = parser.parse_args()
    refresh(**vars(args))
