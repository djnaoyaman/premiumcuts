"""Exercise a changed card, byte reuse, rollback and failure injection offline."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import io, json
import social as s

def png(color):
    out = io.BytesIO()
    s.Image.new('RGB',(1200,630),color).save(out,format='PNG')
    return out.getvalue()

def expect_failure(test):
    try:
        test()
    except (AssertionError, FileNotFoundError, KeyError):
        return
    raise AssertionError('injected OGP failure was accepted')

page = 'demo.html'
old = 'social/demo-0123456789abcdef.png'
fresh = 'social/demo-fedcba9876543210.png'
a, b = png('blue'), png('red')
def fixture(root, data):
    (root/'social').mkdir(parents=True)
    (root/fresh).write_bytes(data)
    item = dict(page=page, image=fresh, alt='demo')
    meta = dict(width=1200, height=630, pages=[item])
    s.write(root/s.MANIFEST,meta)
    item['sha256'] = s.sha(data)
    for f in (s.REPORT,s.SAMPLE):
        s.write(root/f,meta)
    (root/page).write_text('<meta property="og:image" content="'+s.SITE+fresh+'">'
                          '<meta name="twitter:image" content="'+s.SITE+fresh+'">')

prior = ({page:{'sha256':s.sha(a),'image':old}},{old:s.sha(a)})
with TemporaryDirectory() as tmp:
    folder = Path(tmp)
    for name,data in (('same',a),('change',b),('repeat',b)):
        root = folder/name
        fixture(root,data)
        with patch.object(s,'fetch',return_value=a) as read:
            public = s.finalize(root,prior)
            assert (root/old).read_bytes() == a
            assert len(public) == (1 if data == a else 2)
            assert read.call_count == (0 if data == a else 1)
            active = s.index(json.loads((root/s.MANIFEST).read_bytes()))[page]['image']
            assert (root/active).read_bytes() == data
    for p in root.rglob('*'):
        if p.is_file():
            assert p.read_bytes() == (folder/'change'/p.relative_to(root)).read_bytes()
    replay = folder/'source/dist'
    fixture(replay,b)
    (replay.parent/'.github/mina').mkdir(parents=True)
    (replay.parent/'.github/mina/social.py').touch()
    with patch.object(s,'fetch',side_effect=lambda path:(root/path).read_bytes()):
        last = s.baseline(replay)
        assert (replay/page).read_bytes() == (root/page).read_bytes()
        assert last[1] == {old:s.sha(a),active:s.sha(b)}
    for failure in ('lost','corrupt','missing-file','missing-page','wrong-page-link','collision'):
        target = folder/failure
        fixture(target,b)
        if failure == 'missing-file':
            (target/fresh).unlink()
        if failure == 'wrong-page-link':
            (target/page).write_text('no metadata')
        if failure == 'missing-page':
            s.write(target/s.REPORT,dict(width=1200,height=630,pages=[]))
        if failure == 'collision':
            expect_failure(lambda:s.choose(page,s.sha(b),{}, {active:s.sha(a)}))
            continue
        with patch.object(s,'fetch',side_effect=FileNotFoundError if failure=='lost' else None,
                          return_value=b if failure=='corrupt' else a):
            expect_failure(lambda:s.finalize(target,prior))
print('OGP retention, successor, replay, determinism and six injected failures PASS')
