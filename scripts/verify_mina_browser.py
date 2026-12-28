"""Real browser on an intercepted production-shaped URL. All outbound traffic is blocked."""
from pathlib import Path
from urllib.parse import urlsplit
import mimetypes
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]/'dist'
HOST='https://djnaoyaman.github.io'
PREFIX='/premiumcuts/'
KEY='mina:consent:premiumcuts:v1'
# No tracking or media call can leave this browser; fixture files and stub only.
def install(ctx,requests):
 def route(r):
  u=urlsplit(r.request.url)
  if u.netloc=='www.googletagmanager.com':
   requests.append(r.request.url)
   r.fulfill(status=200,content_type='application/javascript',body='window.__minaTagStub=1;')
  elif u.scheme=='https' and u.netloc=='djnaoyaman.github.io' and u.path.startswith(PREFIX):
   p=(ROOT/u.path[len(PREFIX):]).resolve()
   if not p.is_relative_to(ROOT.resolve()):r.abort();return
   if p.is_dir():p=p/'index.html'
   if p.is_file():r.fulfill(status=200,content_type=mimetypes.guess_type(p)[0] or 'application/octet-stream',body=p.read_bytes())
   else:r.fulfill(status=404,content_type='text/html',body=(ROOT/'404.html').read_bytes())
  else:r.abort()
 ctx.route('**/*',route)
 # Test-only reader profile; cannot make a non-intercepted request.
 ctx.add_init_script("Object.defineProperty(Navigator.prototype,'webdriver',{get:()=>false});")
def events(page):
 return page.evaluate("Array.from(window.dataLayer||[]).filter(x=>x[0]==='event').map(x=>[x[1],x[2]])")

with sync_playwright() as pw:
 browser=pw.chromium.launch()
 for width in (390,1200):
  requests=[];ctx=browser.new_context(viewport={'width':width,'height':900},service_workers='block',user_agent='MINA isolated reader fixture')
  install(ctx,requests);p=ctx.new_page()
  p.goto(HOST+PREFIX,wait_until='domcontentloaded');p.wait_for_function("window.PremiumAnalyticsPrivacy!==undefined")
  assert not requests and not events(p)
  p.get_by_role('button',name='アクセス解析の設定　オフ',exact=True).click()
  p.get_by_role('button',name='許可する',exact=True).click()
  p.wait_for_function("window.dataLayer?.some(x=>x[0]==='event'&&x[1]==='page_view')")
  p.wait_for_function("window.__minaTagStub===1")
  assert len(events(p))==1 and events(p)[0][1]['site_id']=='premiumcuts'
  # Real SPA navigation: exact one view per rendered canonical URL; no reload.
  p.evaluate("window.__minaDocumentToken='same-document'")
  p.locator('header nav a[href="/premiumcuts/tracks.html"]').click()
  p.wait_for_function("location.pathname==='/premiumcuts/tracks.html'&&window.dataLayer?.filter(x=>x[0]==='event'&&x[1]==='page_view').length===2")
  assert p.evaluate("window.__minaDocumentToken")=='same-document'
  p.evaluate("window.PremiumAnalyticsPrivacy.view();window.PremiumAnalyticsPrivacy.view()")
  assert len([e for e in events(p) if e[0]=='page_view'])==2
  p.go_back(wait_until='domcontentloaded')
  p.wait_for_function("location.pathname==='/premiumcuts/'&&window.dataLayer?.filter(x=>x[0]==='event'&&x[1]==='page_view').length===3")
  assert p.evaluate("window.__minaDocumentToken")=='same-document'
  p.locator('header nav a[href="/premiumcuts/tracks.html"]').click()
  p.wait_for_function("location.pathname==='/premiumcuts/tracks.html'&&window.dataLayer?.filter(x=>x[0]==='event'&&x[1]==='page_view').length===4")
  p.locator('#search').fill('PRIVATE SEARCH')
  p.wait_for_function("location.search.includes('q=')&&window['ga-disable-G-H8FLV1B8H1']===true")
  before=events(p);p.evaluate("window.PremiumAnalyticsPrivacy.send('share',{method:'copy'});window.PremiumAnalyticsPrivacy.view()")
  assert events(p)==before and 'PRIVATE' not in str(before)
  assert all(e[1]['page_referrer']=='' and '?' not in e[1]['page_location'] and e[1]['send_to']=='G-H8FLV1B8H1' for e in before)
  p.goto(HOST+PREFIX+'tracks.html',wait_until='domcontentloaded')
  p.wait_for_function("window.dataLayer?.some(x=>x[0]==='event'&&x[1]==='page_view')&&window.__minaTagStub===1")
  p.get_by_role('button',name='アクセス解析の設定　オン',exact=True).click()
  p.get_by_role('button',name='許可しない',exact=True).click()
  assert p.evaluate("localStorage.getItem('"+KEY+"')")=='denied'
  p.reload(wait_until='domcontentloaded');assert not events(p)
  assert len(requests)==2,requests
  ctx.close()
 # Granted state does not override any of these hard exclusions.
 for path,storage,agent in [
  (PREFIX+'404.html',{},None),(PREFIX+'missing.html',{},None),(PREFIX+'?q=PRIVATE',{},None),(PREFIX+'?preview=1',{},None),
  (PREFIX,{'mina:production':'1'},None),(PREFIX,{'ga-disable-G-H3JRZ1NCM9':'true'},None),(PREFIX,{},'CodexBrowser fixture')]:
  requests=[];ctx=browser.new_context(service_workers='block',user_agent=agent or 'MINA isolated reader fixture')
  install(ctx,requests);ctx.add_init_script("localStorage.setItem("+repr(KEY)+",'granted');"+''.join("localStorage.setItem("+repr(k)+','+repr(v)+');' for k,v in storage.items()))
  p=ctx.new_page();p.goto(HOST+path,wait_until='domcontentloaded')
  assert not requests and not events(p),(path,storage,requests,events(p))
  ctx.close()
 browser.close()
print('PASS intercepted real Chromium, mobile/desktop consent, SPA forward/back, dedup, refusal, search exclusion, 404 and legacy refusal. No external requests.')
