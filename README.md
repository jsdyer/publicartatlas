# Public Art Atlas

Search municipal public art records in Calgary, Fredericton, Montréal, Saskatoon, Toronto and Vancouver. The city and area filters, artist search and map links work without a CoolCode account.

<!-- coolcode:guide -->
Choose Load street map to see all matching locations. Select a number to zoom in or browse records at the same spot. Use Fit results to return to the full set. Choose a city within a province. Filter by Calgary city area, Fredericton tour location, Montréal borough, Saskatoon tour area, Toronto ward or Vancouver neighbourhood. The city guides show record counts for each published area. Search for an artist, street, title or material when supplied. Each record links to its municipal source or the publisher’s artwork link. OpenStreetMap links use the published coordinates. Use “Link to this search” to share the city, area and search text.
<!-- /coolcode:guide -->

## Street map
The optional map uses a local copy of Leaflet 1.9.4 (licence in `web/vendor/LEAFLET-LICENSE`). Opening it requests street tiles from OpenStreetMap, which receives the viewed area and your IP address. Following a direct OpenStreetMap link shares that point. Search text stays in your browser unless you share the search URL. No device location permission is requested.

All filtered records with usable Canadian coordinates appear, including matches beyond the first page of cards. A number groups nearby pins at the current zoom. Records without coordinates remain searchable. Locations are source estimates and may identify a site rather than a particular entrance. Check access and status with the publisher.

## Data and attribution

| City | Coverage and source | Licence |
| --- | --- | --- |
| Calgary | [Public Art](https://data.calgary.ca/d/2kp2-hsy7), the city's public art locations inventory. The city groups these records by downtown or quadrant. | [City of Calgary Open Data Terms of Use](https://data.calgary.ca/d/Open-Data-Terms/u45n-7awa) |
| Fredericton | The City’s [Art In Public Places web map](https://fredericton.maps.arcgis.com/home/item.html?id=74aaf7d94ab046aab94294a0096b2c50) supplies titles, artist credits, tour dates, locations and pins in and around Fredericton. The municipal open data portal features the public-art tour. | Contains information licensed under the [Open Government Licence – City of Fredericton](https://data-fredericton.opendata.arcgis.com/pages/open-data-license). |
| Montréal | [Art public – information sur les œuvres de la collection municipale](https://www.donneesquebec.ca/recherche/fr/dataset/vmtl-art-public-information-sur-les-oeuvres-de-la-collection-municipale) supplies borough, park and material information. | CC BY 4.0, Ville de Montréal |
| Saskatoon | The City’s [Public Art collection](https://www.saskatoon.ca/community-culture-heritage/arts-grants/public-art) links its [StoryMap](https://storymaps.arcgis.com/stories/8e3cdb77cf5b47be8ba67c2a90193f56). Each record represents one stop in a city-defined tour area. A work at several sites can appear more than once. | City of Saskatoon, [Open Data](https://www.saskatoon.ca/services-residents/connect-your-city/open-data). |
| Toronto | [Public Art](https://open.toronto.ca/dataset/public-art/) includes the Public Art & Monuments Collection and Percent for Public Art inventory. The program and commissioning details vary by work. | Contains information licensed under the Open Government Licence – Toronto. |
| Vancouver | The [Public Art registry](https://opendata.vancouver.ca/explore/dataset/public-art/) and its artist register supply titles, neighbourhoods, installation years and status. | City of Vancouver Open Government Licence |

The catalogue counts source records, including separately published locations or titles in a series. The retrieval date records when the source files were fetched. Each city defines its own collection. Map links identify the coordinates supplied by the publisher. Check the publisher for current access, hours and status. The app republishes factual catalogue fields and credits. Searches run locally. Following a map link sends the artwork coordinates to OpenStreetMap.

[Browse the Beaverbrook Sculpture Garden](https://coolcode.ca/publicartatlas/places/fredericton-beaverbrook-sculpture-garden/) to find works the City labels at that specific site. Fredericton’s map geometry is converted from Web Mercator to WGS84 for the map links. The tour also includes university, airport and gallery locations. Its dates describe the works as labelled in the tour. The source records locations at capture. Check the venue for current access.

[Browse River Landing](https://coolcode.ca/publicartatlas/places/saskatoon-river-landing-public-art/) to see the stops in the City of Saskatoon’s named tour area and open the full search. Each original source retains its own artwork and image rights. The app publishes factual catalogue fields and artist credits from the tours.

## Refresh and publication

Run `python3 scripts/refresh.py` to download all six municipal sources and Vancouver's artist register. It validates source sizes before writing the city files and index. For previously downloaded official exports use `--vancouver` and `--artists` (JSON), `--montreal` (JSON), `--calgary` (CSV), `--toronto` (WGS84 GeoJSON), `--fredericton` (ArcGIS web map item data JSON) and `--saskatoon` (ArcGIS StoryMap item data JSON). For a replay of older source files, use the actual date on which all inputs were retrieved via `--retrieved YYYY-MM-DD`. Inspect the generated records, dates and counts before publication.

Run `node --test tests/*.test.mjs`, `python3 -m unittest discover -s tests -v`, `python3 scripts/build.py` and `python3 tests/browser_smoke.py`. Push the reviewed changes to main to publish through the existing GitHub Pages workflow. Data refreshes are manual.

## Expand or customize

Edit `web/config.json` to change the starting city, query, related links or static examples. Each example specifies a slug, title, city, query and optional exact area as recorded in the city's data file. Build again to generate the guide pages and sitemap. To add another source, add its importer and area label in `scripts/refresh.py`, register the city's source and licence, then refresh and test. Only the selected city file is loaded by the browser.
