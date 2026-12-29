"""Bind immutable public image names to rendered bytes and carry forward past URLs."""
import concurrent.futures, hashlib, io, json, re, time
from pathlib import Path
from urllib.request import Request, urlopen
from PIL import Image

SITE = 'https://djnaoyaman.github.io/premiumcuts/'
MANIFEST = 'social-card-manifest.json'
REPORT = 'social-card-report.json'
SAMPLE = 'social-card-sample-report.json'
HISTORY = 'social-versions.json'
# Last successful deployment before the history file existed (06afdc03).
FIRST = '1efca69ccd10f68ce42809f04846b362562a4949a6409dea30a618e5e1e8d877'
IMAGE = re.compile(r'social/(?:[a-z0-9-]+/)*[a-z0-9-]+-[a-f0-9]{16}\.png')

def sha(data):
    return hashlib.sha256(data).hexdigest()

def fetch(path):
    assert path in (REPORT, HISTORY) or IMAGE.fullmatch(path)
    url = SITE + path
    for i in range(4):
        try:
            with urlopen(Request(url, headers={'Cache-Control':'no-cache'}), timeout=30) as r:
                assert r.status == 200 and r.url == url
                data = r.read(5_000_000)
                assert 0 < len(data) < 5_000_000
                return data
        except OSError:
            if i == 3:
                raise
            time.sleep(2 ** i)

def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')

def index(data):
    rows = data['pages']
    by_page = {row['page']: row for row in rows}
    assert (data['width'],data['height']) == (1200,630)
    assert len(rows) == len(by_page) == len({r['image'] for r in rows}) and rows
    for page, row in by_page.items():
        assert re.fullmatch(r'(?:[a-z0-9-]+/)*[a-z0-9-]+\.html',page), page
        assert IMAGE.fullmatch(row['image']) and row['image'][:-21] == 'social/'+page[:-5], row['image']
    return by_page

def valid_png(data, expected):
    assert sha(data) == expected, 'OGP bytes changed'
    with Image.open(io.BytesIO(data)) as im:
        assert im.format == 'PNG' and im.size == (1200,630)
        im.verify()

def bind(root, manifest, cards):
    draft = index(manifest)
    assert draft.keys() == cards.keys()
    for page, item in draft.items():
        old, new = item['image'], cards[page]['image']
        assert item['alt'] == cards[page]['alt']
        p = root/page
        html = p.read_text(encoding='utf-8')
        assert html.count(SITE+old) >= 2, page
        html = html.replace(SITE+old, SITE+new)
        for key in ('property="og:image"', 'name="twitter:image"'):
            assert html.count('<meta '+key+' content="'+SITE+new+'">') == 1, page
        p.write_text(html, encoding='utf-8')
        item['image'] = new
    write(root/MANIFEST, manifest)

def baseline(previous=None):
    raw = fetch(REPORT)
    cards = index(json.loads(raw))
    legacy = sha(raw) == FIRST
    if previous:
        assert legacy == (not (previous.parent/'.github/mina/social.py').exists())
    if legacy:
        history = {r['image']:r['sha256'] for r in cards.values()}
    else:
        state = json.loads(fetch(HISTORY))
        assert state['report'] == sha(raw)
        history = state['images']
    for path, digest in history.items():
        assert IMAGE.fullmatch(path) and re.fullmatch('[0-9a-f]{64}',digest)
    for r in cards.values():
        assert history[r['image']] == r['sha256']
    if previous:
        # Reproduce the exact last public metadata from a clean source build.
        manifest = previous/MANIFEST
        if legacy:
            assert sha(manifest.read_bytes()) == 'aac5c5e9ce729c575c5c6f3f7a813598d2166f8c6c4fdfa9f620c25843725137'
        else:
            assert state['draft'] == sha(manifest.read_bytes())
            bind(previous,json.loads(manifest.read_bytes()),cards)
        assert index(json.loads(manifest.read_bytes())) == {
            k:{f:v[f] for f in ('page','image','alt')} for k,v in cards.items()}
    return cards, history

def choose(page, digest, old, history):
    if page in old and old[page]['sha256'] == digest:
        return old[page]['image']
    path = 'social/'+page[:-5]+'-'+digest[:16]+'.png'
    assert history.get(path,digest) == digest, 'Version collision'
    return path

def finalize(root, prior):
    old, saved = prior
    history = dict(saved)
    draft = (root/MANIFEST).read_bytes()
    manifest = json.loads(draft)
    report = json.loads((root/REPORT).read_bytes())
    sample = json.loads((root/SAMPLE).read_bytes())
    cards = index(report)
    assert old.keys() <= cards.keys(), 'Missing successor page'
    for page, row in index(sample).items():
        assert row == cards[page], (page, {
            key:(row.get(key),cards[page].get(key))
            for key in row.keys() | cards[page].keys() if row.get(key) != cards[page].get(key)
        })
    for page, item in index(manifest).items():
        r = cards[page]
        assert item['image'] == r['image']
        png = root/r['image']
        digest = r['sha256']
        valid_png(png.read_bytes(),digest)
        path = choose(page,digest,old,history)
        if path != r['image']:
            assert not (root/path).exists()
            png.rename(root/path)
        history[path] = digest
        r['image'] = path
    bind(root,manifest,cards)
    for row in sample['pages']:
        row['image'] = cards[row['page']]['image']
    write(root/SAMPLE,sample)
    report['versioning'] = 'rendered-png-v1'
    write(root/REPORT,report)
    active = {r['image'] for r in cards.values()}
    def restore(path):
        data = fetch(path)
        valid_png(data,saved[path])
        target = root/path
        target.parent.mkdir(exist_ok=True,parents=True)
        assert not target.exists()
        target.write_bytes(data)
        return len(data)
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        transferred = sum(pool.map(restore, sorted(saved.keys()-active)))
    current_cards = {p.relative_to(root).as_posix() for p in (root/'social').rglob('*.png')}
    assert current_cards == history.keys()
    for path, digest in saved.items():
        assert path in current_cards and sha((root/path).read_bytes()) == digest, path
    write(root/HISTORY, {'draft':sha(draft), 'report':sha((root/REPORT).read_bytes()),
                         'images':dict(sorted(history.items()))})
    print('OGP pages, retained, reused, archived bytes:',len(cards),len(saved),
          len(active & saved.keys()),transferred,flush=True)
    return current_cards

if __name__ == '__main__':
    finalize(Path('dist'),baseline())
