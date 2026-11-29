#!/usr/bin/env python3
"""Import the public-art catalogues of Vancouver and Montréal."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import tempfile
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
VANCOUVER = "https://opendata.vancouver.ca/api/explore/v2.1/catalog/datasets/public-art/exports/json?lang=en&timezone=UTC"
ARTISTS = "https://opendata.vancouver.ca/api/explore/v2.1/catalog/datasets/public-art-artists/exports/json?lang=en&timezone=UTC"
MONTREAL = "https://donnees.montreal.ca/dataset/2980db3a-9eb4-4c0e-b7c6-a6584cb769c9/resource/18705524-c8a6-49a0-bca7-92f493e6d329/download/oeuvresdonneesouvertes.json"
VANCOUVER_INFO = "https://opendata.vancouver.ca/explore/dataset/public-art/"
MONTREAL_INFO = "https://www.donneesquebec.ca/recherche/fr/dataset/vmtl-art-public-information-sur-les-oeuvres-de-la-collection-municipale"


def read_json(url, path):
    if path:
        return json.loads(Path(path).read_text(encoding="utf-8-sig"))
    request = urllib.request.Request(url, headers={"User-Agent": "CoolCode.ca public-art catalogue"})
    with urllib.request.urlopen(request, timeout=90) as response:
        return json.load(response)


def refresh(vancouver=None, artists=None, montreal=None):
    works = read_json(VANCOUVER, vancouver)
    people = read_json(ARTISTS, artists)
    montreal_works = read_json(MONTREAL, montreal)
    if len(works) < 500 or len(people) < 200 or len(montreal_works) < 200:
        raise ValueError("A city download is unexpectedly small; previous data was kept")
    names = {str(p["artistid"]): " ".join(filter(None, [p.get("firstname"), p.get("lastname")])) for p in people}
    groups = {"Vancouver": [], "Montréal": []}
    for work in works:
        artists_text = ", ".join(filter(None, (names.get(str(i), "") for i in (work.get("artists") or []))))
        details = [[label, str(value)] for label, value in [("Artist", artists_text), ("Neighbourhood", work.get("neighbourhood")), ("Address", work.get("siteaddress")), ("Material", work.get("primarymaterial")), ("Installed", work.get("yearofinstallation")), ("Status", work.get("status"))] if value]
        groups["Vancouver"].append({"t": work.get("title_of_work") or "Untitled", "s": artists_text or "Artist not supplied", "a": work.get("neighbourhood") or "Vancouver", "d": details, "k": " ".join(str(work.get(k) or "") for k in ("siteaddress", "sitename", "descriptionofwork")), "l": work.get("url") or VANCOUVER_INFO})
    for work in montreal_works:
        artists_text = ", ".join(p.get("NomCollectif") or " ".join(filter(None, [p.get("Prenom"), p.get("Nom")])) for p in (work.get("Artistes") or []))
        details = [[label, str(value)] for label, value in [("Artist", artists_text), ("Borough", work.get("Arrondissement")), ("Address", work.get("AdresseCivique")), ("Park", work.get("Parc")), ("Material", work.get("MateriauxAng") or work.get("Materiaux")), ("Accession", work.get("NumeroAccession"))] if value]
        groups["Montréal"].append({"t": work.get("Titre") or "Sans titre", "s": artists_text or "Artist not supplied", "a": work.get("Arrondissement") or "Montréal", "d": details, "k": " ".join(str(work.get(k) or "") for k in ("AdresseCivique", "Parc", "Batiment")), "l": MONTREAL_INFO})
    dest = ROOT / "web/data"
    dest.mkdir(parents=True, exist_ok=True)
    entries = []
    for city, records in groups.items():
        records.sort(key=lambda r: r["t"])
        filename = "vancouver.json" if city == "Vancouver" else "montreal.json"
        atomic_json(dest / filename, records)
        entries.append({"code": city, "name": city, "file": filename, "count": len(records)})
    atomic_json(dest / "index.json", {"groups": entries, "count": sum(map(len, groups.values())), "retrieved": datetime.now(timezone.utc).date().isoformat(), "edition": "City catalogues; retrieved date shown", "source": VANCOUVER_INFO})
    print(f'Saved {len(works)} Vancouver and {len(montreal_works)} Montréal works')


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
    args = parser.parse_args()
    refresh(args.vancouver, args.artists, args.montreal)
