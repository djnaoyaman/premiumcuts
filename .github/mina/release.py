"""Preserve fixed music catalog, routes and measurement across independently rendered releases."""
import hashlib,json,os,sys,subprocess,concurrent.futures,time
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.parse import quote
from xml.etree import ElementTree as ET
from risk import Page,tree,read
cfg=json.loads(Path(__file__).with_name('publication.json').read_text())
site=cfg['site_url']
tmp=Path(os.environ['RUNNER_TEMP'])
def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def snapshot(root):
    found={p.relative_to(root).as_posix():digest(p) for p in sorted(root.rglob('*')) if p.is_file()}
    assert {'index.html','sitemap.xml','catalog-public.json','mina-routes.js','analytics-privacy.js','about.html'}<=found.keys()
    return found
def probes(root,rendered):
    data=json.loads((root/'catalog-public.json').read_text())
    ids=[t['id'] for t in data['tracks']]
    assert len(ids)==len(set(ids))==675
    paths=['index.html','sitemap.xml','about.html','catalog-public.json','mina-routes.js','player.html','app.js','analytics-privacy.js','robots.txt','favicon.svg','features/essentials.html','my-spin.html','social-card-manifest.json']
    paths+=['tracks/'+ids[i]+'.html' for i in (0,len(ids)//2,-1)]
    if rendered:paths+=['og.png','social-card-report.json']
    return {p:digest(root/p) for p in paths}
def live(samples,retries):
    def verify(path):
        url=site+quote(path.removesuffix('index.html') if Path(path).name=='index.html' else path)
        try:
            with urlopen(Request(url,headers={'Cache-Control':'no-cache'}),timeout=20) as res:
                return res.status==200 and res.url==url and hashlib.sha256(res.read()).hexdigest()==samples[path]
        except OSError:return False
    pending=sorted(samples)
    for i in range(retries):
        if i:time.sleep(15)
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
            pending=[p for p,ok in zip(pending,pool.map(verify,pending)) if not ok]
        if not pending:return
        print('Pending:',pending,flush=True)
    raise RuntimeError('Deployment does not match release')

def retain(old,new):
    lost=old.keys()-new.keys()
    if lost:raise ValueError('Lost files: '+str(sorted(lost)[:10]))
def compare(prev,dist,level):
    a,b=snapshot(prev),snapshot(dist)
    retain(a,b)
    def urls(root):
        entries=[node.text for node in ET.parse(root/'sitemap.xml').findall('./{*}url/{*}loc')]
        assert entries and len(set(entries))==len(entries)
        return set(entries)
    assert urls(prev)<=urls(dist)
    for p in ('robots.txt','analytics.js','analytics-privacy.js'):
        assert a[p]==b[p],p
    for p in b:
        if not p.endswith('.html') or a.get(p)==b[p]:continue
        now=Page((dist/p).read_text())
        was=Page((prev/p).read_text() if p in a else '')
        if p in a:
            assert (now.canon,now.private())==(was.canon,was.private()),p
            assert was.articles<=now.articles and was.ids<=now.ids,p
            import re
            clean=lambda v:re.sub(r'([?&]v=)[a-f0-9]+',r'\1',str(v))
            assert clean(was.tracking)==clean(now.tracking),p
        assert not now.missing(p,site,b)-was.missing(p,site,a),p
        assert not (now.fragments-now.targets)-(was.fragments-was.targets),p
    if level==4:
        for key in ('index.html','catalog-public.json'):
            bad=dict(b);del bad[key]
            try:retain(b,bad)
            except ValueError:pass
            else:raise RuntimeError('Loss undetected')
        print('Injected losses rejected')
    print('Verified release',len(a),len(b))
def record(root,kind):
    data=snapshot(root)
    (tmp/(kind+'.json')).write_text(json.dumps(data,sort_keys=True))
    h=hashlib.sha256(json.dumps(data,sort_keys=True).encode()).hexdigest()
    print('Release inventory',kind,len(data),h)
    with open(os.environ['GITHUB_OUTPUT'],'a') as stream:print('digest='+h,file=stream)
if sys.argv[1]=='guard':
    base=os.environ['BASE_SHA']
    level=int(os.environ['LEVEL'])
    assert 1<=level<=4
    retain(tree(base),tree('HEAD'))
    for p in ('src/analytics.js','src/analytics-privacy.js'):
        assert read(base,p)==read('HEAD',p),p
    prior=tmp/'previous-release'
    subprocess.run(['git','worktree','add','--detach',str(prior),base],check=True)
    def run(cmd,cwd):subprocess.run(cmd,cwd=cwd,check=True,timeout=2100)
    commands=cfg['build_commands']
    run(commands[0],prior)
    previous=prior/'dist'
    live(probes(previous,False),3)
    for cmd in (commands if level==4 else commands[:1]):run(cmd,Path.cwd())
    current_cards={x['image'] for x in json.loads(Path('dist/social-card-manifest.json').read_text())['pages']}
    for card in json.loads((previous/'social-card-manifest.json').read_text())['pages']:
        assert card['image'] in current_cards,card['image']
    compare(previous,Path('dist'),level)
    if level>=2:
        from PIL import Image
        for path in json.loads((tmp/'mina-risk.json').read_text())['images']:
            with Image.open(path) as im: im.load()
    record(Path('dist'),'independent')
elif sys.argv[1]=='core':
    record(Path('dist'),'core')
elif sys.argv[1]=='actual':
    record(Path('dist'),'native')
    (tmp/'mina-live.json').write_text(json.dumps(probes(Path('dist'),True)))
elif sys.argv[1]=='live':
    samples=json.loads((tmp/'mina-live.json').read_text())
    live(samples,16)
    print('Public files matching '+os.environ['GITHUB_SHA'][:12]+': '+str(len(samples))+'/'+str(len(samples)))
else:raise ValueError('Unsupported stage')
