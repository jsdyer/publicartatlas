"""Build city guides, source-backed searches and the project sitemap."""
from collections import Counter
from html import escape
import json
from pathlib import Path
import unicodedata
from urllib.parse import urlencode, urlsplit
import xml.etree.ElementTree as ET


def normalise(value):
    return ''.join(c for c in unicodedata.normalize('NFKD', str(value).lower()) if not unicodedata.combining(c))


def record_card(record, source):
    details = ''.join(f'<dt>{escape(str(k))}</dt><dd>{escape(str(v))}</dd>' for k, v in record.get('d', []))
    link = record.get('l', source)
    if urlsplit(link).scheme != 'https':
        link = source
    map_link = ''
    if record.get('point'):
        lat, lon = record['point']
        map_link = f' <a href="https://www.openstreetmap.org/?mlat={lat}&amp;mlon={lon}#map=17/{lat}/{lon}" rel="noreferrer">View on map</a>'
    return (f'<article class="record"><h3>{escape(record["t"])}</h3><p>{escape(record.get("s", ""))}</p>'
            f'<dl>{details}</dl><a href="{escape(link, quote=True)}">Original source</a>{map_link}</article>')


def area_directory(group, records):
    counts = Counter(record['a'] for record in records if record.get('a') and record['a'] != group['name'])
    if not counts:
        return ''
    entries = []
    for name, count in sorted(counts.items(), key=lambda pair: normalise(pair[0])):
        params = urlencode({'area': group['code'], 'q': '', 'district': name})
        entries.append(f'<li><a href="../../?{escape(params)}">{escape(name)} ({count:,})</a></li>')
    return f'<h2>Browse by {escape(group["areaLabel"].lower())}</h2><ul class="area-counts">{"".join(entries)}</ul>'


def build_results(root, stage, tool):
    config_path, index_path = root / 'web/config.json', root / 'web/data/index.json'
    if not config_path.exists() or not index_path.exists():
        return ''
    config = json.loads(config_path.read_text(encoding='utf-8'))
    index = json.loads(index_path.read_text(encoding='utf-8'))
    groups = {g['code']: g for g in index['groups']}
    catalogues = {g['code']: json.loads((index_path.parent / g['file']).read_text(encoding='utf-8')) for g in groups.values()}
    directory = stage / 'places'
    directory.mkdir(exist_ok=True)
    base = f"https://coolcode.ca/{tool['id']}/"
    city_routes, examples = [], []
    definitions = []
    for group in sorted(groups.values(), key=lambda g: (g.get('province', ''), normalise(g['name']))):
        place = ', '.join(filter(None, [group['name'], group.get('province')]))
        slug = Path(group['file']).stem + '-public-art'
        definitions.append((True, slug, f'Public art in {place}', group['code'], '', ''))
    for slug, title, group_code, query, *area in config['examples']:
        definitions.append((False, slug, title, group_code, query, area[0] if area else ''))

    for city_page, slug, title, code, query, area in definitions:
        if code not in groups:
            continue
        group = groups[code]
        tokens = normalise(query).split()
        hits = []
        for record in catalogues[code]:
            fields = [record.get(key, '') for key in ('t', 's', 'a', 'k')] + [str(record.get('d', []))]
            if (not area or record.get('a') == area) and all(token in normalise(' '.join(fields)) for token in tokens):
                hits.append(record)
        if not hits:
            continue
        destination = directory / slug
        destination.mkdir()
        url = base + 'places/' + slug + '/'
        filters = {'area': code, 'q': query}
        if area:
            filters['district'] = area
        search_link = '../../?' + escape(urlencode(filters))
        scope = config.get('city_notes', {}).get(code, config['source_note'])
        mapped = sum(bool(record.get('point')) for record in hits)
        measurement = f'{len(hits):,} matching records in {group["name"]}. {mapped:,} have map coordinates.'
        cards = ''.join(record_card(record, group['source']) for record in hits[:10])
        areas = area_directory(group, hits) if city_page else ''
        examples_heading = 'Records' if len(hits) <= 10 else 'First ten records by title'
        body = f'''<!doctype html><html lang="en-CA"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{escape(title)} · Public Art Atlas</title><meta name="description" content="{escape(title, quote=True)}. {escape(measurement, quote=True)}"><link rel="canonical" href="{url}"><link rel="stylesheet" href="../../style.css"><script defer src="/assets/tool-metrics.js" referrerpolicy="no-referrer"></script></head><body data-tool-id="{tool['id']}"><header><a href="https://coolcode.ca/">CoolCode.ca</a><a href="../../">{escape(tool['title'])}</a></header><main><h1>{escape(title)}</h1><p>{escape(measurement)}</p><p>{escape(scope)} Retrieved {escape(group.get('retrieved', index['retrieved']))}.</p><p><a href="{search_link}">Explore all matching records</a> · <a href="../">Browse cities and examples</a></p>{areas}<h2>{examples_heading}</h2><div class="results">{cards}</div><p>{escape(config['credit'])}</p><p><a href="{escape(group['source'], quote=True)}">About the source dataset</a></p><p>No CoolCode account · No ads · <a href="/about/#our-commitments">How CoolCode works</a></p></main></body></html>'''
        (destination / 'index.html').write_text(body, encoding='utf-8')
        (city_routes if city_page else examples).append((slug, title, url, len(hits)))

    def links(prefix):
        cities = ''.join(f'<li><a href="{prefix}{slug}/">{escape(title)}</a><small>{count:,} records</small></li>' for slug, title, _, count in city_routes)
        choices = ''.join(f'<li><a href="{prefix}{slug}/">{escape(title)}</a></li>' for slug, title, _, _ in examples)
        return f'<h2>Browse by city and province</h2><ul class="city-pages">{cities}</ul><h2>Explore examples</h2><ul>{choices}</ul>'

    directory_html = f'''<!doctype html><html lang="en-CA"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Public art by city and province · Public Art Atlas</title><meta name="description" content="Browse municipal public art catalogues by city, province and area with artist credits, map locations and links to the original sources."><link rel="canonical" href="{base}places/"><link rel="stylesheet" href="../style.css"><script defer src="/assets/tool-finder.js" referrerpolicy="no-referrer"></script></head><body><header><a href="https://coolcode.ca/">CoolCode.ca</a><a href="../">{escape(tool['title'])}</a></header><main><h1>Public art by place</h1><p>{escape(config['source_note'])}</p>{links('./')}</main></body></html>'''
    (directory / 'index.html').write_text(directory_html, encoding='utf-8')
    xml = ET.Element('urlset', xmlns='http://www.sitemaps.org/schemas/sitemap/0.9')
    for url in [base, base + 'places/'] + [route[2] for route in city_routes + examples]:
        ET.SubElement(ET.SubElement(xml, 'url'), 'loc').text = url
    ET.ElementTree(xml).write(stage / 'sitemap.xml', encoding='utf-8', xml_declaration=True)
    return f'<section class="sample-pages">{links("./places/")}<a href="./places/">All cities and examples</a></section>'
