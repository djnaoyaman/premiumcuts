"""One exact, pre-reviewed transition. All ordinary releases retain exact equality."""
from hashlib import sha256
from risk import tree, read, git

# Fixed, forward-only transition from the published consent runtime.
ORIGIN = '1da89c8a283758791ea4d3e664a946ae47cb5bef'
ORIGIN_TREE = 'abf9a70cd0f03539c38a103f8926e28e1d15b5c1'
SOURCE = {'scripts/verify_analytics.cjs': ['2e002eb26733160f4e9e51d11725c6db392dd86f', '45db25a7305c88acc687960e36b7fd4bb047b21a'], 'scripts/verify_mina_browser.py': ['ef4765694e05d088190286ef985e36ba4976aae4', 'ef0a4403a8f60da0059572b008bb1c9bf7628fb8'], 'src/analytics-privacy.js': ['3f001721fb7203f466d76906136672187e7b6443', '6e584b17132dc5671006704c685a56c626765821'], 'src/player.js': ['f283780045e975793150fd44d14d5ed077af5bc4', '119b07e5e79a304a1527b4df11d83c06da7ad437']}
OUTPUT = {'analytics-privacy.js': ['7f7a7076178191f8ed8bd5411cd0eaf2ed6aa9152b705c3543f86cdcfdf0523a', '7d9c3ba17e2d2b1e51d6af4ee052398266cfa8dc29f084a9dc3e4dc654438910'], 'player.js': ['2b9ad89511f82d9dde3d44e6e3e61850c8b07041b0074c554971316f17f71092', '43c4b3cf488d4da9db550aad056cd1d276f0a928c72a9ab79076f72493626ca6']}

GUARD = {'.github/mina/release.py', '.github/mina/analytics_transition.py'}

def delta(old, new):
    return {p for p in old.keys() | new.keys() if old.get(p) != new.get(p)}

def check(origin, before, after, level, source=SOURCE):
    # Neither arbitrary source updates nor self-authorization are allowed.
    assert level == 4, 'Consent transition requires L4'
    assert delta(origin, before) == GUARD, 'Base is not the independently installed guard-only change'
    assert GUARD <= before.keys(), 'Guard must already exist in base'
    assert delta(before, after) == set(source), 'Unexpected delta or guard modification'
    for path, (old, new) in source.items():
        assert origin.get(path) == before.get(path) == ('100644', old), path
        assert after.get(path) == ('100644', new), path
        assert old != new, path

def authorize(base, level):
    # Called only if the frozen consent runtime actually changed.
    assert git('rev-parse', ORIGIN + '^{tree}').decode().strip() == ORIGIN_TREE
    git('merge-base', '--is-ancestor', ORIGIN, base)
    check(tree(ORIGIN), tree(base), tree('HEAD'), level)
    for path, (old, new) in OUTPUT.items():
        p = 'src/' + path
        assert sha256(read(base, p)).hexdigest() == old, p
        assert sha256(read('HEAD', p)).hexdigest() == new, p
    print('Authorized exact pre-reviewed consent transition; all four source/test blobs pinned')
    return OUTPUT

def check_output(before, after, transition=None):
    # Keep default exactly equal as before. Even when the transition is valid,
    # verify independently built bytes, never grant a general analytics bypass.
    for path in ('robots.txt', 'analytics.js'):
        assert before[path] == after[path], path
    if transition is None:
        assert before['analytics-privacy.js'] == after['analytics-privacy.js'], 'analytics-privacy.js'
    else:
        assert transition == OUTPUT
        for path, (old, new) in transition.items():
            assert before[path] == old and after[path] == new, path

def selftest():
    origin = {p: ('100644', old) for p, (old,new) in SOURCE.items()}
    origin['.github/mina/release.py'] = ('100644', 'old-release')
    origin['preserved'] = ('100644', 'unrelated')
    before = dict(origin)
    before.update({p: ('100644', 'stage-a') for p in GUARD})
    after = dict(before)
    after.update({p: ('100644', new) for p, (old,new) in SOURCE.items()})
    check(origin, before, after, 4)
    oldout = {'robots.txt':'r','analytics.js':'a', **{p:h[0] for p,h in OUTPUT.items()}}
    newout = {'robots.txt':'r','analytics.js':'a', **{p:h[1] for p,h in OUTPUT.items()}}
    check_output(oldout, oldout)
    check_output(oldout, newout, OUTPUT)
    def reject(fn):
        try: fn()
        except (AssertionError, KeyError): return 1
        raise RuntimeError('Unsafe transition accepted')
    p = 'src/analytics-privacy.js'
    other = 'src/player.js'
    gate = '.github/mina/analytics_transition.py'
    failures = [
        lambda:check(origin, before, after, 3),
        lambda:check(origin, origin, after, 4),
        lambda:check(origin, before, dict(after, extra=('100644','extra')), 4),
        lambda:check(origin, before, {k:v for k,v in after.items() if k!=other}, 4),
        lambda:check(origin, before, {**after,p:('100644','wrong-new')}, 4),
        lambda:check(origin, {**before,p:('100644','wrong-old')}, after, 4),
        lambda:check(origin, before, {**after,gate:('100644','modified-seal')}, 4),
        lambda:check(origin, before, {**after,p:('100755',SOURCE[p][1])}, 4),
        lambda:check(origin, after, before, 4),
        lambda:check(origin, {**before,'preserved':('100644','modified')}, after, 4),
        lambda:check_output(oldout, newout),
        lambda:check_output(newout, oldout, OUTPUT),
        lambda:check_output({**oldout,'analytics-privacy.js':'other'}, newout, OUTPUT),
        lambda:check_output(oldout, {**newout,'analytics-privacy.js':'other'}, OUTPUT),
        lambda:check_output(oldout, {**newout,'player.js':'other'}, OUTPUT),
        lambda:check_output(oldout, {**newout,'analytics.js':'other'}, OUTPUT),
        lambda:check_output(oldout, {**newout,'robots.txt':'other'}, OUTPUT),
        lambda:check_output(oldout, {k:v for k,v in newout.items() if k!='player.js'}, OUTPUT),
    ]
    print('Exact transition self-test passed; rejected', sum(reject(fn) for fn in failures), 'faults')

if __name__ == '__main__':
    selftest()
