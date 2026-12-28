"""Check the built explorer at a project subpath and phone width."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import os
import shutil
import tempfile
import threading
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]

class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

def check_pins(page, base):
    page.set_viewport_size({'width': 320, 'height': 568})
    page.goto(base + '#pins=ottawa&view=play')
    picks = page.locator('#pin-picks button')
    assert picks.all_text_contents() == ['2', '15', '30']
    box = page.locator('#pin-picks').bounding_box()
    assert box['y'] + box['height'] < 550
    screenshots = ROOT / 'browser-checks'
    screenshots.mkdir(exist_ok=True)
    page.screenshot(path=screenshots / 'pin-question-phone.png')
    picks.last.press('Enter')
    assert 'You picked 30.' in page.inner_text('#pin-result')
    assert '2 map pins · 30 records' in page.inner_text('#pin-result')
    groups = page.locator('.pin-marks')
    assert [g.locator('button').count() for g in groups.all()] == [21, 9]
    assert 'Re-cycle' in page.inner_text('#pin-detail')
    page.locator('#pins').screenshot(path=screenshots / 'pin-answer-phone.png', animations='disabled')
    page.click('#pin-forward')
    assert 'Rideau Canal Skaters' in page.inner_text('#pin-detail')
    assert page.url == base + '#pins=ottawa&view=answer&record=454'
    page.reload()
    page.click('#pin-record')
    page.wait_for_selector('.picked-record')
    assert 'Rideau Canal Skaters' in page.inner_text('.picked-record')
    assert page.input_value('#query') == 'Bicycle Racks'
    assert not page.locator('#pins').is_visible()
    page.goto(base + '#pins=ottawa&view=answer')
    groups.last.locator('button').first.click()
    assert 'Pin 2' in page.inner_text('#pin-detail')
    assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
    page.click('#pin-next')
    assert page.url == base + '#pins=workshops&view=play'
    picks.nth(1).click()
    assert 'Correct!' in page.inner_text('#pin-result')
    assert '3 map pins · 7 records' in page.inner_text('#pin-result')
    page.click('#pin-again')
    assert picks.first.is_visible()
    page.click('#pin-open')
    page.wait_for_selector('.record')
    assert page.locator('#results .record').count() == 7
    assert page.input_value('#group') == 'Ottawa'
    page.set_viewport_size({'width': 390, 'height': 844})

def main():
    with tempfile.TemporaryDirectory() as temporary:
        shutil.copytree(ROOT / 'dist', Path(temporary) / 'example-tool')
        server = ThreadingHTTPServer(('127.0.0.1', 0), partial(QuietHandler, directory=temporary))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH'))
                page = browser.new_page(viewport={'width': 390, 'height': 844})
                errors = []
                page.on('pageerror', lambda error: errors.append(str(error)))
                page.route('https://**/*', lambda route: route.abort())
                tiles = []
                def fail_tile(route):
                    tiles.append(route.request.url)
                    route.abort()
                page.route('https://tile.openstreetmap.org/**', fail_tile)
                base = f'http://127.0.0.1:{server.server_port}/example-tool/'
                check_pins(page, base)
                page.goto(base)
                page.wait_for_selector('#pin-picks button')
                page.wait_for_selector('.record', timeout=30000)
                assert 'matching record' in page.locator('#status').inner_text()
                assert page.locator('#query').bounding_box()['y'] < 844
                assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
                assert not tiles
                page.set_viewport_size({'width': 320, 'height': 760})
                page.click('#map-toggle')
                page.wait_for_selector('.atlas-pin')
                page.wait_for_function("document.querySelector('#map-notice').textContent.includes('streets')")
                assert tiles and page.locator('.atlas-pin.grouped').count()
                first = page.locator('#results .record:has(.show-pin)').first
                name = first.locator('h3').inner_text()
                first.locator('.show-pin').click()
                assert page.locator('#map-selection h3').inner_text() == name
                assert 'mlat=' in page.locator('#map-selection a[href*="openstreetmap"]').get_attribute('href')
                assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
                page.click('#map-fit')
                assert not page.locator('#map-selection h3').count()
                page.locator('.atlas-pin.grouped').first.click()
                page.click('#map-toggle')
                assert not page.locator('#map-panel').is_visible()
                page.set_viewport_size({'width': 390, 'height': 844})
                page.locator('#query').fill('<img src=x onerror=alert(1)>')
                page.wait_for_timeout(350)
                assert page.locator('#results img').count() == 0
                assert not page.locator('#map-tools').is_visible()
                assert '0 matching records' in page.locator('#status').inner_text()
                page.select_option('#group', 'Toronto')
                page.wait_for_function("document.querySelector('#district option[value=\"Spadina-Fort York\"]') !== null")
                page.select_option('#district', 'Spadina-Fort York')
                page.fill('#query', '18 Niches')
                page.wait_for_selector('.record')
                assert '18 Niches' in page.locator('.record h3').all_text_contents()
                tile_count = len(tiles)
                page.locator('#results .near').first.press('Enter')
                assert page.inner_text('#art-title') == '18 Niches'
                assert page.locator('#neighbours button').count() == 4
                next_work = page.locator('#neighbours strong').first.inner_text()
                page.locator('#neighbours button').first.click()
                assert page.inner_text('#art-title') == next_work
                page.click('#back-art')
                assert page.inner_text('#art-title') == '18 Niches'
                page.keyboard.press('Escape')
                assert not page.locator('#gallery').is_visible()
                assert page.input_value('#query') == '18 Niches'
                assert page.input_value('#district') == 'Spadina-Fort York'
                page.click('#shuffle')
                assert page.inner_text('#art-title') == '18 Niches'
                page.click('#close-art')
                assert len(tiles) == tile_count
                assert 'mlat=' in page.get_by_text('OpenStreetMap ↗', exact=True).first.get_attribute('href')
                share = page.locator('#share').get_attribute('href')
                page.goto(share)
                page.wait_for_selector('.record')
                assert page.input_value('#district') == 'Spadina-Fort York'
                assert page.input_value('#query') == '18 Niches'
                page.click('#clear')
                assert page.input_value('#group') == 'Toronto'
                assert not page.input_value('#query') and not page.input_value('#district')
                page.click('#browse-list')
                assert page.locator('#results').evaluate('el => document.activeElement === el')
                page.get_by_role('link', name='Public art in downtown Calgary', exact=True).click()
                assert page.get_by_role('link', name='About the source dataset').get_attribute('href') == 'https://data.calgary.ca/d/2kp2-hsy7'
                page.get_by_role('link', name='Explore all matching records').click()
                page.wait_for_selector('.record')
                assert page.input_value('#group') == 'Calgary' and page.input_value('#district') == 'Downtown'
                assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
                page.get_by_role('link', name='Public art in Fredericton, New Brunswick', exact=True).click()
                garden = page.get_by_role('link', name='Sculpture Garden, Beaverbrook Art Gallery, 703 Queen Street (6)')
                garden.click()
                page.wait_for_selector('.record')
                assert page.locator('.record').count() == 6
                assert page.locator('.record h3').all_text_contents().count('King and Queen (Cornuti)') == 1
                share = page.locator('#share').get_attribute('href')
                page.goto(share)
                page.wait_for_selector('.record')
                assert page.input_value('#group') == 'Fredericton' and page.input_value('#district').startswith('Sculpture Garden')
                page.get_by_role('link', name='Public art at River Landing in Saskatoon', exact=True).click()
                page.get_by_role('link', name='Explore all matching records').click()
                page.wait_for_selector('.record')
                assert page.input_value('#group') == 'Saskatoon' and page.input_value('#district') == 'River Landing'
                page.fill('#query', 'Launch Time')
                assert page.locator('.record').count() == 1
                assert '52.122516' in page.get_by_text('OpenStreetMap ↗', exact=True).get_attribute('href')
                assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
                page.click('#map-toggle')
                page.locator('.atlas-pin').first.press('Enter')
                assert 'Launch Time' in page.locator('#map-selection h3').inner_text()
                page.set_viewport_size({'width': 320, 'height': 760})
                for city, term in [('Victoria', 'Hands of Time'), ('Ottawa', 'Bank Street Bicycle Racks'),
                                   ('Edmonton', 'City Hall'), ('Surrey', 'Clayton Community Centre')]:
                    page.select_option('#group', city)
                    page.locator('#suggestions').get_by_text(term, exact=True).click()
                    page.wait_for_selector('.record')
                    assert page.input_value('#group') == city and page.input_value('#query') == term
                    assert 'Catalogue retrieved' in page.locator('#city-note').inner_text()
                    assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth'), city
                    page.click('#map-toggle')
                    page.locator('.atlas-pin').first.wait_for()
                static = browser.new_context(java_script_enabled=False)
                offline = static.new_page()
                offline.goto(f'http://127.0.0.1:{server.server_port}/example-tool/places/')
                offline.get_by_role('link', name='Sculpture Garden at the Beaverbrook Art Gallery in Fredericton').click()
                assert offline.get_by_role('heading', name='King and Queen (Cornuti)').is_visible()
                assert offline.get_by_role('link', name='About the source dataset').get_attribute('href').startswith('https://fredericton.maps.arcgis.com/')
                static.close()
                assert not errors, errors
                browser.close()
        finally:
            server.shutdown()
    print('Browser checks passed for the pin game, map, catalogue searches and mobile layout')

if __name__ == '__main__':
    main()
