"""Render social images from real pages and styles, not a parallel poster design.

Run after build.py. Only the fixed listening overlay is suppressed; main content
is captured at its native desktop width, with its original typography and spacing.
The web page itself and all source styles are left untouched.
"""
from pathlib import Path
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from functools import partial
from threading import Thread
from urllib.parse import urlsplit, unquote
import asyncio
import hashlib
import json
import os
import shutil
import sys

from playwright.async_api import async_playwright
from preview_network_policy import youtube_family_request

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / 'dist'
BASE = os.environ.get('BASE_PATH', '/premiumcuts').rstrip('/')
WIDTH, HEIGHT = 1200, 630


class Handler(SimpleHTTPRequestHandler):
    def translate_path(self, path):
        route = unquote(urlsplit(path).path)
        if BASE and route.startswith(BASE + '/'):
            route = route[len(BASE):]
        return super().translate_path(route)

    def log_message(self, *args):
        pass


async def stable_capture(capture, page):
    previous = await capture()
    for _ in range(4):
        current = await capture()
        if current == previous:
            return current
        print('Unsettled PNG',page,hashlib.sha256(previous).hexdigest(),
              hashlib.sha256(current).hexdigest(),flush=True)
        previous = current
    raise RuntimeError('No two successive captures agree: ' + page)


async def render():
    manifest = json.loads((DIST / 'social-card-manifest.json').read_text())
    server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Handler, directory=str(DIST)))
    Thread(target=server.serve_forever, daemon=True).start()
    origin = f'http://127.0.0.1:{server.server_port}'
    cards = manifest['pages']
    sample = '--sample' in sys.argv
    # Exercise the same first navigations in each fresh browser. Do not let the
    # full run and the review run differ in the order their font cache warms up.
    selected = {'404.html','index.html','tracks.html','features/essentials.html','my-spin.html','about.html','tracks/001-a-01.html','tracks/cd-10-d1-15.html','volumes/001.html','all-tracks.html'}
    review = [c for c in cards if c['page'] in selected]
    assert len(review) == len(selected)
    cards = review if sample else review + [c for c in cards if c['page'] not in selected]
    results = []
    completed = 0
    try:
        async with async_playwright() as pw:
            browser = await pw.chromium.launch()
            # No autoplay/random player state, requests to YouTube, or user data.
            context = await browser.new_context(
                viewport={'width': WIDTH, 'height': HEIGHT + 400},
                device_scale_factor=1,
                locale='ja-JP', reduced_motion='reduce',
            )
            async def static_assets(route):
                # Provider requests are on hold, including thumbnails and avatars.
                # Abort before resource-type handling so image/iframe/CSS cannot leak.
                if youtube_family_request(route.request.url):
                    await route.abort()
                    return
                if route.request.resource_type in {'script', 'media', 'websocket'}:
                    await route.abort()
                else:
                    await route.continue_()
            await context.route('**/*', static_assets)
            # Cache remote font bytes across pages, and fail rather than silently
            # publishing substitute typography if the site's fonts cannot load.
            font_cache = {}
            async def font_route(route):
                url = route.request.url
                async def fetch_font():
                    response = await route.fetch()
                    assert response.ok, f'Font request failed: {url} ({response.status})'
                    return await response.body(), response.headers
                if url not in font_cache:
                    font_cache[url] = asyncio.create_task(fetch_font())
                body, headers = await font_cache[url]
                await route.fulfill(status=200, body=body, content_type=headers.get('content-type', 'application/octet-stream'))
            await context.route('https://fonts.googleapis.com/**', font_route)
            await context.route('https://fonts.gstatic.com/**', font_route)
            async def worker(batch):
                nonlocal completed
                page = await context.new_page()
                for card in batch:
                    if sample:
                        print('Capturing '+card['page'], flush=True)
                    response = await page.goto(origin + BASE + '/' + card['page'], wait_until='networkidle')
                    assert response and response.ok, card['page']
                    await asyncio.wait_for(page.evaluate('document.fonts.ready'), timeout=30)
                    font_status = await asyncio.wait_for(page.evaluate('''async () => {
                        const samples = [
                          ['400 24px "DM Serif Display"', 'Premium Cuts'],
                          ['italic 24px "DM Serif Display"', 'Listed.'],
                          ['400 14px "DM Sans"', 'Premium Cuts'],
                          ['500 14px "Noto Sans JP"', '音楽の世界は広かった。'],
                          ['600 14px "Syne"', 'PREMIUM CUTS']
                        ];
                        return Promise.all(samples.map(async ([font, text]) => {
                          const loaded = await document.fonts.load(font, text);
                          return {font, loaded: loaded.length > 0 && loaded.every(f => f.status === 'loaded')};
                        }));
                    }'''), timeout=30)
                    assert all(f['loaded'] for f in font_status), (card['page'], font_status)
                    # Retain the original opening block and its exact geometry.
                    # Hide later sections rather than crop through controls or text;
                    # visibility preserves the public page's spacing and paper grain.
                    framing = await page.evaluate('''() => {
                        const main = document.querySelector('main');
                        const children = [...main.children];
                        let keep, kind;
                        if (main.querySelector(':scope > .hero')) {
                            const hero = main.querySelector(':scope > .hero');
                            keep = [hero]; kind = 'home hero';
                            for (const e of hero.children) {
                                if (!e.matches('.hero-top,.hero-content')) e.style.visibility = 'hidden';
                            }
                        } else {
                            const hero = main.querySelector(':scope > .song-hero,:scope > .volume-hero,:scope > .essentials-heading,:scope > .catalog-heading');
                            if (hero) {
                                keep = [hero, ...main.querySelectorAll(':scope > .breadcrumb')];
                                kind = hero.className;
                            } else if (main.classList.contains('about-page')) {
                                keep = children.filter(e => e.matches('.breadcrumb,.eyebrow,h1,.about-body,p'));
                                const sections = main.querySelectorAll('.about-body > section');
                                for (const e of [...sections].slice(1)) e.style.visibility = 'hidden';
                                kind = 'about opening';
                            } else {
                                keep = children.filter(e => e.matches('.breadcrumb,h1'));
                                const lead = main.querySelector(':scope > p');
                                if (lead) keep.push(lead);
                                kind = 'page title and lead';
                            }
                        }
                        for (const e of children) if (!keep.includes(e)) e.style.visibility = 'hidden';
                        return kind;
                    }''')
                    await page.add_style_tag(content='.pc-player{visibility:hidden!important}')
                    if card['page'] in {'about.html','404.html'}:
                        # Probe the actual glyphs and weights used by the opening,
                        # including Noto's separate unicode-range subsets.
                        fonts = await asyncio.wait_for(page.evaluate('''async () => {
                            const root = document.body;
                            const nodes = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
                            const groups = new Map();
                            while (nodes.nextNode()) {
                                const t = nodes.currentNode;
                                const s = getComputedStyle(t.parentElement);
                                if (!t.data.trim() || s.visibility !== 'visible' ||
                                    !t.parentElement.getClientRects().length) continue;
                                const font = [s.fontStyle, s.fontWeight, s.fontSize, s.fontFamily].join(' ');
                                groups.set(font, (groups.get(font) || '') + t.data);
                            }
                            const status = await Promise.all([...groups].map(async ([font, text]) => {
                                const loaded = await document.fonts.load(font, text);
                                return {font, faces: loaded.length, ok: document.fonts.check(font, text)
                                    && loaded.every(f => f.status === 'loaded')};
                            }));
                            await document.fonts.ready;
                            await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
                            return status;
                        }'''), timeout=30)
                        print('Visible fonts', card['page'], fonts, flush=True)
                        assert fonts and all(f['ok'] for f in fonts) and any(f['faces'] for f in fonts)
                    main = await page.locator('main').bounding_box()
                    title = await page.locator('main h1').bounding_box()
                    assert main and title, card['page']
                    header = await page.locator('body > header').bounding_box()
                    assert header, card['page']
                    top = round(header['y'] + header['height'])
                    assert 0 <= title['y'] - top and title['y'] + title['height'] <= top + HEIGHT, (card['page'], title)
                    assert title['x'] >= 0 and title['x'] + title['width'] <= WIDTH, (card['page'], title)
                    heading_geometry = await page.locator('main h1').evaluate('''(e, clip) => {
                        const range = document.createRange(); range.selectNodeContents(e);
                        const rects = [...range.getClientRects()].filter(r => r.width && r.height);
                        // Native mixed-script glyphs can overhang a CSS box while
                        // remaining fully visible. Test the image and actual clipping
                        // ancestors, not scrollWidth against a visible-overflow box.
                        const clipping = [];
                        for (let node=e; node; node=node.parentElement) {
                            const style=getComputedStyle(node), box=node.getBoundingClientRect();
                            const x=style.overflowX!=='visible', y=style.overflowY!=='visible';
                            if (x || y) clipping.push({x,y,box:box.toJSON()});
                        }
                        return {inside: rects.every(r =>
                            r.left >= 0 && r.right <= clip.width && r.top >= clip.top && r.bottom <= clip.top + clip.height &&
                            clipping.every(c => (!c.x || r.left >= c.box.left && r.right <= c.box.right) &&
                              (!c.y || r.top >= c.box.top && r.bottom <= c.box.bottom))),
                            clipping,
                            scrollWidth:e.scrollWidth,clientWidth:e.clientWidth,rects:rects.map(r=>r.toJSON())};
                    }''', {'top': top, 'width': WIDTH, 'height': HEIGHT})
                    heading_inside = heading_geometry['inside']
                    if not heading_inside:
                        diagnostics = ROOT / 'qa/social-failures'
                        diagnostics.mkdir(parents=True, exist_ok=True)
                        name = Path(card['page']).stem
                        await page.screenshot(path=str(diagnostics / (name + '.png')), clip={'x':0,'y':top,'width':WIDTH,'height':HEIGHT})
                        (diagnostics / (name + '.json')).write_text(json.dumps({'page':card['page'],'clipTop':top,'title':title,**heading_geometry},indent=2))
                    assert heading_inside, (card['page'], 'Heading text outside social image', heading_geometry)
                    image = DIST / card['image']
                    image.parent.mkdir(parents=True, exist_ok=True)
                    clip = {'x': 0, 'y': top, 'width': WIDTH, 'height': HEIGHT}
                    if card['page'] in selected or card['page'] == '404.html':
                        # Font probes and hiding later sections can schedule further
                        # layout and painting. Require two complete, identical frames.
                        async def capture():
                            await page.evaluate('''async () => {
                                document.body.getBoundingClientRect();
                                await document.fonts.ready;
                                await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
                            }''')
                            return await page.screenshot(clip=clip, animations='disabled')
                        data = await stable_capture(capture, card['page'])
                        image.write_bytes(data)
                        print('Stable PNG',card['page'],hashlib.sha256(data).hexdigest(),flush=True)
                    else:
                        await page.screenshot(path=str(image), clip=clip, animations='disabled')
                    # Additional negative control, after writing the actual new PNG.
                    # A renderer-only revision changes the visible source timestamp.
                    # Repaint just that text with the old value, then restore it.
                    proof = ROOT / 'qa/previous-404.json'
                    if card['page'] == '404.html' and proof.is_file():
                        old = json.loads(proof.read_text())
                        stamp = page.locator('footer .site-updated time')
                        current = await stamp.text_content()
                        assert current and await stamp.get_attribute('datetime') == old['new_datetime']
                        await stamp.evaluate('(el, s) => { el.textContent = s }', old['label'])
                        replay = await stable_capture(capture, '404 comparison')
                        assert hashlib.sha256(replay).hexdigest() == old['sha256'], 'Non-date 404 change'
                        await stamp.evaluate('(el, s) => { el.textContent = s }', current)
                        assert await stable_capture(capture, '404 restored') == data, 'Unstable new 404'
                        (ROOT / 'qa' / ('404-sample.sha' if sample else '404-full.sha')).write_text(
                            hashlib.sha256(replay).hexdigest())
                        print('404 timestamp-only replay verified', old['sha256'], flush=True)
                    styles = await page.locator('main h1').evaluate('''e => {
                      const s=getComputedStyle(e), b=getComputedStyle(document.body);
                      return {fontFamily:s.fontFamily,fontSize:s.fontSize,fontStyle:s.fontStyle,
                        color:s.color,background:b.backgroundColor};
                    }''')
                    results.append({**card, 'sha256': hashlib.sha256(image.read_bytes()).hexdigest(),
                                    'capture': {'x': 0, 'y': top, 'width': WIDTH, 'height': HEIGHT},
                                    'heading': styles, 'headingInside': heading_inside, 'fontsLoaded': True, 'framing': framing})
                    completed += 1
                    if completed % 50 == 0 or completed == len(cards):
                        print(f'Rendered {completed}/{len(cards)} actual-page social cards', flush=True)
                await page.close()
            # Three pages share one browser and cached font responses. Keep CPU
            # and memory bounded while avoiding a serial full-catalog render.
            # Render both Japanese headings without competing page navigations.
            # Use the same fresh-tab order in the sample and the full run.
            for name in ('about.html','404.html'):
                intro = [c for c in cards if c['page'] == name]
                assert len(intro) == 1
                await worker(intro)
            rest = [c for c in cards if c['page'] not in {'about.html','404.html'}]
            workers = min(3, len(rest))
            await asyncio.gather(*(worker(rest[i::workers]) for i in range(workers)))
            assert sorted(c['page'] for c in results) == sorted(c['page'] for c in cards)
            await context.close()
            await browser.close()
    finally:
        server.shutdown()
        server.server_close()
    results.sort(key=lambda c:c['page'])
    home = next(c for c in results if c['page'] == 'index.html')
    # Keep old inbound image URLs useful while all metadata uses versioned URLs.
    shutil.copyfile(DIST / home['image'], DIST / 'og.png')
    report_name = 'social-card-sample-report.json' if sample else 'social-card-report.json'
    (DIST / report_name).write_text(json.dumps({
        'renderer': 'Chromium / original opening block with following sections excluded',
        'width': WIDTH, 'height': HEIGHT, 'pages': results,
    }, ensure_ascii=False, indent=2) + '\n')


if __name__ == '__main__':
    asyncio.run(render())
