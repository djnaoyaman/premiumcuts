from pathlib import Path
import json
from html.parser import HTMLParser
from datetime import datetime
from collections import Counter
root=Path(__file__).resolve().parents[1]
refs=json.loads((root/'official_listening.json').read_text())
public=json.loads((root/'dist/catalog-public.json').read_text())
assert len(public['tracks'])==675 and len(public['audio'])==237
assert len(refs)==len({r['url'] for r in refs.values()})
assert max(Counter(datetime.fromisoformat(r['verified_at']).date() for r in refs.values()).values(),default=0)<=3
for tid,ref in refs.items():
    assert tid not in public['audio']
    page=(root/'dist/tracks'/f'{tid}.html').read_text()
    assert page.count(ref['url'])==1
    assert 'id="official-listen"' in page and 'サイト内再生とは別のリンク' in page
    assert f'data-play-id="{tid}"' not in page
    for rel in ('index.html','update/index.html'):
        assert f'/tracks/{tid}.html#official-listen' in (root/'dist'/rel).read_text()
print(f'PASS {len(refs)} official external links, no additions to player, dated archive separate')
