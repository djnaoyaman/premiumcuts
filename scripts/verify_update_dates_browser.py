"""Actual painted footer dates at mobile/desktop widths; no external audio."""
import asyncio,json
from functools import partial
from http.server import ThreadingHTTPServer
from threading import Thread
from verify_back_to_top_browser import ROOT,Handler
from verify_essentials_experience_browser import MOCK
from playwright.async_api import async_playwright
async def main():
 out=ROOT/'qa/update-dates';out.mkdir(parents=True,exist_ok=True)
 refs=json.loads((ROOT/'official_listening.json').read_text())
 expected={tid:ref['url'].split('=')[-1] for tid,ref in refs.items() if ref['url'].startswith('https://www.youtube.com/watch?v=')}
 server=ThreadingHTTPServer(('127.0.0.1',0),partial(Handler,directory=str(ROOT/'dist')))
 Thread(target=server.serve_forever,daemon=True).start();origin=f'http://127.0.0.1:{server.server_port}';checks=[]
 try:
  async with async_playwright() as pw:
   browser=await pw.chromium.launch()
   for width in [320,390,1200]:
    context=await browser.new_context(viewport={'width':width,'height':900},reduced_motion='reduce')
    await context.add_init_script(MOCK)
    async def route(r):
     if r.request.url.startswith((origin,'https://fonts.googleapis.com/','https://fonts.gstatic.com/')):await r.continue_()
     else:await r.abort()
    await context.route('**/*',route);page=await context.new_page()
    for path in ['','update/','features/essentials.html','tracks/cd-00-d1-10.html']:
     await page.goto(origin+'/premiumcuts/'+path,wait_until='networkidle')
     if not path:
      section=page.get_by_role('region',name='最新の音源追加')
      await section.scroll_into_view_if_needed()
      assert await section.is_visible()
      track_links=section.locator('.audio-update-track')
      assert await track_links.count()==3
      assert all(['JST' in await t.inner_text() for t in await section.locator('time').all()])
      for link in await track_links.all():
       assert await link.is_visible()
       href=await link.get_attribute('href')
       assert href.startswith('/premiumcuts/tracks/') and href.endswith('.html')
       assert (await context.request.get(origin+href)).ok
      archive_link=section.get_by_role('link',name='音源追加の履歴 · Update')
      assert await archive_link.get_attribute('href')=='/premiumcuts/update/'
      assert await section.evaluate('(e)=>Array.from(e.querySelectorAll("h2,time,strong")).every(n=>{const b=n.getBoundingClientRect();return b.left>=0&&b.right<=innerWidth&&b.height>0})')
      await section.screenshot(path=str(out/f'{width}-latest-audio.png'))
      await page.evaluate('window.__updateNavigationDocument = document')
      await archive_link.click()
      await page.wait_for_url('**/premiumcuts/update/')
      assert await page.get_by_role('heading',name='Update',exact=True).is_visible()
      assert await page.evaluate('window.__updateNavigationDocument === document')
      assert await page.locator('[data-page-share]').get_attribute('data-share-url')=='https://djnaoyaman.github.io/premiumcuts/update/'
      await page.go_back()
      await section.wait_for(state='visible')
     elif path=='update/':
      assert await page.get_by_role('heading',name='Update',exact=True).is_visible()
      rows=page.locator('.audio-history .audio-update-row')
      dates=await rows.evaluate_all("nodes=>nodes.map(n=>n.dataset.addedDate)")
      assert len(dates)>=3 and all(dates) and dates==sorted(dates,reverse=True)
      assert await rows.first.get_by_role('link').is_visible()
      assert await page.locator('link[rel="canonical"]').get_attribute('href')=='https://djnaoyaman.github.io/premiumcuts/update/'
     if path in ('','update/'):
      assert await page.locator('#official-listening-updates').count()==0
     if path=='update/':
      for tid in expected:
       assert await page.locator(f'.audio-update-row[data-track-id="{tid}"]').count()==1
     footer=page.locator('.site-updated');await footer.scroll_into_view_if_needed()
     assert await footer.is_visible()
     box=await footer.bounding_box();assert box and box['width']>0 and box['height']>0
     assert box['x']>=-1 and box['x']+box['width']<=width+1
     assert '最終更新：' in await footer.inner_text() and 'JST' in await footer.inner_text()
     assert await page.evaluate('document.documentElement.scrollWidth<=innerWidth')
     date=await footer.locator('time').get_attribute('datetime')
     schema=await page.locator('script[type="application/ld+json"]').text_content()
     graph=json.loads(schema)['@graph'];assert next(x for x in graph if x['@type']=='WebPage')['dateModified']==date
     await footer.screenshot(path=str(out/f'{width}-{path.replace("/","-")}.png'))
     checks.append({'width':width,'page':path,'date':date,'painted':True,'withinViewportWidth':True})
    # A real button click must call the existing mocked provider, not navigate
    # away or fetch any protected media. Same queue behavior on desktop/mobile.
    for tid,video in expected.items():
     await page.goto(origin+'/premiumcuts/tracks/'+tid+'.html',wait_until='domcontentloaded')
     await page.wait_for_function("window.PremiumPlayer && window.__provider")
     assert not await page.evaluate('__audioCalls.some(x=>x[0]==="load")')
     play=page.locator(f'#listen button[data-play-id="{tid}"]')
     await play.click()
     await page.wait_for_function('(id)=>__audioCalls.some(x=>x[0]==="load"&&x[1]===id)',arg=video)
     assert await page.evaluate('window.PremiumPlayer.getState().current')==tid
     assert await page.evaluate('document.documentElement.scrollWidth<=innerWidth')
     assert (await page.locator('#listen a[href^="https://www.youtube.com/watch?v="]').get_attribute('href')).endswith(video)
     assert await page.locator('#official-listen').count()==0
     checks.append({'width':width,'track':tid,'videoId':video,'commonPlayerClick':True,'mockProvider':True})
    await context.close()
   await browser.close()
 finally:server.shutdown();server.server_close()
 (out/'report.json').write_text(json.dumps(checks,indent=2));print(f'PASS painted update-date footer and {len(expected)*3} common player clicks using isolated mock provider at 320/390/1200')
if __name__=='__main__':asyncio.run(main())
