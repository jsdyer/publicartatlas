# Public Art Atlas

Search municipal public art records in Calgary, Montréal, Toronto and Vancouver. The city and area filters, artist search and map links work without a CoolCode account.

<!-- coolcode:guide -->
Choose a city, then filter by Calgary city area, Montréal borough, Toronto ward or Vancouver neighbourhood. Search for an artist, street, title or material when supplied. Each record links to its municipal source or the publisher’s artwork link. OpenStreetMap links use the published coordinates. Use “Link to this search” to share the city, area and search text.
<!-- /coolcode:guide -->

## Data and attribution

| City | Coverage and source | Licence |
| --- | --- | --- |
| Calgary | [Public Art](https://data.calgary.ca/d/2kp2-hsy7), the city's public art locations inventory. The city groups these records by downtown or quadrant. | [City of Calgary Open Data Terms of Use](https://data.calgary.ca/d/Open-Data-Terms/u45n-7awa) |
| Montréal | [Art public – information sur les œuvres de la collection municipale](https://www.donneesquebec.ca/recherche/fr/dataset/vmtl-art-public-information-sur-les-oeuvres-de-la-collection-municipale) supplies borough, park and material information. | CC BY 4.0, Ville de Montréal |
| Toronto | [Public Art](https://open.toronto.ca/dataset/public-art/) includes the Public Art & Monuments Collection and Percent for Public Art inventory. The program and commissioning details vary by work. | Contains information licensed under the Open Government Licence – Toronto. |
| Vancouver | The [Public Art registry](https://opendata.vancouver.ca/explore/dataset/public-art/) and its artist register supply titles, neighbourhoods, installation years and status. | City of Vancouver Open Government Licence |

The catalogue counts source records, including separately published locations or titles in a series. The retrieval date records when the source files were fetched. Each city defines its own collection. Map links identify the coordinates supplied by the publisher. Check the publisher for current access, hours and status. The app republishes factual catalogue fields and credits. Searches run locally. Following a map link sends the artwork coordinates to OpenStreetMap.

## Refresh and publication

Run `python3 scripts/refresh.py` to download all four catalogues and Vancouver's artist register. It validates source sizes before writing the city files and index. For previously downloaded official exports use `--vancouver` and `--artists` (JSON), `--montreal` (JSON), `--calgary` (CSV) and `--toronto` (WGS84 GeoJSON). For a replay of older source files, use the actual date on which all inputs were retrieved via `--retrieved YYYY-MM-DD`. Inspect the generated records, dates and counts before publication.

Run `node --test tests/*.test.mjs`, `python3 -m unittest discover -s tests -v`, `python3 scripts/build.py` and `python3 tests/browser_smoke.py`. Push the reviewed changes to main to publish through the existing GitHub Pages workflow. Data refreshes are manual.

## Expand or customize

Edit `web/config.json` to change the starting city, query, related links or static examples. Each example specifies a slug, title, city, query and optional exact area as recorded in the city's data file. Build again to generate the guide pages and sitemap. To add another source, add its importer and area label in `scripts/refresh.py`, register the city's source and licence, then refresh and test. Only the selected city file is loaded by the browser.
