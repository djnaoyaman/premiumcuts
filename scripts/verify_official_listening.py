"""Check that verified YouTube discoveries use the unchanged common player.
No network/media retrieval in this verification.
"""
from pathlib import Path
import json,re
from datetime import datetime
root=Path(__file__).resolve().parents[1]
refs=json.loads((root/'official_listening.json').read_text())
public=json.loads((root/'dist/catalog-public.json').read_text())
updates=json.loads((root/'audio_updates.json').read_text())
players={r['id']:r for r in public['audio']}
expected={tid:ref for tid,ref in refs.items() if ref['url'].startswith('https://www.youtube.com/watch?v=')}
assert len(public['tracks'])==675 and len(players)==len(public['audio'])
# Seven previously published external-only discoveries are restored, not new searches.
assert len(players)>=244 and len(expected)>=7
assert len(refs)==len({r['url'] for r in refs.values()})
for tid,ref in refs.items():
    page=(root/'dist/tracks'/f'{tid}.html').read_text()
    assert 'id="official-listen"' not in page and 'サイト内再生とは別のリンク' not in page
    if tid in expected:
        assert re.fullmatch(r'https://www\.youtube\.com/watch\?v=[A-Za-z0-9_-]{11}',ref['url'])
        vid=ref['url'].split('=')[-1]
        meta=ref['youtube_embed_metadata']
        assert ref.get('youtube_verified_at') and meta['playability']=='OK' and meta['playable_in_embed'] is True and meta['available_in_japan'] is True and meta['oembed_http']==200
        assert meta['actual_media_played'] is False and datetime.fromisoformat(meta['verified_at']).tzinfo is not None
        assert players[tid]['videoId']==vid and players[tid]['url']==ref['url']
        assert page.count(ref['url'])==1 and 'id="listen"' in page
        assert page.count(f'data-play-id="{tid}"')==1 and 'この曲を聴く' in page
        assert any(x['track_id']==tid and x['video_id']==vid for x in updates)
    else:
        assert tid not in players and ref['url'] not in page
        assert f'data-play-id="{tid}"' not in page
for rel in ('index.html','update/index.html'):
    body=(root/'dist'/rel).read_text()
    assert 'id="official-listening-updates"' not in body and '公式視聴リンクの追加' not in body
    if rel.startswith('update/'):
        assert all(body.count(f'data-track-id="{tid}" data-added-date=')==1 for tid in expected)
print(f'PASS {len(expected)} verified official IDs in standard player and dated Update, {len(players)} registered appearances; research-only references excluded')
