from pathlib import Path
import json,re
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
    youtube=ref['url'].startswith('https://www.youtube.com/watch?v=')
    assert ('YouTubeで聴く' in page)==youtube
    if youtube:
        assert re.fullmatch(r'https://www\.youtube\.com/watch\?v=[A-Za-z0-9_-]{11}',ref['url'])
        assert ref.get('youtube_verified_at')
    assert 'id="official-listen"' in page and 'サイト内再生とは別のリンク' in page
    assert f'data-play-id="{tid}"' not in page
ordered=sorted(refs,key=lambda tid:datetime.fromisoformat(refs[tid]['verified_at']),reverse=True)
for rel in ('index.html','update/index.html'):
    body=(root/'dist'/rel).read_text()
    match=re.search(r'<section[^>]*id="official-listening-updates"[^>]*>(.*?)</section>',body,re.S)
    assert bool(match)==bool(refs),rel
    if not refs:continue
    section=match.group(1)
    count=sum(ref['url'].startswith('https://www.youtube.com/watch?v=') for ref in refs.values())
    assert f'YouTube · {count}曲 / その他 · {len(refs)-count}曲' in section
    assert 'audio-update-row' not in section and 'data-added-date=' not in section,rel
    rows=re.findall(r'<li class="official-listening-row" data-official-track-id="([^"]+)"><a class="audio-update-track" href="([^"]+)">.*?</a><time datetime="([^"]+)">.*?</time></li>',section,re.S)
    assert rows==[(tid,f'/premiumcuts/tracks/{tid}.html#official-listen',refs[tid]['verified_at']) for tid in ordered],rel
print(f'PASS {len(refs)} official external links, no additions to player, dated archive separate')
