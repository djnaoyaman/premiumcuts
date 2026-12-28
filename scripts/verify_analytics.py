"""Verify the emitted route/consent boundary, not just inclusion of a tag."""
from pathlib import Path
import re, json
import xml.etree.ElementTree as ET
from urllib.parse import urlsplit

D=Path('dist')
urls=[n.text for n in ET.parse(D/'sitemap.xml').getroot().iter('{http://www.sitemaps.org/schemas/sitemap/0.9}loc')]
route_script=(D/'mina-routes.js').read_text()
routes=json.loads(route_script.removeprefix('window.PremiumMINARoutes = ').strip().removesuffix(';'))
assert urls and len(urls)==len(set(urls))==len(routes)
assert set(routes)=={urlsplit(u).path for u in urls}
files=list(D.rglob('*.html'))
paths=set()
for f in files:
 s=f.read_text();head=s.split('</head>')[0]
 assert 'G-H3JRZ1NCM9' not in s and 'googletagmanager.com/' not in s and "gtag('config'" not in s,f
 matches=re.findall(r'<script defer src="[^"]*/(mina-routes|analytics-privacy|analytics)\.js\?[^"]+"></script>',head)
 if f.name=='404.html':
  assert not matches and 'name="robots" content="noindex"' in head and 'rel="canonical"' not in head,f
  continue
 canonical=re.search(r'<link rel="canonical" href="([^"]+)"',head).group(1)
 assert canonical in urls and canonical not in paths,f
 paths.add(canonical)
 assert matches==['mina-routes','analytics-privacy','analytics'],(f,matches)
 assert not re.search(r'<meta name="robots" content="[^"]*noindex',head),f
assert paths==set(urls)
for name in ['analytics.js','analytics-privacy.js']:
 assert (D/name).read_bytes()==Path('src',name).read_bytes(),name
privacy=(D/'analytics-privacy.js').read_text();events=(D/'analytics.js').read_text()
assert privacy.count('G-H3JRZ1NCM9')==2 # legacy refusal only: storage/global + cookie
assert "'ga-disable-G-H3JRZ1NCM9'" in privacy and 'ga-disable-G-H3JRZ1NCM9)=' in privacy
assert 'G-H3JRZ1NCM9' not in events
assert "measurement='G-H8FLV1B8H1', container='GTM-5C8NB8QH'" in privacy
assert 'send_page_view:false' in privacy and "ad_storage:'denied'" in privacy
assert 'pc_catalog_search' not in events and 'query_present' not in events and 'result_count' not in events
print(f'PASS MINA sitemap allowlist and exact per-page loader order, 404 excluded, old sending removed, {len(urls)} public canonical pages')
