"""Preserve fixed music catalog, routes and measurement across independently rendered releases."""
import hashlib,json,os,sys,subprocess,concurrent.futures,time
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.parse import quote
from xml.etree import ElementTree as ET
from risk import Page,tree,read
from analytics_transition import authorize,check_output,selftest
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
    if rendered:
        paths+=['og.png','social-card-report.json','social-versions.json','update/index.html']
        paths+=['tracks/'+k+'.html' for k in json.loads(Path('official_listening.json').read_text())]
        paths+=list(json.loads((root/'social-versions.json').read_text())['images'])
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
        print('Pending:',len(pending),pending[:10],flush=True)
    raise RuntimeError('Deployment does not match release')

def retain(old,new):
    lost=old.keys()-new.keys()
    if lost:raise ValueError('Lost files: '+str(sorted(lost)[:10]))
def compare(prev,dist,level,transition=None):
    a,b=snapshot(prev),snapshot(dist)
    retain(a,b)
    def urls(root):
        entries=[node.text for node in ET.parse(root/'sitemap.xml').findall('./{*}url/{*}loc')]
        assert entries and len(set(entries))==len(entries)
        return set(entries)
    assert urls(prev)<=urls(dist)
    check_output(a,b,transition)
    from collections import Counter
    from risk import broken_css,local
    from urllib.parse import urljoin,urlsplit,unquote
    def links(root,paths):
        marks={}
        refs=Counter()
        for p in paths:
            if p.endswith('.css'):
                for dest,count in broken_css((root/p).read_text(),p,site,paths).items():
                    refs[p,dest,'']+=count
            if not p.endswith('.html'):continue
            page=Page((root/p).read_text())
            marks[p]=page.marks
            for dest,count in page.missing(p,site,paths).items():
                refs[p,dest,'']+=count
            for raw in page.anchors:
                url=urljoin(urljoin(urljoin(site,p),page.base),raw)
                dest=local(url,site)
                if dest is None:continue
                if dest not in paths and dest+'/index.html' in paths:dest+='/index.html'
                tag=unquote(urlsplit(url).fragment.split(':~:',1)[0])
                if tag and tag.lower()!='top' and dest.endswith('.html'):
                    refs[p,dest,tag]+=1
        return Counter({k:v for k,v in refs.items() if not k[2] or k[2] not in marks.get(k[1],set())})
    broken=links(dist,b)-links(prev,a)
    assert not broken,broken.most_common(10)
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
    selftest()
    assert read(base,'src/analytics.js')==read('HEAD','src/analytics.js'),'src/analytics.js'
    transition=None
    if read(base,'src/analytics-privacy.js')!=read('HEAD','src/analytics-privacy.js'):
        transition=authorize(base,level)
    prior=tmp/'previous-release'
    subprocess.run(['git','worktree','add','--detach',str(prior),base],check=True)
    def run(cmd,cwd):
        if cmd[:2]==['python','scripts/render_social_cards.py'] and os.getenv('GITHUB_ACTIONS')=='true':
            cmd=['bash','.github/mina/browser.sh','render',*cmd]
        subprocess.run(cmd,cwd=cwd,check=True,timeout=2100)
    commands=cfg['build_commands']
    run(commands[0],prior)
    previous=prior/'dist'
    import social
    prior_cards=social.baseline(previous)
    live(probes(previous,False),3)
    changed={p for p in subprocess.check_output(['git','diff','--name-only','-z',base,'HEAD']).split(b'\0') if p}
    inputs={p for p in changed if not p.startswith(b'.github/')}
    renderer_only=inputs=={b'scripts/render_social_cards.py'}
    if renderer_only or transition is not None:
        assert level==4
        import re
        from datetime import datetime
        def footer(root):
            return re.findall(r'<p class="site-updated">最終更新：<time datetime="([^"]+)">([^<]+)</time></p>',
                              (root/'404.html').read_text())
        [(stamp,label)]=footer(previous)
        prior_digest=prior_cards[0]['404.html']['sha256']
        qa=Path('qa')
        qa.mkdir(exist_ok=True)
        for name in ('404-sample.sha','404-full.sha','previous-404.json'):
            assert not (qa/name).exists()
        for cmd in commands:
            run(cmd,Path.cwd())
            if cmd==commands[0]:
                [(new_stamp,new_label)]=footer(Path('dist'))
                assert datetime.fromisoformat(new_stamp)>=datetime.fromisoformat(stamp)
                (qa/'previous-404.json').write_text(json.dumps(dict(
                    label=label,new_datetime=new_stamp,sha256=prior_digest)))
        for name in ('404-sample.sha','404-full.sha'):
            assert (qa/name).read_text()==prior_digest
    else:
        for cmd in (commands if level==4 else commands[:1]):run(cmd,Path.cwd())
    draft=social.index(json.loads(Path('dist/social-card-manifest.json').read_bytes()))
    assert prior_cards[0].keys()<=draft.keys(), 'Missing successor page'
    # The native build renders and enforces every immutable URL at every level.
    # At L4 also independently render, bind and compare every final byte.
    if level==4:
        current_cards=social.finalize(Path('dist'),prior_cards)
        # A CI-only change must preserve the live byte-to-URL mapping, including archived PNGs.
        if not inputs or renderer_only or transition is not None:
            final=social.index(json.loads(Path('dist/social-card-report.json').read_bytes()))
            old=prior_cards[0]
            assert final.keys()==old.keys()
            names={p for p,r in final.items() if r['image']!=old[p]['image']}
            expected=set()
            if (renderer_only or transition is not None) and new_label!=label:
                # The 404 footer is inside the frame. Both old-date replays
                # matched the deployed PNG and both new captures matched each other.
                expected={'404.html'}
            assert names==expected, sorted(names)
            kept=dict(prior_cards[1])
            for page in names:
                row=final[page]
                assert row['image']=='social/404-'+row['sha256'][:16]+'.png'
                kept[row['image']]=row['sha256']
            assert json.loads(Path('dist/social-versions.json').read_bytes())['images']==kept
            print('OGP pages and immutable URLs verified',len(final),len(current_cards),sorted(names))
        for card in prior_cards[0].values():
            assert card['image'] in current_cards,card['image']
        run(['python','scripts/verify_metadata.py'],Path.cwd())
    else:
        run(['python','scripts/verify_metadata.py','--structure-only'],Path.cwd())
    compare(previous,Path('dist'),level,transition)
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
